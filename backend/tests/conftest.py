from __future__ import annotations

import os
from collections.abc import Generator

# Configure test environment before importing app modules
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_sniplink.db"
os.environ["BASE_URL"] = "http://testserver"
os.environ["CACHE_ENABLED"] = "true"
os.environ["RATE_LIMIT_ENABLED"] = "true"
os.environ["RATE_LIMIT_API_PER_MINUTE"] = "1000"
os.environ["RATE_LIMIT_AUTH_PER_MINUTE"] = "1000"
os.environ["RATE_LIMIT_PUBLIC_SHORTEN_PER_MINUTE"] = "1000"
os.environ["RATE_LIMIT_REDIRECT_PER_MINUTE"] = "1000"
os.environ["SECRET_KEY"] = "test-secret-key-for-automated-tests-only-1234567890"
os.environ["VISITOR_HASH_SECRET"] = "test-visitor-hash-secret-only-1234567890"

import fakeredis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.db.redis import set_redis_client
from app.db.session import get_db, reset_db_engine
from app.main import create_app
from app.middleware.rate_limit import reset_memory_rate_limiter
from app.models import Base

# Shared in-memory SQLite database across connections (including background tasks)
_TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestingSessionLocal = sessionmaker(bind=_TEST_ENGINE, autocommit=False, autoflush=False)


@pytest.fixture(autouse=True)
def reset_state() -> Generator[fakeredis.FakeRedis, None, None]:
    """Give every test a fresh database schema, fresh FakeRedis, and cleared limiter."""
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=_TEST_ENGINE)
    Base.metadata.create_all(bind=_TEST_ENGINE)

    reset_db_engine(_TEST_ENGINE)
    fake_redis = fakeredis.FakeRedis(decode_responses=True)
    set_redis_client(fake_redis)
    reset_memory_rate_limiter()

    yield fake_redis

    fake_redis.flushall()
    set_redis_client(None)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    session = _TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        db = _TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def second_user_headers(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "username": "bob",
            "email": "bob@example.com",
            "password": "AnotherPassword456!",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
