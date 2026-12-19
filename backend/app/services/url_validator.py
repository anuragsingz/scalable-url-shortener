from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse, urlunparse

from app.core.exceptions import ValidationException

ALLOWED_SCHEMES = {"http", "https"}
MAX_URL_LENGTH = 2048
ALIAS_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{2,49}$")

# Reserved top-level paths that must never be claimed as short codes or aliases
RESERVED_ALIASES = frozenset(
    {
        "api",
        "health",
        "ready",
        "metrics",
        "docs",
        "redoc",
        "openapi.json",
        "favicon.ico",
        "robots.txt",
        "sitemap.xml",
        "login",
        "register",
        "signup",
        "logout",
        "dashboard",
        "urls",
        "links",
        "analytics",
        "settings",
        "profile",
        "admin",
        "static",
        "assets",
        "public",
        "about",
        "terms",
        "privacy",
        "404",
    }
)


def validate_and_normalize_url(raw_url: str, own_base_url: str | None = None) -> str:
    """
    Validate a destination URL strictly against unsafe schemes, malformed hosts,
    control characters, and optional self-redirect loops.
    """
    if not isinstance(raw_url, str):
        raise ValidationException("URL must be a valid string", error_code="INVALID_URL")

    url = raw_url.strip()
    if not url:
        raise ValidationException("URL cannot be empty", error_code="INVALID_URL")
    if len(url) > MAX_URL_LENGTH:
        raise ValidationException(
            f"URL exceeds maximum length of {MAX_URL_LENGTH} characters",
            error_code="URL_TOO_LONG",
        )
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in url):
        raise ValidationException(
            "URL contains invalid control characters", error_code="INVALID_URL"
        )

    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise ValidationException(
            "Only http:// and https:// URLs are allowed",
            error_code="UNSAFE_URL_SCHEME",
        )

    hostname = parsed.hostname
    if not hostname:
        raise ValidationException(
            "URL must include a valid domain or hostname", error_code="INVALID_URL"
        )

    # Reject whitespace inside netloc
    if any(ch.isspace() for ch in parsed.netloc):
        raise ValidationException("URL hostname cannot contain whitespace", error_code="INVALID_URL")

    # Reject bare single-label non-IP hostnames (e.g., "https://foo") except localhost in dev
    is_ip = False
    try:
        ipaddress.ip_address(hostname)
        is_ip = True
    except ValueError:
        pass

    if not is_ip and "." not in hostname and hostname.lower() != "localhost":
        raise ValidationException(
            "URL must include a valid domain name (e.g., https://example.com)",
            error_code="INVALID_URL",
        )

    # Prevent infinite self-redirect loops back to this shortener domain
    if own_base_url:
        own_parsed = urlparse(own_base_url)
        if (
            own_parsed.hostname
            and hostname.lower() == own_parsed.hostname.lower()
            and (parsed.port or (443 if scheme == "https" else 80))
            == (own_parsed.port or (443 if own_parsed.scheme == "https" else 80))
        ):
            raise ValidationException(
                "Cannot shorten a URL pointing to this shortener itself",
                error_code="SELF_REDIRECT_NOT_ALLOWED",
            )

    # Normalize scheme and lowercase host while preserving path, query, and fragment
    netloc = parsed.netloc
    if parsed.hostname and parsed.hostname != parsed.hostname.lower():
        netloc = netloc.replace(parsed.hostname, parsed.hostname.lower(), 1)

    normalized = urlunparse((scheme, netloc, parsed.path or "", parsed.params, parsed.query, parsed.fragment))
    return normalized


def validate_custom_alias(alias: str) -> str:
    """Validate a custom short URL alias."""
    cleaned = alias.strip()
    if not ALIAS_PATTERN.match(cleaned):
        raise ValidationException(
            "Custom alias must be 3–50 characters, start with a letter or number, "
            "and contain only letters, numbers, hyphens (-), or underscores (_).",
            error_code="INVALID_ALIAS",
        )
    if cleaned.lower() in RESERVED_ALIASES:
        raise ValidationException(
            f"The alias '{cleaned}' is reserved and cannot be used.",
            error_code="RESERVED_ALIAS",
        )
    return cleaned
