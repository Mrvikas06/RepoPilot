"""Tests for FastAPI application factory and error handling."""

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.config import Settings
from repopilot.errors import NotFoundError


def test_create_app_sets_title_and_handles_domain_errors():
    settings = Settings(_env_file=None, environment="test")
    app = create_app(settings)

    @app.get("/boom")
    def boom():
        raise NotFoundError("missing run")

    client = TestClient(app)
    resp = client.get("/boom")
    assert app.title == "RepoPilot AI"
    assert resp.status_code == 404
    assert resp.json() == {"error": "not_found", "detail": "missing run"}
