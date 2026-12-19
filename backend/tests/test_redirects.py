from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.url import ShortURL


def test_redirect_returns_302_and_target(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://www.python.org/downloads/", "custom_alias": "py-dl"},
    )
    assert created.status_code == 201

    resp = client.get("/py-dl", follow_redirects=False)
    assert resp.status_code == 302
    assert resp.headers["location"] == "https://www.python.org/downloads/"
    assert resp.headers["x-cache"] == "HIT"  # Warmed on create


def test_invalid_and_expired_and_inactive_redirects(
    client: TestClient,
    auth_headers: dict[str, str],
    db_session: Session,
) -> None:
    # Missing code -> 404
    assert client.get("/nonexistent-code-99", follow_redirects=False).status_code == 404

    # Expired link -> 410 Gone
    expired_row = ShortURL(
        user_id=None,
        original_url="https://example.com/old",
        short_code="expired1",
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        is_active=True,
    )
    db_session.add(expired_row)
    db_session.commit()
    assert client.get("/expired1", follow_redirects=False).status_code == 410

    # Deactivated link -> 410 Gone
    created = client.post(
        "/api/v1/urls",
        headers=auth_headers,
        json={"original_url": "https://example.com/paused", "custom_alias": "paused-link"},
    )
    url_id = created.json()["id"]
    upd = client.put(f"/api/v1/urls/{url_id}", headers=auth_headers, json={"is_active": False})
    assert upd.status_code == 200
    assert client.get("/paused-link", follow_redirects=False).status_code == 410
