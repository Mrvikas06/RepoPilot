"""Tests for the background execution job worker."""

import json
from pathlib import Path
from types import SimpleNamespace

from repopilot.db import Base, create_db_engine, create_session_factory
from repopilot.models.entities import (
    AuditEventRecord,
    ExecutionRun,
    FindingRecord,
    Repository,
    User,
)
from repopilot.worker import RunWorker


def test_run_worker_processes_queued_job_and_persists_interrupt_package(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite+pysqlite:///{(tmp_path / 'w.db').as_posix()}")
    Base.metadata.create_all(engine)
    sf = create_session_factory(engine)

    with sf() as session:
        user = User(github_id=1, username="wuser")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="wuser/repo")
        session.add(repo)
        session.flush()
        run = ExecutionRun(user_id=user.id, repository_id=repo.id)
        session.add(run)
        session.commit()
        run_id = run.id

    def fake_executor(_run_id: str, _payload: dict[str, object]) -> dict[str, object]:
        pkg = {"run_id": run_id, "base": "a" * 40, "tree": "b" * 40, "diff": "+x"}
        return {
            "__interrupt__": [SimpleNamespace(value=pkg)],
            "findings": [
                {"id": "1", "kind": "bug", "path": "m.py", "evidence": "a-b", "confirmed": True}
            ],
        }

    worker = RunWorker(sf, fake_executor)
    worker.enqueue(run_id, {"run_id": run_id})
    assert worker.process_one() is True

    with sf() as session:
        refreshed = session.get(ExecutionRun, run_id)
        assert refreshed is not None
        assert refreshed.status == "AWAITING_APPROVAL"
        assert json.loads(refreshed.package_json)["tree"] == "b" * 40
        assert session.query(FindingRecord).filter_by(run_id=run_id).count() == 1
        events = [e.event_type for e in session.query(AuditEventRecord).filter_by(run_id=run_id)]
        assert events == ["RUN_STARTED", "PACKAGE_CREATED"]
    engine.dispose()


def test_recover_stuck_runs_marks_stale_running_jobs_failed(tmp_path: Path) -> None:
    from datetime import UTC, datetime, timedelta

    engine = create_db_engine(f"sqlite+pysqlite:///{(tmp_path / 'stuck.db').as_posix()}")
    Base.metadata.create_all(engine)
    sf = create_session_factory(engine)

    now = datetime.now(UTC)
    with sf() as session:
        user = User(github_id=2, username="stuckuser")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=2, full_name="stuckuser/repo")
        session.add(repo)
        session.flush()

        stale = ExecutionRun(
            user_id=user.id,
            repository_id=repo.id,
            status="RUNNING",
            updated_at=now - timedelta(minutes=15),
        )
        fresh = ExecutionRun(
            user_id=user.id,
            repository_id=repo.id,
            status="RUNNING",
            updated_at=now - timedelta(seconds=10),
        )
        session.add_all([stale, fresh])
        session.commit()
        stale_id, fresh_id = stale.id, fresh.id

    worker = RunWorker(sf, lambda _id, _p: {})
    recovered = worker.recover_stuck_runs(stale_after_seconds=300.0, now=now)
    assert recovered == [stale_id]

    with sf() as session:
        s_row = session.get(ExecutionRun, stale_id)
        f_row = session.get(ExecutionRun, fresh_id)
        assert s_row is not None and s_row.status == "FAILED"
        assert "Recovered stuck background job" in s_row.error_message
        assert f_row is not None and f_row.status == "RUNNING"
        events = [e.event_type for e in session.query(AuditEventRecord).filter_by(run_id=stale_id)]
        assert events == ["RUN_RECOVERED"]
    engine.dispose()
