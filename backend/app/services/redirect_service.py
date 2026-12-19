from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import GoneException, NotFoundException
from app.core.logging import get_logger
from app.core.security import hash_visitor_identifier
from app.db.session import get_session_factory
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.url_repo import URLRepository
from app.services.cache_service import CacheService
from app.services.url_service import is_url_expired
from app.services.user_agent import normalize_referrer, parse_device_and_browser

logger = get_logger(__name__)


class RedirectService:
    def __init__(self, db: Session, cache: CacheService | None = None) -> None:
        self.db = db
        self.repo = URLRepository(db)
        self.cache = cache or CacheService()

    def resolve(self, short_code: str) -> tuple[int, str, str]:
        """
        Resolve a short code using Redis read-through caching.
        Returns (url_id, original_url, cache_status).
        Raises NotFoundException (404) or GoneException (410) when unusable.
        """
        cache_status, cached = self.cache.get_url(short_code)

        if cache_status == "negative_hit":
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")

        if cache_status == "hit" and cached is not None:
            if not cached.is_active:
                raise GoneException("This short URL has been deactivated.", error_code="URL_INACTIVE")
            if cached.is_expired():
                self.cache.invalidate(short_code)
                raise GoneException("This short URL has expired.", error_code="URL_EXPIRED")
            return cached.id, cached.original_url, "HIT"

        # Cache miss: query PostgreSQL (indexed lookup on short_code / custom_alias)
        url = self.repo.get_by_code(short_code)
        if not url:
            self.cache.set_negative(short_code)
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")

        if not url.is_active:
            raise GoneException("This short URL has been deactivated.", error_code="URL_INACTIVE")

        if is_url_expired(url.expires_at):
            self.cache.invalidate(short_code)
            raise GoneException("This short URL has expired.", error_code="URL_EXPIRED")

        self.cache.set_url(url.short_code, url.id, url.original_url, url.is_active, url.expires_at)
        return url.id, url.original_url, "MISS"


def record_click_background(
    *,
    url_id: int,
    ip_address: str,
    user_agent: str | None,
    referrer: str | None,
    country: str | None,
) -> None:
    """
    Persist click analytics and atomically increment click_count in a fresh DB session.
    Executed as a FastAPI background task so redirects return immediately.
    """
    db = get_session_factory()()
    try:
        device_type, browser = parse_device_and_browser(user_agent)
        clean_referrer = normalize_referrer(referrer)
        visitor_id = hash_visitor_identifier(ip_address or "unknown", user_agent or "")

        analytics_repo = AnalyticsRepository(db)
        url_repo = URLRepository(db)

        analytics_repo.record_click(
            url_id=url_id,
            referrer=clean_referrer,
            device_type=device_type,
            browser=browser,
            country=country[:64] if country else None,
            visitor_identifier=visitor_id,
        )
        url_repo.increment_click_count(url_id)
    except Exception as exc:
        db.rollback()
        logger.warning(
            "Failed to record click analytics for url_id=%s: %s",
            url_id,
            exc,
            extra={"event": "click_record_error"},
        )
    finally:
        db.close()
