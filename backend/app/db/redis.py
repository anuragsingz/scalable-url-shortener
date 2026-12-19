from __future__ import annotations

import redis

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: redis.Redis | None = None


def get_redis_client() -> redis.Redis | None:
    """Return a shared pooled Redis client, or None if caching is disabled."""
    global _redis_client
    settings = get_settings()
    if not settings.cache_enabled and not settings.rate_limit_enabled:
        return None
    if _redis_client is None:
        try:
            _redis_client = redis.Redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
                health_check_interval=30,
                retry_on_timeout=False,
            )
        except Exception as exc:
            logger.warning("Failed to initialize Redis client: %s", exc, extra={"event": "redis_init_error"})
            return None
    return _redis_client


def set_redis_client(client: redis.Redis | None) -> None:
    """Override Redis client (used by automated tests)."""
    global _redis_client
    _redis_client = client


def check_redis_health() -> tuple[bool, str]:
    """Ping Redis and return (is_healthy, status_message)."""
    client = get_redis_client()
    if client is None:
        return False, "disabled"
    try:
        if client.ping():
            return True, "ok"
        return False, "ping_failed"
    except Exception as exc:
        return False, f"unavailable: {exc.__class__.__name__}"


def close_redis_client() -> None:
    global _redis_client
    if _redis_client is not None:
        try:
            _redis_client.close()
        except Exception:
            pass
        _redis_client = None
