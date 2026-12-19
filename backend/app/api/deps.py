from __future__ import annotations

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedException
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repo import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and return the authenticated User."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise UnauthorizedException(
            "Missing or invalid authorization token.", error_code="MISSING_TOKEN"
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.ExpiredSignatureError,):
        raise UnauthorizedException("Access token has expired.", error_code="TOKEN_EXPIRED")
    except (jwt.PyJWTError, KeyError, ValueError):
        raise UnauthorizedException("Invalid access token.", error_code="INVALID_TOKEN")

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise UnauthorizedException("User account no longer exists.", error_code="USER_NOT_FOUND")
    return user
