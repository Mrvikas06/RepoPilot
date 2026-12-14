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
