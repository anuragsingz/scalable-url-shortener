from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.core.config import get_settings
from app.db.redis import check_redis_health
from app.db.session import get_engine
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Liveness probe confirming the API process is running."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/ready", response_model=ReadinessResponse)
def readiness_check(response: Response) -> ReadinessResponse:
    """Readiness probe verifying PostgreSQL and Redis connectivity."""
    checks: dict[str, str] = {}
    is_ready = True

    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {exc.__class__.__name__}"
        is_ready = False

    redis_ok, redis_msg = check_redis_health()
    checks["redis"] = redis_msg
    # Redis is a performance cache; mark degraded (200) if DB is up, or 503 if DB is down
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        overall = "not_ready"
    elif not redis_ok:
        overall = "degraded"
    else:
        overall = "ready"

    return ReadinessResponse(
        status=overall,
        checks=checks,
        timestamp=datetime.now(timezone.utc),
    )
