from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.middleware.rate_limit import get_client_ip
from app.services.redirect_service import RedirectService, record_click_background

router = APIRouter(tags=["Redirection"])


@router.get("/{short_code}", include_in_schema=True)
def redirect_short_url(
    short_code: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """
    Redirect a short URL code or custom alias to its original destination.
    Uses Redis read-through caching and records click analytics asynchronously.
    """
    settings = get_settings()
    url_id, original_url, cache_status = RedirectService(db).resolve(short_code)

    country: str | None = None
    if settings.geoip_header_name:
        raw_country = request.headers.get(settings.geoip_header_name)
        if raw_country and raw_country.strip() not in ("", "XX", "T1"):
            country = raw_country.strip().upper()[:64]

    background_tasks.add_task(
        record_click_background,
        url_id=url_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
        referrer=request.headers.get("Referer"),
        country=country,
    )

    response = RedirectResponse(
        url=original_url,
        status_code=settings.redirect_status_code,
    )
    response.headers["X-Cache"] = cache_status
    # Prevent stale browser caching when using 302 so analytics & expiration stay accurate
    if settings.redirect_status_code == 302:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response
