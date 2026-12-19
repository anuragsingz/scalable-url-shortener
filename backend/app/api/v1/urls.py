from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.url import PublicURLResponse, URLCreateRequest, URLResponse, URLUpdateRequest
from app.services.url_service import URLService

router = APIRouter(prefix="/urls", tags=["URL Management"])


@router.post("/public", response_model=PublicURLResponse, status_code=status.HTTP_201_CREATED)
def create_public_url(
    payload: URLCreateRequest,
    db: Session = Depends(get_db),
) -> PublicURLResponse:
    """
    Create a shortened URL without authentication (used by the landing page).
    Subject to stricter per-IP rate limiting; unowned links are not visible on any user dashboard.
    """
    return URLService(db).create_public_url(payload)


@router.post("", response_model=URLResponse, status_code=status.HTTP_201_CREATED)
def create_url(
    payload: URLCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> URLResponse:
    """Create a shortened URL owned by the authenticated user."""
    return URLService(db).create_url(current_user.id, payload)


@router.get("", response_model=PaginatedResponse[URLResponse])
def list_urls(
    search: str | None = Query(default=None, max_length=200),
    status_filter: Literal["all", "active", "expired", "inactive"] = Query(
        default="all", alias="status"
    ),
    sort_by: Literal["created_at", "click_count", "expires_at", "short_code"] = Query(
        default="created_at"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[URLResponse]:
    """List, search, filter, sort, and paginate the authenticated user's URLs."""
    return URLService(db).list_urls(
        current_user.id,
        search=search,
        status_filter=status_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/{url_id}", response_model=URLResponse)
def get_url(
    url_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> URLResponse:
    """Retrieve a single URL owned by the authenticated user."""
    return URLService(db).get_url(current_user.id, url_id)


@router.put("/{url_id}", response_model=URLResponse)
def update_url(
    url_id: int,
    payload: URLUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> URLResponse:
    """Update destination URL, custom alias, title, expiration, or active status."""
    return URLService(db).update_url(current_user.id, url_id, payload)


@router.delete("/{url_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_url(
    url_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a URL owned by the authenticated user and invalidate its Redis cache entry."""
    URLService(db).delete_url(current_user.id, url_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
