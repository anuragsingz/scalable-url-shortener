from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.db.session import ensure_utc
from app.models.click_event import ClickEvent
from app.models.url import ShortURL
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.url_repo import URLRepository
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    BreakdownItem,
    RecentClickItem,
    TimelinePoint,
    TopURLItem,
    URLAnalyticsResponse,
    URLTimelineResponse,
)
from app.services.url_service import build_short_url, is_url_expired


def _build_breakdown(values: list[str], top_n: int = 8) -> list[BreakdownItem]:
    if not values:
        return []
    total = len(values)
    counter = Counter(values)
    items = counter.most_common(top_n)
    return [
        BreakdownItem(
            name=name,
            count=count,
            percentage=round((count / total) * 100, 1),
        )
        for name, count in items
    ]


def _to_top_url_item(url: ShortURL) -> TopURLItem:
    return TopURLItem(
        id=url.id,
        short_code=url.short_code,
        short_url=build_short_url(url.short_code),
        original_url=url.original_url,
        title=url.title,
        click_count=url.click_count,
        is_active=url.is_active,
        is_expired=is_url_expired(url.expires_at),
        created_at=ensure_utc(url.created_at) or datetime.now(timezone.utc),
    )


def _bucket_clicks(
    clicks: list[ClickEvent], granularity: str = "day", days: int = 30
) -> list[TimelinePoint]:
    now = datetime.now(timezone.utc)
    today = now.date()

    # Map bucket key -> (count, set of visitor_identifiers)
    bucket_counts: dict[str, int] = defaultdict(int)
    bucket_visitors: dict[str, set[str]] = defaultdict(set)

    ordered_keys: list[tuple[str, str]] = []  # (key, display_label)

    if granularity == "month":
        # Last 12 months
        year, month = today.year, today.month
        months: list[tuple[int, int]] = []
        for _ in range(12):
            months.append((year, month))
            month -= 1
            if month == 0:
                month = 12
                year -= 1
        months.reverse()
        for y, m in months:
            key = f"{y:04d}-{m:02d}"
            label = datetime(y, m, 1, tzinfo=timezone.utc).strftime("%b %Y")
            ordered_keys.append((key, label))
        for click in clicks:
            dt = ensure_utc(click.clicked_at)
            if dt is None:
                continue
            key = f"{dt.year:04d}-{dt.month:02d}"
            bucket_counts[key] += 1
            if click.visitor_identifier:
                bucket_visitors[key].add(click.visitor_identifier)

    elif granularity == "week":
        # Last 12 ISO weeks
        start_monday = today - timedelta(days=today.weekday())
        weeks = [start_monday - timedelta(weeks=i) for i in range(11, -1, -1)]
        for wk_start in weeks:
            iso_year, iso_week, _ = wk_start.isocalendar()
            key = f"{iso_year}-W{iso_week:02d}"
            label = wk_start.strftime("%b %d")
            ordered_keys.append((key, label))
        for click in clicks:
            dt = ensure_utc(click.clicked_at)
            if dt is None:
                continue
            iso_year, iso_week, _ = dt.date().isocalendar()
            key = f"{iso_year}-W{iso_week:02d}"
            bucket_counts[key] += 1
            if click.visitor_identifier:
                bucket_visitors[key].add(click.visitor_identifier)

    else:
        # Daily buckets for the requested window
        num_days = max(1, min(days, 365))
        for offset in range(num_days - 1, -1, -1):
            d = today - timedelta(days=offset)
            key = d.isoformat()
            label = d.strftime("%b %d")
            ordered_keys.append((key, label))
        for click in clicks:
            dt = ensure_utc(click.clicked_at)
            if dt is None:
                continue
            key = dt.date().isoformat()
            bucket_counts[key] += 1
            if click.visitor_identifier:
                bucket_visitors[key].add(click.visitor_identifier)

    return [
        TimelinePoint(
            date=key,
            label=label,
            clicks=bucket_counts.get(key, 0),
            unique_visitors=len(bucket_visitors.get(key, set())),
        )
        for key, label in ordered_keys
    ]


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.url_repo = URLRepository(db)
        self.analytics_repo = AnalyticsRepository(db)

    def get_overview(
        self, user_id: int, granularity: str = "day", days: int = 30
    ) -> AnalyticsOverviewResponse:
        now = datetime.now(timezone.utc)
        all_urls = self.url_repo.get_all_for_user(user_id)

        total_urls = len(all_urls)
        active_urls = 0
        expired_urls = 0
        inactive_urls = 0
        for u in all_urls:
            if is_url_expired(u.expires_at):
                expired_urls += 1
            elif not u.is_active:
                inactive_urls += 1
            else:
                active_urls += 1

        total_clicks = self.analytics_repo.count_total_clicks_for_user(user_id)
        unique_visitors = self.analytics_repo.count_unique_visitors_for_user(user_id)

        start_of_today = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        clicks_today = self.analytics_repo.count_clicks_for_user_since(user_id, start_of_today)
        clicks_this_week = self.analytics_repo.count_clicks_for_user_since(
            user_id, now - timedelta(days=7)
        )
        clicks_this_month = self.analytics_repo.count_clicks_for_user_since(
            user_id, now - timedelta(days=30)
        )

        # Fetch click rows for timeline window & distributions
        window_days = 365 if granularity == "month" else (84 if granularity == "week" else days)
        since = now - timedelta(days=max(window_days, 30))
        clicks = self.analytics_repo.get_clicks_for_user(user_id, since=since)

        timeline = _bucket_clicks(clicks, granularity=granularity, days=days)
        devices = _build_breakdown([c.device_type or "unknown" for c in clicks])
        browsers = _build_breakdown([c.browser or "unknown" for c in clicks])
        referrers = _build_breakdown([c.referrer or "Direct" for c in clicks])
        countries = _build_breakdown([c.country for c in clicks if c.country])

        top_urls = [_to_top_url_item(u) for u in self.url_repo.get_top_for_user(user_id, limit=5)]
        recent_urls = [
            _to_top_url_item(u) for u in self.url_repo.get_recent_for_user(user_id, limit=5)
        ]

        return AnalyticsOverviewResponse(
            total_urls=total_urls,
            active_urls=active_urls,
            expired_urls=expired_urls,
            inactive_urls=inactive_urls,
            total_clicks=total_clicks,
            unique_visitors=unique_visitors,
            clicks_today=clicks_today,
            clicks_this_week=clicks_this_week,
            clicks_this_month=clicks_this_month,
            timeline=timeline,
            top_urls=top_urls,
            recent_urls=recent_urls,
            device_distribution=devices,
            browser_distribution=browsers,
            top_referrers=referrers,
            country_distribution=countries,
        )

    def get_url_analytics(self, user_id: int, url_id: int) -> URLAnalyticsResponse:
        url = self.url_repo.get_by_id_and_user(url_id, user_id)
        if not url:
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")

        clicks = self.analytics_repo.get_clicks_for_url(url_id)
        unique_visitors = self.analytics_repo.count_unique_visitors_for_url(url_id)

        return URLAnalyticsResponse(
            url_id=url.id,
            short_code=url.short_code,
            short_url=build_short_url(url.short_code),
            original_url=url.original_url,
            title=url.title,
            total_clicks=max(url.click_count, len(clicks)),
            unique_visitors=unique_visitors,
            created_at=ensure_utc(url.created_at) or datetime.now(timezone.utc),
            expires_at=ensure_utc(url.expires_at),
            is_active=url.is_active,
            is_expired=is_url_expired(url.expires_at),
            device_distribution=_build_breakdown([c.device_type or "unknown" for c in clicks]),
            browser_distribution=_build_breakdown([c.browser or "unknown" for c in clicks]),
            top_referrers=_build_breakdown([c.referrer or "Direct" for c in clicks]),
            country_distribution=_build_breakdown([c.country for c in clicks if c.country]),
            recent_clicks=[
                RecentClickItem(
                    id=c.id,
                    clicked_at=ensure_utc(c.clicked_at) or datetime.now(timezone.utc),
                    referrer=c.referrer or "Direct",
                    device_type=c.device_type,
                    browser=c.browser,
                    country=c.country,
                )
                for c in clicks[:25]
            ],
        )

    def get_url_timeline(
        self, user_id: int, url_id: int, granularity: str = "day", days: int = 30
    ) -> URLTimelineResponse:
        url = self.url_repo.get_by_id_and_user(url_id, user_id)
        if not url:
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")

        window_days = 365 if granularity == "month" else (84 if granularity == "week" else days)
        since = datetime.now(timezone.utc) - timedelta(days=window_days)
        clicks = self.analytics_repo.get_clicks_for_url(url_id, since=since)
        points = _bucket_clicks(clicks, granularity=granularity, days=days)

        return URLTimelineResponse(
            url_id=url.id,
            short_code=url.short_code,
            granularity=granularity,
            days=days,
            total_clicks=sum(p.clicks for p in points),
            points=points,
        )
