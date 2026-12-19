from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.services.shortcode import decode_base62, encode_base62, generate_short_code


def test_base62_roundtrip() -> None:
    for value in (0, 1, 61, 62, 12345, 999999999, 62**7 - 1):
        encoded = encode_base62(value)
        assert decode_base62(encoded) == value
    code = generate_short_code(7)
    assert len(code) == 7
    assert decode_base62(code) >= 0


def test_create_list_search_update_delete_url(client: TestClient, auth_headers: dict[str, str]) -> None:
    create = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={
            "original_url": "https://www.example.com/products/electronics/smartphones",
            "title": "Smartphones Page",
        },
    )
    assert create.status_code == 201
    url = create.json()
    assert url["original_url"] == "https://www.example.com/products/electronics/smartphones"
    assert len(url["short_code"]) == 7
    assert url["short_url"].endswith(f"/{url['short_code']}")
    assert url["is_active"] is True
    assert url["is_expired"] is False

    # List & search
    listing = client.get("/api/v1/urls?search=smartphones&page=1&page_size=10", headers=auth_headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == url["id"]

    # Update
    upd = client.put(
        f"/api/v1/urls/{url['id']}",
        headers=auth_headers,
        json={"title": "Updated Title", "original_url": "https://example.org/new-target"},
    )
    assert upd.status_code == 200
    assert upd.json()["title"] == "Updated Title"
    assert upd.json()["original_url"] == "https://example.org/new-target"

    # Delete
    deleted = client.delete(f"/api/v1/urls/{url['id']}", headers=auth_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/urls/{url['id']}", headers=auth_headers).status_code == 404


def test_custom_alias_and_duplicate_conflict(client: TestClient, auth_headers: dict[str, str]) -> None:
    first = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://example.com/one", "custom_alias": "launch-2026"},
    )
    assert first.status_code == 201
    assert first.json()["short_code"] == "launch-2026"
    assert first.json()["custom_alias"] == "launch-2026"

    dup = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://example.com/two", "custom_alias": "launch-2026"},
    )
    assert dup.status_code == 409


def test_reserved_alias_and_invalid_urls(client: TestClient, auth_headers: dict[str, str]) -> None:
    for bad_url in (
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "ftp://example.com/file",
        "not-a-url",
        "http://testserver/abc",  # self-redirect loop
        "",
    ):
        resp = client.post("/api/v1/urls", headers=auth_headers, json={"original_url": bad_url})
        assert resp.status_code == 422, f"Expected 422 for {bad_url!r}, got {resp.status_code}"

    reserved = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://example.com", "custom_alias": "health"},
    )
    assert reserved.status_code == 422


def test_past_expiration_rejected_and_public_shorten_works(client: TestClient) -> None:
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    pub = client.post(
        "/api/v1/urls/public",
        json={"original_url": "https://example.com/public-link"},
    )
    assert pub.status_code == 201
    assert pub.json()["short_code"]

    # Auth required for private endpoint
    unauth = client.post("/api/v1/urls", json={"original_url": "https://example.com"})
    assert unauth.status_code == 401

    bad_exp = client.post(
        "/api/v1/urls/public",
        json={"original_url": "https://example.com/expired", "expires_at": past},
    )
    assert bad_exp.status_code == 422


def test_user_cannot_access_other_users_urls(
    client: TestClient,
    auth_headers: dict[str, str],
    second_user_headers: dict[str, str],
) -> None:
    created = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://secret.example.com/private"},
    )
    assert created.status_code == 201
    url_id = created.json()["id"]

    # Bob cannot read, update, delete, or view analytics of Alice's URL
    assert client.get(f"/api/v1/urls/{url_id}", headers=second_user_headers).status_code == 404
    assert (
        client.put(
            f"/api/v1/urls/{url_id}",
            headers=second_user_headers,
            json={"title": "Hacked"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/urls/{url_id}", headers=second_user_headers).status_code == 404
    assert (
        client.get(f"/api/v1/analytics/{url_id}", headers=second_user_headers).status_code == 404
    )
