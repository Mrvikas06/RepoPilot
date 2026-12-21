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
