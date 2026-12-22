"""Tests for preventing concurrent active runs on the same repository."""

from pathlib import Path

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.auth import create_session_token
from repopilot.config import Settings
from repopilot.db import Base, create_session_factory
from repopilot.models.entities import ExecutionRun, Repository, User


def _setup_client(tmp_path: Path) -> tuple[TestClient, object, int]:
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'concurrent.db').as_posix()}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=db_url,
        session_secret="test-secret",
    )
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    with create_session_factory(app.state.engine)() as session:
        user = User(github_id=101, username="vikas")
        session.add(user)
        session.flush()
        repo = Repository(
            owner_id=user.id,
            installation_id=303,
            full_name="Mrvikas06/RepoPilot",
        )
        session.add(repo)
        session.commit()
        token = create_session_token(user.id, settings.session_secret)
        repo_id = repo.id
    client = TestClient(app)
    client.cookies.set("repopilot_session", token)
    return client, app, repo_id


def test_rejects_concurrent_active_run_on_same_repository(tmp_path: Path) -> None:
    client, app, repo_id = _setup_client(tmp_path)
    with client:
        first = client.post("/runs", json={"repository_id": repo_id})
        assert first.status_code == 201
        run_id = first.json()["id"]

        second = client.post("/runs", json={"repository_id": repo_id})
        assert second.status_code == 409
        assert second.json()["error"] == "conflict"

        # Mark first run as terminal; creating a new run should now succeed
        with app.state.session_factory() as session:
            run = session.get(ExecutionRun, run_id)
            assert run is not None
            run.status = "COMPLETED"
            session.commit()

        third = client.post("/runs", json={"repository_id": repo_id})
        assert third.status_code == 201
