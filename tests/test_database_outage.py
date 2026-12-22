"""Tests for graceful database outage handling."""

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from repopilot.app import create_app
from repopilot.config import Settings


def test_db_health_returns_503_on_outage_while_liveness_stays_up(monkeypatch) -> None:
    app = create_app(
        Settings(
            _env_file=None,
            environment="test",
            database_url="sqlite:///:memory:",
        )
    )

    def broken_connect():
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(app.state.engine, "connect", broken_connect)

    with TestClient(app) as client:
        liveness = client.get("/health")
        assert liveness.status_code == 200
        assert liveness.json()["status"] == "ok"

        readiness = client.get("/health/db")
        assert readiness.status_code == 503
        body = readiness.json()
        assert body["error"] == "database_error"
        assert "postgresql://" not in body["detail"]
