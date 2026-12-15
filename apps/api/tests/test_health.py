"""Unit tests: health liveness, unified errors, request-id, CORS. Offline."""

import re

from fastapi.testclient import TestClient


def test_health_ok_without_database(client: TestClient) -> None:
    """Liveness must return 200 even when the database is unreachable."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_request_id_generated(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    request_id = resp.headers.get("X-Request-ID")
    assert request_id is not None
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)


def test_request_id_echoed(client: TestClient) -> None:
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "test-id-123"})
    assert resp.headers["X-Request-ID"] == "test-id-123"


def test_health_db_503_unified_error(client: TestClient) -> None:
    resp = client.get("/api/v1/health/db", headers={"X-Request-ID": "db-fail-1"})
    assert resp.status_code == 503
    body = resp.json()
    assert set(body.keys()) == {"code", "message", "request_id"}
    assert body["code"] == "database_unavailable"
    assert body["request_id"] == resp.headers["X-Request-ID"] == "db-fail-1"


def test_404_unified_error(client: TestClient) -> None:
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert set(body.keys()) == {"code", "message", "request_id"}
    assert body["request_id"] == resp.headers["X-Request-ID"]


def test_cors_allowed_origin(client: TestClient) -> None:
    resp = client.get("/api/v1/health", headers={"Origin": "http://localhost:3000"})
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_disallowed_origin(client: TestClient) -> None:
    resp = client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in resp.headers