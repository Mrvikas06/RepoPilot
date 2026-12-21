"""Tests for GitHub OAuth login flow, session protection, and run ownership."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.auth import get_owned_repository, get_owned_run
from repopilot.config import Settings
from repopilot.db import Base, create_session_factory
from repopilot.errors import ForbiddenError, NotFoundError
from repopilot.models.entities import ExecutionRun, Repository, User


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


def test_get_owned_run_and_repository_enforce_ownership(tmp_path: Path) -> None:
    client = _test_client(tmp_path)
    engine = client.app.state.engine  # type: ignore[union-attr]
    with create_session_factory(engine)() as session:
        owner = User(github_id=1, username="owner")
        other = User(github_id=2, username="other")
        session.add_all([owner, other])
        session.flush()
        repo = Repository(owner_id=owner.id, installation_id=1, full_name="owner/r")
        session.add(repo)
        session.flush()
        run = ExecutionRun(user_id=owner.id, repository_id=repo.id)
        session.add(run)
        session.commit()

        assert get_owned_repository(session, repo.id, owner).id == repo.id
        assert get_owned_run(session, run.id, owner).id == run.id

        with pytest.raises(ForbiddenError):
            get_owned_repository(session, repo.id, other)
        with pytest.raises(ForbiddenError):
            get_owned_run(session, run.id, other)
        with pytest.raises(NotFoundError):
            get_owned_run(session, "missing-run", owner)
