from __future__ import annotations

import math
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    AppException,
    ConflictException,
    NotFoundException,
    ValidationException,
)
from app.db.session import ensure_utc
from app.models.url import ShortURL
from app.repositories.url_repo import URLRepository
from app.schemas.common import PaginatedResponse
from app.schemas.url import PublicURLResponse, URLCreateRequest, URLResponse, URLUpdateRequest
from app.services.cache_service import CacheService
from app.services.shortcode import generate_short_code
from app.services.url_validator import validate_and_normalize_url, validate_custom_alias


def is_url_expired(expires_at: datetime | None) -> bool:
    exp = ensure_utc(expires_at)
    return exp is not None and exp <= datetime.now(timezone.utc)


def build_short_url(short_code: str) -> str:
    return f"{get_settings().base_url}/{short_code}"


def to_url_response(url: ShortURL) -> URLResponse:
    return URLResponse(
        id=url.id,
        user_id=url.user_id,
        original_url=url.original_url,
        short_code=url.short_code,
        short_url=build_short_url(url.short_code),
        custom_alias=url.custom_alias,
        title=url.title,
        click_count=url.click_count,
        created_at=ensure_utc(url.created_at) or datetime.now(timezone.utc),
        expires_at=ensure_utc(url.expires_at),
        is_active=url.is_active,
        is_expired=is_url_expired(url.expires_at),
    )


class URLService:
    def __init__(self, db: Session, cache: CacheService | None = None) -> None:
        self.db = db
        self.repo = URLRepository(db)
        self.cache = cache or CacheService()
        self.settings = get_settings()

    def _validate_expiration(self, expires_at: datetime | None) -> datetime | None:
        if expires_at is None:
            return None
        exp_utc = ensure_utc(expires_at)
        if exp_utc is not None and exp_utc <= datetime.now(timezone.utc):
            raise ValidationException(
                "Expiration date must be in the future.", error_code="INVALID_EXPIRATION"
            )
        return exp_utc

    def _create_record(
        self, payload: URLCreateRequest, user_id: int | None
    ) -> ShortURL:
        normalized_url = validate_and_normalize_url(
            payload.original_url, own_base_url=self.settings.base_url
        )
        expires_at = self._validate_expiration(payload.expires_at)
        title = payload.title.strip() if payload.title else None

        if payload.custom_alias and payload.custom_alias.strip():
            alias = validate_custom_alias(payload.custom_alias)
            if self.repo.code_exists(alias):
                raise ConflictException(
                    f"The alias '{alias}' is already in use. Please choose another one.",
                    error_code="ALIAS_TAKEN",
                )
            try:
                url = self.repo.create(
                    user_id=user_id,
                    original_url=normalized_url,
                    short_code=alias,
                    custom_alias=alias,
                    title=title,
                    expires_at=expires_at,
                )
            except IntegrityError as exc:
                self.db.rollback()
                raise ConflictException(
                    f"The alias '{alias}' is already in use.", error_code="ALIAS_TAKEN"
                ) from exc
            # Clear any negative cache sentinel and warm Redis cache
            self.cache.invalidate(alias)
            self.cache.set_url(alias, url.id, url.original_url, url.is_active, url.expires_at)
            return url

        # Auto-generate collision-resistant Base62 short code with bounded retries
        for _ in range(self.settings.short_code_max_retries):
            code = generate_short_code(self.settings.short_code_length)
            if self.repo.code_exists(code):
                continue
            try:
                url = self.repo.create(
                    user_id=user_id,
                    original_url=normalized_url,
                    short_code=code,
                    custom_alias=None,
                    title=title,
                    expires_at=expires_at,
                )
                self.cache.invalidate(code)
                self.cache.set_url(code, url.id, url.original_url, url.is_active, url.expires_at)
                return url
            except IntegrityError:
                self.db.rollback()
                continue

        raise AppException(
            "Unable to allocate a unique short code. Please try again.",
            status_code=503,
            error_code="CODE_GENERATION_EXHAUSTED",
        )

    def create_url(self, user_id: int, payload: URLCreateRequest) -> URLResponse:
        url = self._create_record(payload, user_id=user_id)
        return to_url_response(url)

    def create_public_url(self, payload: URLCreateRequest) -> PublicURLResponse:
        url = self._create_record(payload, user_id=None)
        return PublicURLResponse(
            original_url=url.original_url,
            short_code=url.short_code,
            short_url=build_short_url(url.short_code),
            custom_alias=url.custom_alias,
            expires_at=ensure_utc(url.expires_at),
            created_at=ensure_utc(url.created_at) or datetime.now(timezone.utc),
        )

    def list_urls(
        self,
        user_id: int,
        *,
        search: str | None = None,
        status_filter: str = "all",
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 10,
    ) -> PaginatedResponse[URLResponse]:
        items, total = self.repo.list_for_user(
            user_id,
            search=search,
            status_filter=status_filter,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        return PaginatedResponse(
            items=[to_url_response(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_url(self, user_id: int, url_id: int) -> URLResponse:
        url = self.repo.get_by_id_and_user(url_id, user_id)
        if not url:
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")
        return to_url_response(url)

    def update_url(self, user_id: int, url_id: int, payload: URLUpdateRequest) -> URLResponse:
        url = self.repo.get_by_id_and_user(url_id, user_id)
        if not url:
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")

        old_codes = {url.short_code, url.custom_alias}
        fields_set = payload.model_fields_set

        if "original_url" in fields_set and payload.original_url is not None:
            url.original_url = validate_and_normalize_url(
                payload.original_url, own_base_url=self.settings.base_url
            )

        if "title" in fields_set:
            url.title = payload.title.strip() if payload.title else None

        if "expires_at" in fields_set:
            url.expires_at = self._validate_expiration(payload.expires_at)

        if "is_active" in fields_set and payload.is_active is not None:
            url.is_active = payload.is_active

        if "custom_alias" in fields_set and payload.custom_alias:
            new_alias = validate_custom_alias(payload.custom_alias)
            if new_alias != url.short_code:
                existing = self.repo.get_by_code(new_alias)
                if existing and existing.id != url.id:
                    raise ConflictException(
                        f"The alias '{new_alias}' is already in use.",
                        error_code="ALIAS_TAKEN",
                    )
                url.custom_alias = new_alias
                url.short_code = new_alias

        try:
            updated = self.repo.update(url)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictException(
                "Alias is already in use.", error_code="ALIAS_TAKEN"
            ) from exc

        # Invalidate old & new keys so Redis never serves stale destinations
        codes_to_clear = old_codes | {updated.short_code, updated.custom_alias}
        self.cache.invalidate(*codes_to_clear)
        if updated.is_active and not is_url_expired(updated.expires_at):
            self.cache.set_url(
                updated.short_code,
                updated.id,
                updated.original_url,
                updated.is_active,
                updated.expires_at,
            )

        return to_url_response(updated)

    def delete_url(self, user_id: int, url_id: int) -> None:
        url = self.repo.get_by_id_and_user(url_id, user_id)
        if not url:
            raise NotFoundException("Short URL not found.", error_code="URL_NOT_FOUND")
        codes_to_clear = (url.short_code, url.custom_alias)
        self.repo.delete(url)
        self.cache.invalidate(*codes_to_clear)
