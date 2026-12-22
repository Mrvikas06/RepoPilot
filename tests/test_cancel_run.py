"""Tests for safely cancelling active runs."""

from pathlib import Path

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.auth import create_session_token
from repopilot.config import Settings
from repopilot.db import Base, create_session_factory
from repopilot.models.entities import AuditEventRecord, ExecutionRun, Repository, User
from repopilot.worker import RunWorker


def _setup_client(tmp_path: Path) -> tuple[TestClient, object, int]:
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'cancel.db').as_posix()}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=db_url,
        session_secret="test-secret",
    )
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    with create_session_factory(app.state.engine)() as session:
        user = User(github_id=77, username="vikas")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=77, full_name="Mrvikas06/RepoPilot")
        session.add(repo)
        session.commit()
        token = create_session_token(user.id, settings.session_secret)
        repo_id = repo.id
    client = TestClient(app)
    client.cookies.set("repopilot_session", token)
    return client, app, repo_id


def test_cancel_active_run_and_reject_terminal_cancel(tmp_path: Path) -> None:
    client, app, repo_id = _setup_client(tmp_path)
    called: list[str] = []
    worker = RunWorker(app.state.session_factory, lambda rid, _p: called.append(rid) or {})
    app.state.worker = worker

    with client:
        created = client.post("/runs", json={"repository_id": repo_id})
        assert created.status_code == 201
        run_id = created.json()["id"]

        cancelled = client.post(f"/runs/{run_id}/cancel")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "CANCELLED"

        # Worker skips executing cancelled queued job
        assert worker.process_one() is True
        assert called == []

        with app.state.session_factory() as session:
            row = session.get(ExecutionRun, run_id)
            assert row is not None and row.status == "CANCELLED"
            events = [
                e.event_type
                for e in session.query(AuditEventRecord).filter_by(run_id=run_id)
            ]
            assert "RUN_CANCELLED" in events

        # Repository is unlocked for a new run
        second = client.post("/runs", json={"repository_id": repo_id})
        assert second.status_code == 201
        second_id = second.json()["id"]

        with app.state.session_factory() as session:
            row2 = session.get(ExecutionRun, second_id)
            assert row2 is not None
            row2.status = "COMPLETED"
            session.commit()

        bad = client.post(f"/runs/{second_id}/cancel")
        assert bad.status_code == 409
