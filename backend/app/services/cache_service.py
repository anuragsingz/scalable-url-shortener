from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.redis import get_redis_client
from app.db.session import ensure_utc

logger = get_logger(__name__)

CACHE_KEY_PREFIX = "url:"
NEGATIVE_SENTINEL = "__NOT_FOUND__"


@dataclass
class CachedURLEntry:
    id: int
    original_url: str
    short_code: str
    is_active: bool
    expires_at: str | None = None

    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        exp = ensure_utc(datetime.fromisoformat(self.expires_at))
        return exp is not None and exp <= datetime.now(timezone.utc)


class CacheService:
    """
    Redis read-through cache for hot short-code redirects.

    Features:
    - JSON payload caching with TTL capped by `expires_at` when present.
    - Short-lived negative caching to prevent cache-penetration DB overload.
    - Explicit invalidation on URL updates, alias changes, deactivation, or deletion.
    - Safe fail-open behavior when Redis is temporarily unavailable.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    @staticmethod
    def _key(short_code: str) -> str:
        return f"{CACHE_KEY_PREFIX}{short_code}"

    def get_url(self, short_code: str) -> tuple[str, CachedURLEntry | None]:
        """
        Look up a short code in Redis.
        Returns (status, entry) where status is one of:
        - 'hit': valid CachedURLEntry returned
        - 'negative_hit': code known to not exist (entry is None)
        - 'miss': not in cache or Redis unavailable
        """
        if not self.settings.cache_enabled:
            return "disabled", None
        client = get_redis_client()
        if client is None:
            return "miss", None

        try:
            raw = client.get(self._key(short_code))
            if raw is None:
                return "miss", None
            if raw == NEGATIVE_SENTINEL:
                return "negative_hit", None
            data = json.loads(raw)
            return "hit", CachedURLEntry(**data)
        except Exception as exc:
            logger.warning(
                "Redis GET failed for short code; falling back to DB: %s",
                exc,
                extra={"short_code": short_code, "event": "cache_get_error"},
            )
            return "miss", None

    def set_url(
        self,
        short_code: str,
        url_id: int,
        original_url: str,
        is_active: bool,
        expires_at: datetime | None,
    ) -> None:
        if not self.settings.cache_enabled:
            return
        client = get_redis_client()
        if client is None:
            return

        ttl = self.settings.cache_ttl_seconds
        expires_iso: str | None = None
        if expires_at is not None:
            exp_utc = ensure_utc(expires_at)
            if exp_utc is not None:
                expires_iso = exp_utc.isoformat()
                remaining = int((exp_utc - datetime.now(timezone.utc)).total_seconds())
                if remaining <= 0:
                    # Do not cache already-expired links as live
                    return
                ttl = min(ttl, max(1, remaining))

        entry = CachedURLEntry(
            id=url_id,
            original_url=original_url,
            short_code=short_code,
            is_active=is_active,
            expires_at=expires_iso,
        )
        try:
            client.setex(self._key(short_code), ttl, json.dumps(asdict(entry)))
        except Exception as exc:
            logger.warning(
                "Redis SETEX failed for short code: %s",
                exc,
                extra={"short_code": short_code, "event": "cache_set_error"},
            )

    def set_negative(self, short_code: str) -> None:
        """Cache missing short codes briefly to shield PostgreSQL from penetration bursts."""
        if not self.settings.cache_enabled or self.settings.negative_cache_ttl_seconds <= 0:
            return
        client = get_redis_client()
        if client is None:
            return
        try:
            client.setex(self._key(short_code), self.settings.negative_cache_ttl_seconds, NEGATIVE_SENTINEL)
        except Exception as exc:
            logger.warning(
                "Redis negative SETEX failed: %s",
                exc,
                extra={"short_code": short_code, "event": "cache_negative_set_error"},
            )

    def invalidate(self, *short_codes: str | None) -> None:
        """Delete one or more short-code entries (and any negative sentinel) from Redis."""
        if not self.settings.cache_enabled:
            return
        keys = [self._key(code) for code in short_codes if code]
        if not keys:
            return
        client = get_redis_client()
        if client is None:
            return
        try:
            client.delete(*keys)
        except Exception as exc:
            logger.warning(
                "Redis DEL failed during cache invalidation: %s",
                exc,
                extra={"event": "cache_invalidate_error"},
            )
