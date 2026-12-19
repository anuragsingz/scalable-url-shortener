from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_login_and_me_flow(client: TestClient) -> None:
    # Register
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "devuser",
            "email": "DevUser@Example.com",
            "password": "SecurePassword123!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["email"] == "devuser@example.com"
    assert data["user"]["username"] == "devuser"
    assert "hashed_password" not in data["user"]

    # Login (case-insensitive email)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "devuser@example.com", "password": "SecurePassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # /me
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "devuser"

    # Logout
    logout = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout.status_code == 200


def test_duplicate_email_and_username_rejected(client: TestClient) -> None:
    payload = {"username": "unique1", "email": "u1@example.com", "password": "Password123!"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201

    dup_email = {"username": "unique2", "email": "u1@example.com", "password": "Password123!"}
    assert client.post("/api/v1/auth/register", json=dup_email).status_code == 409

    dup_user = {"username": "unique1", "email": "u2@example.com", "password": "Password123!"}
    assert client.post("/api/v1/auth/register", json=dup_user).status_code == 409


def test_invalid_login_and_missing_token(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"username": "charlie", "email": "charlie@example.com", "password": "Password123!"},
    )

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "charlie@example.com", "password": "WrongPassword!"},
    )
    assert bad_pw.status_code == 401

    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code
        == 401
    )


def test_update_profile_and_change_password(client: TestClient, auth_headers: dict[str, str]) -> None:
    upd = client.put(
        "/api/v1/auth/me",
        headers=auth_headers,
        json={"username": "alice_updated", "email": "alice.new@example.com"},
    )
    assert upd.status_code == 200
    assert upd.json()["username"] == "alice_updated"
    assert upd.json()["email"] == "alice.new@example.com"

    # Change password with wrong current fails
    bad = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={"current_password": "wrong", "new_password": "NewStrongPassword999!"},
    )
    assert bad.status_code == 422

    # Valid change
    ok = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={"current_password": "StrongPassword123!", "new_password": "NewStrongPassword999!"},
    )
    assert ok.status_code == 200

    # New password works
    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "alice.new@example.com", "password": "NewStrongPassword999!"},
    )
    assert relogin.status_code == 200
