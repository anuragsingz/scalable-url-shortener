from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class URLCreateRequest(BaseModel):
    original_url: str = Field(..., min_length=1, max_length=2048)
    custom_alias: str | None = Field(default=None, max_length=50)
    title: str | None = Field(default=None, max_length=120)
    expires_at: datetime | None = None


class URLUpdateRequest(BaseModel):
    original_url: str | None = Field(default=None, min_length=1, max_length=2048)
    custom_alias: str | None = Field(default=None, max_length=50)
    title: str | None = Field(default=None, max_length=120)
    expires_at: datetime | None = None
    is_active: bool | None = None


class URLResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    original_url: str
    short_code: str
    short_url: str
    custom_alias: str | None
    title: str | None
    click_count: int
    created_at: datetime
    expires_at: datetime | None
    is_active: bool
    is_expired: bool


class PublicURLResponse(BaseModel):
    original_url: str
    short_code: str
    short_url: str
    custom_alias: str | None
    expires_at: datetime | None
    created_at: datetime
