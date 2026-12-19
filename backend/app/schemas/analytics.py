from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class TimelinePoint(BaseModel):
    label: str
    date: str
    clicks: int
    unique_visitors: int


class BreakdownItem(BaseModel):
    name: str
    count: int
    percentage: float


class TopURLItem(BaseModel):
    id: int
    short_code: str
    short_url: str
    original_url: str
    title: str | None
    click_count: int
    is_active: bool
    is_expired: bool
    created_at: datetime


class RecentClickItem(BaseModel):
    id: int
    clicked_at: datetime
    referrer: str | None
    device_type: str
    browser: str
    country: str | None


class AnalyticsOverviewResponse(BaseModel):
    total_urls: int
    active_urls: int
    expired_urls: int
    inactive_urls: int
    total_clicks: int
    unique_visitors: int
    clicks_today: int
    clicks_this_week: int
    clicks_this_month: int
    timeline: list[TimelinePoint]
    top_urls: list[TopURLItem]
    recent_urls: list[TopURLItem]
    device_distribution: list[BreakdownItem]
    browser_distribution: list[BreakdownItem]
    top_referrers: list[BreakdownItem]
    country_distribution: list[BreakdownItem]


class URLAnalyticsResponse(BaseModel):
    url_id: int
    short_code: str
    short_url: str
    original_url: str
    title: str | None
    total_clicks: int
    unique_visitors: int
    created_at: datetime
    expires_at: datetime | None
    is_active: bool
    is_expired: bool
    device_distribution: list[BreakdownItem]
    browser_distribution: list[BreakdownItem]
    top_referrers: list[BreakdownItem]
    country_distribution: list[BreakdownItem]
    recent_clicks: list[RecentClickItem]


class URLTimelineResponse(BaseModel):
    url_id: int
    short_code: str
    granularity: str
    days: int
    total_clicks: int
    points: list[TimelinePoint]
