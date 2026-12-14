"""Tests for health check endpoints."""

from fastapi.testclient import TestClient

from repopilot import __version__
from repopilot.app import create_app
from repopilot.config import Settings


def test_health_check_returns_ok():
    settings = Settings(_env_file=None, environment="test")
    client = TestClient(create_app(settings))
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {
        "status": "ok",
        "environment": "test",
        "version": __version__,
    }


def test_database_health_check_ok():
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url="sqlite+pysqlite:///:memory:",
    )
    client = TestClient(create_app(settings))
    resp = client.get("/health/db")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}


def test_database_health_check_unavailable():
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url="postgresql+psycopg://invalid:invalid@127.0.0.1:1/missing",
    )
    client = TestClient(create_app(settings))
    resp = client.get("/health/db")
    assert resp.status_code == 503
    body = resp.json()
    assert body["error"] == "database_error"
