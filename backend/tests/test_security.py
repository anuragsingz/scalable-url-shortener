from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_ready_and_security_headers(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["x-frame-options"] == "DENY"
    assert "x-request-id" in health.headers

    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["checks"]["database"] == "ok"
    assert ready.json()["checks"]["redis"] == "ok"


def test_openapi_swagger_docs_available(client: TestClient) -> None:
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/urls" in paths
    assert "/api/v1/analytics/overview" in paths
    assert "/{short_code}" in paths
    assert client.get("/docs").status_code == 200
