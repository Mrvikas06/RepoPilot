"""Tests enforcing authentication and ownership across all run endpoints."""

from pathlib import Path

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.auth import create_session_token
from repopilot.config import Settings
from repopilot.db import Base, create_session_factory
from repopilot.models.entities import Repository, User


def test_unauthorized_and_cross_user_run_access_is_blocked(tmp_path: Path) -> None:
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'authz.db').as_posix()}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=db_url,
        session_secret="test-secret",
    )
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    with create_session_factory(app.state.engine)() as session:
        owner = User(github_id=1, username="owner")
        attacker = User(github_id=2, username="attacker")
        session.add_all([owner, attacker])
        session.flush()
        repo = Repository(owner_id=owner.id, installation_id=1, full_name="owner/repo")
        session.add(repo)
        session.commit()
        owner_id, attacker_id, repo_id = owner.id, attacker.id, repo.id

    client = TestClient(app)
    owner_headers = {"Authorization": f"Bearer {create_session_token(owner_id, 'test-secret')}"}
    attacker_headers = {
        "Authorization": f"Bearer {create_session_token(attacker_id, 'test-secret')}"
    }

    created = client.post("/runs", json={"repository_id": repo_id}, headers=owner_headers)
    run_id = created.json()["id"]

    # Unauthenticated requests -> 401
    assert client.post("/runs", json={"repository_id": repo_id}).status_code == 401
    assert client.get(f"/runs/{run_id}").status_code == 401

    # Cross-user requests -> 403 across every endpoint
    assert (
        client.post("/runs", json={"repository_id": repo_id}, headers=attacker_headers).status_code
        == 403
    )
    assert client.get(f"/runs/{run_id}", headers=attacker_headers).status_code == 403
    assert client.get(f"/runs/{run_id}/events", headers=attacker_headers).status_code == 403
    assert client.get(f"/runs/{run_id}/review", headers=attacker_headers).status_code == 403
    assert (
        client.post(
            f"/runs/{run_id}/approve",
            json={"base": "a", "tree": "b", "plan_hash": "c", "report_hash": "d"},
            headers=attacker_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/runs/{run_id}/request-changes",
            json={"feedback": "hijack"},
            headers=attacker_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(f"/runs/{run_id}/reject", json={}, headers=attacker_headers).status_code
        == 403
    )
