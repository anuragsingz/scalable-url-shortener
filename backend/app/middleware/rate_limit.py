from __future__ import annotations

import threading
import time
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.redis import get_redis_client

logger = get_logger(__name__)


def get_client_ip(request: Request) -> str:
    """Extract client IP, trusting X-Forwarded-For only when configured."""
    settings = get_settings()
    if settings.trust_proxy_headers:
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip.strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class _MemoryRateLimiter:
    """Thread-safe fixed-window fallback limiter used only when Redis is unavailable."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, tuple[int, float]] = {}

    def hit(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int, int]:
        now = time.time()
        window_reset = int(now // window_seconds + 1) * window_seconds
        with self._lock:
            # Periodic light cleanup to prevent unbounded growth
            if len(self._buckets) > 10000:
                expired = [k for k, (_, exp) in self._buckets.items() if exp <= now]
                for k in expired:
                    self._buckets.pop(k, None)

            count, exp = self._buckets.get(key, (0, window_reset))
            if exp <= now:
                count = 0
                exp = window_reset
            count += 1
            self._buckets[key] = (count, exp)
            remaining = max(0, limit - count)
            allowed = count <= limit
            return allowed, remaining, int(exp)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_memory_limiter = _MemoryRateLimiter()


def reset_memory_rate_limiter() -> None:
    _memory_limiter.reset()


def _check_limit(bucket_key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int, int]:
    """
    Check rate limit via Redis (shared across all horizontal backend instances).
    Falls back to in-memory limiter if Redis is unavailable.
    Returns (allowed, remaining, reset_epoch).
    """
    now = int(time.time())
    window_id = now // window_seconds
    reset_epoch = (window_id + 1) * window_seconds
    full_key = f"rl:{bucket_key}:{window_id}"

    client = get_redis_client()
    if client is not None:
        try:
            pipe = client.pipeline()
            pipe.incr(full_key)
            pipe.expire(full_key, window_seconds + 2)
            count, _ = pipe.execute()
            count = int(count)
            remaining = max(0, limit - count)
            return count <= limit, remaining, reset_epoch
        except Exception as exc:
            logger.warning(
                "Redis rate limiter failed; falling back to per-instance memory limiter: %s",
                exc,
                extra={"event": "rate_limit_fallback"},
            )

    return _memory_limiter.hit(full_key, limit, window_seconds)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Route-tiered rate limiting middleware with standard X-RateLimit-* headers."""

    EXEMPT_PATHS = frozenset({"/health", "/ready", "/docs", "/redoc", "/openapi.json"})

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        path = request.url.path

        if (
            not settings.rate_limit_enabled
            or request.method == "OPTIONS"
            or path in self.EXEMPT_PATHS
        ):
            return await call_next(request)

        client_ip = get_client_ip(request)
        prefix = settings.api_v1_prefix

        if path.startswith(f"{prefix}/auth/login") or path.startswith(f"{prefix}/auth/register"):
            tier = "auth"
            limit = settings.rate_limit_auth_per_minute
        elif path == f"{prefix}/urls/public" and request.method == "POST":
            tier = "public_shorten"
            limit = settings.rate_limit_public_shorten_per_minute
        elif path.startswith(prefix):
            tier = "api"
            limit = settings.rate_limit_api_per_minute
        else:
            tier = "redirect"
            limit = settings.rate_limit_redirect_per_minute

        allowed, remaining, reset_epoch = _check_limit(f"{tier}:{client_ip}", limit, 60)
        headers = {
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str(reset_epoch),
        }

        if not allowed:
            retry_after = max(1, reset_epoch - int(time.time()))
            headers["Retry-After"] = str(retry_after)
            request_id = getattr(request.state, "request_id", None)
            error_body = {
                "error": {
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": "Too many requests. Please slow down and try again shortly.",
                },
                "detail": "Too many requests. Please slow down and try again shortly.",
            }
            if request_id:
                error_body["error"]["request_id"] = request_id
            return JSONResponse(status_code=429, content=error_body, headers=headers)

        response = await call_next(request)
        for key, value in headers.items():
            response.headers[key] = value
        return response
