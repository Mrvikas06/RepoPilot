"""Tests for idempotent handling of duplicate background job delivery."""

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


def test_duplicate_job_delivery_executes_once(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite+pysqlite:///{(tmp_path / 'dup.db').as_posix()}")
    Base.metadata.create_all(engine)
    sf = create_session_factory(engine)

    with sf() as session:
        user = User(github_id=9, username="dupuser")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=9, full_name="dupuser/repo")
        session.add(repo)
        session.flush()
        run = ExecutionRun(user_id=user.id, repository_id=repo.id, status="QUEUED")
        session.add(run)
        session.commit()
        run_id = run.id

    executions = 0

    def fake_executor(_run_id: str, _payload: dict[str, object]) -> dict[str, object]:
        nonlocal executions
        executions += 1
        pkg = {"run_id": run_id, "base": "a" * 40, "tree": "b" * 40, "diff": "+x"}
        return {
            "__interrupt__": [SimpleNamespace(value=pkg)],
            "findings": [
                {"id": "1", "kind": "bug", "path": "m.py", "evidence": "x", "confirmed": True}
            ],
        }

    worker = RunWorker(sf, fake_executor)
    worker.enqueue(run_id, {"run_id": run_id})
    worker.enqueue(run_id, {"run_id": run_id})

    assert worker.process_one() is True
    assert worker.process_one() is True
    assert executions == 1

    with sf() as session:
        assert session.query(FindingRecord).filter_by(run_id=run_id).count() == 1
        events = [e.event_type for e in session.query(AuditEventRecord).filter_by(run_id=run_id)]
        assert events == ["RUN_STARTED", "PACKAGE_CREATED"]
    engine.dispose()
