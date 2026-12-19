from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

# Argon2id with secure OWASP-recommended parameters
_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its Argon2id hash."""
    try:
        return _hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def needs_rehash(hashed_password: str) -> bool:
    """Return True if password hash parameters should be upgraded."""
    try:
        return _hasher.check_needs_rehash(hashed_password)
    except (InvalidHashError, ValueError):
        return False


def create_access_token(
    subject: str | int,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token. Returns (token, expires_in_seconds)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    delta = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    expire = now + delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
    }
    if extra_claims:
        payload.update(extra_claims)

    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, int(delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token. Raises jwt.PyJWTError on failure."""
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "iat"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return payload


def hash_visitor_identifier(ip_address: str, user_agent: str) -> str:
    """
    Create a privacy-conscious daily-rotating anonymous visitor identifier.

    Uses HMAC-SHA256 keyed with VISITOR_HASH_SECRET + UTC date so:
    - Raw IP addresses are NEVER stored in the database.
    - Identifiers cannot be correlated across different days.
    - Provides approximate daily unique visitor counts (limitations documented in docs/).
    """
    settings = get_settings()
    day_bucket = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    key = f"{settings.visitor_hash_secret}:{day_bucket}".encode("utf-8")
    message = f"{ip_address}|{user_agent}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()[:32]
