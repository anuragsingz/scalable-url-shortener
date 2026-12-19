from __future__ import annotations

import fakeredis
from fastapi.testclient import TestClient


def test_redis_cache_miss_then_hit_and_invalidation(
    client: TestClient,
    auth_headers: dict[str, str],
    reset_state: fakeredis.FakeRedis,
) -> None:
    created = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://example.com/initial", "custom_alias": "cached-url"},
    )
    assert created.status_code == 201
    url_id = created.json()["id"]

    # Evict cache to simulate a cold cache miss
    reset_state.delete("url:cached-url")
    miss = client.get("/cached-url", follow_redirects=False)
    assert miss.status_code == 302
    assert miss.headers["x-cache"] == "MISS"

    # Next request must hit Redis
    hit = client.get("/cached-url", follow_redirects=False)
    assert hit.status_code == 302
    assert hit.headers["x-cache"] == "HIT"

    # Update destination -> cache invalidated and refreshed immediately
    upd = client.put(
        f"/api/v1/urls/{url_id}",
        headers=auth_headers,
        json={"original_url": "https://example.com/updated", "custom_alias": "renamed-url"},
    )
    assert upd.status_code == 200
    assert reset_state.get("url:cached-url") is None
    assert client.get("/cached-url", follow_redirects=False).status_code == 404

    renamed = client.get("/renamed-url", follow_redirects=False)
    assert renamed.status_code == 302
    assert renamed.headers["location"] == "https://example.com/updated"

    # Delete invalidates Redis key
    assert client.delete(f"/api/v1/urls/{url_id}", headers=auth_headers).status_code == 204
    assert reset_state.get("url:renamed-url") is None
    assert client.get("/renamed-url", follow_redirects=False).status_code == 404


def test_negative_caching_shields_db(
    client: TestClient,
    reset_state: fakeredis.FakeRedis,
) -> None:
    assert client.get("/does-not-exist", follow_redirects=False).status_code == 404
    assert reset_state.get("url:does-not-exist") == "__NOT_FOUND__"
