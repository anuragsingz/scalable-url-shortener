from __future__ import annotations

import secrets
from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "SnipLink API"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    base_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost"
    redirect_status_code: int = 302
    trust_proxy_headers: bool = False
    log_level: str = "INFO"

    # Security & JWT
    secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    visitor_hash_secret: str = ""

    # Database
    database_url: str = "sqlite:///./sniplink.db"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800

    # Redis Cache
    redis_url: str = "redis://localhost:6379/0"
    cache_enabled: bool = True
    cache_ttl_seconds: int = 3600
    negative_cache_ttl_seconds: int = 30

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_api_per_minute: int = 120
    rate_limit_auth_per_minute: int = 20
    rate_limit_public_shorten_per_minute: int = 20
    rate_limit_redirect_per_minute: int = 300

    # Short code generation
    short_code_length: int = 7
    short_code_max_retries: int = 6

    # Optional geolocation header set by a trusted edge proxy (e.g. CF-IPCountry)
    geoip_header_name: str = ""

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        url = v.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @field_validator("base_url")
    @classmethod
    def strip_trailing_slash(cls, v: str) -> str:
        return v.strip().rstrip("/")

    @field_validator("redirect_status_code")
    @classmethod
    def validate_redirect_code(cls, v: int) -> int:
        if v not in (301, 302, 307, 308):
            raise ValueError("REDIRECT_STATUS_CODE must be one of 301, 302, 307, 308")
        return v

    @model_validator(mode="after")
    def validate_secrets(self) -> "Settings":
        is_prod = self.environment in ("production", "staging")
        if is_prod:
            if not self.secret_key or len(self.secret_key) < 32 or "CHANGE_ME" in self.secret_key:
                raise ValueError(
                    "SECRET_KEY must be set to a strong random value (32+ chars) in production."
                )
            if (
                not self.visitor_hash_secret
                or len(self.visitor_hash_secret) < 16
                or "CHANGE_ME" in self.visitor_hash_secret
            ):
                raise ValueError(
                    "VISITOR_HASH_SECRET must be set to a strong random value in production."
                )
            if self.database_url.startswith("sqlite"):
                raise ValueError("SQLite cannot be used in production; configure PostgreSQL DATABASE_URL.")
        else:
            # Generate ephemeral CSPRNG secrets for local dev/tests when unset (no hardcoded secrets)
            if not self.secret_key:
                self.secret_key = secrets.token_urlsafe(48)
            if not self.visitor_hash_secret:
                self.visitor_hash_secret = secrets.token_urlsafe(32)
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
