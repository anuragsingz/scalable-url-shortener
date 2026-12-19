from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings


def test_rate_limit_enforced_with_headers(client: TestClient) -> None:
    settings = get_settings()
    original_limit = settings.rate_limit_public_shorten_per_minute
    settings.rate_limit_public_shorten_per_minute = 2
    try:
        r1 = client.post("/api/v1/urls/public", json={"original_url": "https://example.com/1"})
        assert r1.status_code == 201
        assert r1.headers["x-ratelimit-limit"] == "2"
        assert r1.headers["x-ratelimit-remaining"] == "1"

        r2 = client.post("/api/v1/urls/public", json={"original_url": "https://example.com/2"})
        assert r2.status_code == 201
        assert r2.headers["x-ratelimit-remaining"] == "0"

        r3 = client.post("/api/v1/urls/public", json={"original_url": "https://example.com/3"})
        assert r3.status_code == 429
        assert "retry-after" in r3.headers
    finally:
        settings.rate_limit_public_shorten_per_minute = original_limit
