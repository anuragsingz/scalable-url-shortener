from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)


class AppException(Exception):
    """Base application exception mapped cleanly to HTTP JSON responses."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "BAD_REQUEST",
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details


class NotFoundException(AppException):
    def __init__(self, message: str = "Resource not found", error_code: str = "NOT_FOUND") -> None:
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND, error_code=error_code)


class ConflictException(AppException):
    def __init__(self, message: str = "Resource already exists", error_code: str = "CONFLICT") -> None:
        super().__init__(message=message, status_code=status.HTTP_409_CONFLICT, error_code=error_code)


class UnauthorizedException(AppException):
    def __init__(
        self, message: str = "Authentication required", error_code: str = "UNAUTHORIZED"
    ) -> None:
        super().__init__(
            message=message, status_code=status.HTTP_401_UNAUTHORIZED, error_code=error_code
        )


class ForbiddenException(AppException):
    def __init__(self, message: str = "Permission denied", error_code: str = "FORBIDDEN") -> None:
        super().__init__(message=message, status_code=status.HTTP_403_FORBIDDEN, error_code=error_code)


class GoneException(AppException):
    def __init__(self, message: str = "Resource has expired", error_code: str = "EXPIRED") -> None:
        super().__init__(message=message, status_code=status.HTTP_410_GONE, error_code=error_code)


class ValidationException(AppException):
    def __init__(
        self, message: str = "Invalid input", error_code: str = "VALIDATION_ERROR", details: Any = None
    ) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code=error_code,
            details=details,
        )


def _error_payload(
    request: Request,
    error_code: str,
    message: str,
    details: Any | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "error": {
            "code": error_code,
            "message": message,
        }
    }
    if details is not None:
        body["error"]["details"] = details
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        body["error"]["request_id"] = request_id
    # Keep top-level detail for standard FastAPI/client compatibility
    body["detail"] = message
    return body


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    headers = {}
    if exc.status_code == status.HTTP_401_UNAUTHORIZED:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(request, exc.error_code, exc.message, exc.details),
        headers=headers,
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "HTTP error"
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(request, f"HTTP_{exc.status_code}", message),
        headers=getattr(exc, "headers", None),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        details.append({"field": loc, "message": err.get("msg", "Invalid value")})
    first_msg = details[0]["message"] if details else "Request validation failed"
    field_prefix = f"{details[0]['field']}: " if details and details[0]["field"] else ""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=_error_payload(
            request, "VALIDATION_ERROR", f"{field_prefix}{first_msg}", details
        ),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "Unhandled server exception",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "method": request.method,
            "path": request.url.path,
            "event": "unhandled_exception",
        },
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_payload(
            request, "INTERNAL_SERVER_ERROR", "An unexpected error occurred. Please try again later."
        ),
    )
