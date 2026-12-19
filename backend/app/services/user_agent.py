from __future__ import annotations

from urllib.parse import urlparse

from user_agents import parse as parse_ua


def parse_device_and_browser(user_agent_header: str | None) -> tuple[str, str]:
    """Classify device category and browser family from a User-Agent string."""
    if not user_agent_header:
        return "unknown", "unknown"

    ua = parse_ua(user_agent_header)

    if ua.is_bot:
        device_type = "bot"
    elif ua.is_mobile:
        device_type = "mobile"
    elif ua.is_tablet:
        device_type = "tablet"
    elif ua.is_pc:
        device_type = "desktop"
    else:
        device_type = "other"

    browser_family = (ua.browser.family or "unknown").strip()
    if not browser_family or browser_family.lower() == "other":
        browser_family = "Other"
    # Normalize common mobile/desktop browser variants cleanly
    browser_family = browser_family[:64]
    return device_type, browser_family


def normalize_referrer(referrer_header: str | None) -> str | None:
    """Normalize HTTP Referer header to its hostname (or None for direct traffic)."""
    if not referrer_header:
        return None
    raw = referrer_header.strip()
    if not raw:
        return None
    try:
        parsed = urlparse(raw)
        if parsed.scheme.lower() in ("http", "https") and parsed.hostname:
            return parsed.hostname.lower()[:512]
    except Exception:
        return None
    return None
