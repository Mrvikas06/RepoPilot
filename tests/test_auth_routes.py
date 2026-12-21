"""Tests for GitHub OAuth login flow, session protection, and run ownership."""

from pathlib import Path

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.config import Settings
from repopilot.db import Base


def _test_client(tmp_path: Path) -> TestClient:
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'api.db').as_posix()}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=db_url,
        github_oauth_client_id="cid_123",
        github_oauth_client_secret="csec_123",
        session_secret="test-secret",
    )
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    app.state.oauth_user_fetcher = lambda code: {
        "id": 777,
        "login": f"user_{code}",
        "avatar_url": "https://example.com/u.png",
    }
    return TestClient(app)


def test_github_login_and_callback_creates_user_and_session(tmp_path: Path) -> None:
    client = _test_client(tmp_path)
    login_resp = client.get("/auth/github/login")
    assert login_resp.status_code == 200
    assert "client_id=cid_123" in login_resp.json()["authorize_url"]

    cb_resp = client.get("/auth/github/callback", params={"code": "abc"})
    assert cb_resp.status_code == 200
    body = cb_resp.json()
    assert body["user"]["username"] == "user_abc"
    assert "repopilot_session" in cb_resp.cookies


def test_protected_me_route_requires_valid_session(tmp_path: Path) -> None:
    client = _test_client(tmp_path)
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer bad.token"}).status_code == 401

    cb_resp = client.get("/auth/github/callback", params={"code": "alice"})
    token = cb_resp.json()["token"]

    me_resp = client.get("/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "user_alice"

    bearer_resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert bearer_resp.status_code == 200
