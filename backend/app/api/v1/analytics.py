from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    URLAnalyticsResponse,
    URLTimelineResponse,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def get_overview(
    granularity: Literal["day", "week", "month"] = Query(default="day"),
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    """Return aggregated KPIs, timeline trends, top URLs, and breakdowns for the current user."""
    return AnalyticsService(db).get_overview(
        current_user.id, granularity=granularity, days=days
    )


@router.get("/{url_id}", response_model=URLAnalyticsResponse)
def get_url_analytics(
    url_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> URLAnalyticsResponse:
    """Return detailed analytics for a single URL owned by the current user."""
    return AnalyticsService(db).get_url_analytics(current_user.id, url_id)


@router.get("/{url_id}/timeline", response_model=URLTimelineResponse)
def get_url_timeline(
    url_id: int,
    granularity: Literal["day", "week", "month"] = Query(default="day"),
    days: int = Query(default=30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> URLTimelineResponse:
    """Return daily, weekly, or monthly click trends for a single URL."""
    return AnalyticsService(db).get_url_timeline(
        current_user.id, url_id, granularity=granularity, days=days
    )
