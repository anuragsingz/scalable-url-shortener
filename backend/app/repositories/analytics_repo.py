from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.click_event import ClickEvent
from app.models.url import ShortURL


class AnalyticsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def record_click(
        self,
        *,
        url_id: int,
        referrer: str | None,
        device_type: str,
        browser: str,
        country: str | None,
        visitor_identifier: str | None,
    ) -> ClickEvent:
        event = ClickEvent(
            url_id=url_id,
            referrer=referrer,
            device_type=device_type,
            browser=browser,
            country=country,
            visitor_identifier=visitor_identifier,
        )
        self.db.add(event)
        self.db.commit()
        return event

    def get_clicks_for_url(self, url_id: int, since: datetime | None = None) -> list[ClickEvent]:
        stmt = select(ClickEvent).where(ClickEvent.url_id == url_id)
        if since is not None:
            stmt = stmt.where(ClickEvent.clicked_at >= since)
        stmt = stmt.order_by(ClickEvent.clicked_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_clicks_for_user(self, user_id: int, since: datetime | None = None) -> list[ClickEvent]:
        stmt = (
            select(ClickEvent)
            .join(ShortURL, ClickEvent.url_id == ShortURL.id)
            .where(ShortURL.user_id == user_id)
        )
        if since is not None:
            stmt = stmt.where(ClickEvent.clicked_at >= since)
        stmt = stmt.order_by(ClickEvent.clicked_at.desc())
        return list(self.db.scalars(stmt).all())

    def count_unique_visitors_for_url(self, url_id: int) -> int:
        stmt = select(func.count(func.distinct(ClickEvent.visitor_identifier))).where(
            ClickEvent.url_id == url_id,
            ClickEvent.visitor_identifier.is_not(None),
        )
        return int(self.db.scalar(stmt) or 0)

    def count_unique_visitors_for_user(self, user_id: int) -> int:
        stmt = (
            select(func.count(func.distinct(ClickEvent.visitor_identifier)))
            .join(ShortURL, ClickEvent.url_id == ShortURL.id)
            .where(
                ShortURL.user_id == user_id,
                ClickEvent.visitor_identifier.is_not(None),
            )
        )
        return int(self.db.scalar(stmt) or 0)

    def count_clicks_for_url(self, url_id: int) -> int:
        stmt = select(func.count(ClickEvent.id)).where(ClickEvent.url_id == url_id)
        return int(self.db.scalar(stmt) or 0)

    def count_clicks_for_user_since(self, user_id: int, since: datetime) -> int:
        stmt = (
            select(func.count(ClickEvent.id))
            .join(ShortURL, ClickEvent.url_id == ShortURL.id)
            .where(ShortURL.user_id == user_id, ClickEvent.clicked_at >= since)
        )
        return int(self.db.scalar(stmt) or 0)

    def count_total_clicks_for_user(self, user_id: int) -> int:
        stmt = (
            select(func.coalesce(func.sum(ShortURL.click_count), 0))
            .where(ShortURL.user_id == user_id)
        )
        return int(self.db.scalar(stmt) or 0)
