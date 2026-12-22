"""Background job worker executing RepoPilot runs and persisting results."""

import json
import queue
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from repopilot.models.entities import AuditEventRecord, ExecutionRun, FindingRecord

GraphExecutor = Callable[[str, dict[str, Any]], dict[str, Any]]


class RunWorker:
    """In-process background worker consuming queued execution runs."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        executor: GraphExecutor,
    ) -> None:
        self._session_factory = session_factory
        self._executor = executor
        self._queue: queue.Queue[tuple[str, dict[str, Any]]] = queue.Queue()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._cancelled: set[str] = set()
        self._cancel_lock = threading.Lock()

    def cancel(self, run_id: str) -> None:
        """Mark a run ID as cancelled so queued or in-flight work does not commit state."""
        with self._cancel_lock:
            self._cancelled.add(run_id)

    def is_cancelled(self, run_id: str) -> bool:
        """Return True if `run_id` has been cancelled."""
        with self._cancel_lock:
            return run_id in self._cancelled

    def enqueue(self, run_id: str, payload: dict[str, Any]) -> None:
        """Enqueue a run ID and its input payload for asynchronous execution."""
        self._queue.put((run_id, payload))

    def process_one(self, *, timeout: float = 0.05) -> bool:
        """Process a single queued job if available; return True if one was processed."""
        try:
            run_id, payload = self._queue.get(timeout=timeout)
        except queue.Empty:
            return False

        try:
            self._execute_job(run_id, payload)
        finally:
            self._queue.task_done()
        return True

    def _execute_job(self, run_id: str, payload: dict[str, Any]) -> None:
        with self._session_factory() as session:
            run = session.get(ExecutionRun, run_id)
            if run is None or run.status == "CANCELLED" or self.is_cancelled(run_id):
                return
            run.status = "RUNNING"
            session.add(AuditEventRecord(run_id=run_id, event_type="RUN_STARTED"))
            session.commit()

        try:
            out = self._executor(run_id, payload)
        except Exception as exc:
            with self._session_factory() as session:
                run = session.get(ExecutionRun, run_id)
                if run is not None:
                    run.status = "FAILED"
                    run.error_message = str(exc)
                    session.add(
                        AuditEventRecord(run_id=run_id, event_type="RUN_FAILED", detail=str(exc))
                    )
                    session.commit()
            return

        with self._session_factory() as session:
            run = session.get(ExecutionRun, run_id)
            if run is None or run.status == "CANCELLED" or self.is_cancelled(run_id):
                return

            if "__interrupt__" in out:
                pkg = out["__interrupt__"][0].value
                run.status = "AWAITING_APPROVAL"
                run.base_commit = str(pkg.get("base", ""))
                run.package_json = json.dumps(pkg)
                session.add(
                    AuditEventRecord(
                        run_id=run_id,
                        event_type="PACKAGE_CREATED",
                        tree_hash=str(pkg.get("tree", "")),
                    )
                )
            else:
                run.status = str(out.get("status", "COMPLETED"))
                if out.get("base"):
                    run.base_commit = str(out["base"])
                session.add(
                    AuditEventRecord(run_id=run_id, event_type=f"RUN_{run.status}")
                )

            for f in out.get("findings", []):
                session.add(
                    FindingRecord(
                        run_id=run_id,
                        finding_key=str(f.get("id", "")),
                        kind=str(f.get("kind", "bug")),
                        path=str(f.get("path", "")),
                        evidence=str(f.get("evidence", "")),
                        confirmed=bool(f.get("confirmed", True)),
                    )
                )
            session.commit()

    def recover_stuck_runs(
        self,
        *,
        stale_after_seconds: float = 300.0,
        now: datetime | None = None,
    ) -> list[str]:
        """Mark stale RUNNING jobs as FAILED so repositories do not stay locked."""
        current = now or datetime.now(UTC)
        cutoff = current - timedelta(seconds=stale_after_seconds)
        recovered: list[str] = []

        with self._session_factory() as session:
            running = session.scalars(
                select(ExecutionRun).where(ExecutionRun.status == "RUNNING")
            ).all()
            for run in running:
                updated = run.updated_at
                if updated.tzinfo is None:
                    updated = updated.replace(tzinfo=UTC)
                if updated <= cutoff:
                    run.status = "FAILED"
                    run.error_message = "Recovered stuck background job after timeout"
                    session.add(
                        AuditEventRecord(
                            run_id=run.id,
                            event_type="RUN_RECOVERED",
                            detail="Marked stale RUNNING job as FAILED",
                        )
                    )
                    recovered.append(run.id)
            if recovered:
                session.commit()

        return recovered

    def start(self) -> None:
        """Recover stuck jobs and start the background worker thread."""
        self.recover_stuck_runs()
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="repopilot-worker", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        """Signal the background worker thread to stop and wait for exit."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            self.process_one(timeout=0.05)
