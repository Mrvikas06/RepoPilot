"""Execution run management, review, and approval HTTP routes."""

import json
from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from repopilot.auth import get_current_user, get_owned_repository, get_owned_run
from repopilot.db import get_db_session
from repopilot.errors import ApprovalError
from repopilot.models.entities import AuditEventRecord, ExecutionRun, FindingRecord, User

router = APIRouter(prefix="/runs", tags=["runs"])


class CreateRunRequest(BaseModel):
    """Payload to start a new RepoPilot execution run."""

    repository_id: int
    checks: dict[str, str] = Field(default_factory=dict)
    workspace: str = ""
    image: str = ""


def _serialize_run(run: ExecutionRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "repository_id": run.repository_id,
        "status": run.status,
        "base_commit": run.base_commit,
        "branch_name": run.branch_name,
        "pr_number": run.pr_number,
        "pr_url": run.pr_url,
        "error_message": run.error_message,
        "created_at": run.created_at.isoformat(),
        "updated_at": run.updated_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_run(
    body: CreateRunRequest,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Create a new queued execution run for an owned repository."""
    repo = get_owned_repository(session, body.repository_id, user)
    run = ExecutionRun(user_id=user.id, repository_id=repo.id, status="QUEUED")
    session.add(run)
    session.flush()
    session.add(
        AuditEventRecord(
            run_id=run.id,
            user_id=user.id,
            event_type="RUN_CREATED",
            detail=f"Queued for {repo.full_name}",
        )
    )
    session.commit()
    session.refresh(run)

    worker = getattr(request.app.state, "worker", None)
    if worker is not None:
        worker.enqueue(
            run.id,
            {
                "run_id": run.id,
                "repo": repo.full_name,
                "ws": body.workspace,
                "checks": body.checks,
                "image": body.image,
            },
        )
    return _serialize_run(run)


@router.get("")
def list_runs(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> list[dict[str, Any]]:
    """List execution runs owned by the authenticated user."""
    rows = session.scalars(
        select(ExecutionRun)
        .where(ExecutionRun.user_id == user.id)
        .order_by(ExecutionRun.created_at.desc())
    ).all()
    return [_serialize_run(r) for r in rows]


@router.get("/{run_id}")
def get_run(
    run_id: str,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Return details and findings for an owned execution run."""
    run = get_owned_run(session, run_id, user)
    findings = session.scalars(
        select(FindingRecord).where(FindingRecord.run_id == run.id)
    ).all()
    data = _serialize_run(run)
    data["findings"] = [
        {
            "id": f.finding_key,
            "kind": f.kind,
            "path": f.path,
            "evidence": f.evidence,
            "confirmed": f.confirmed,
        }
        for f in findings
    ]
    return data


@router.get("/{run_id}/events")
def stream_run_events(
    run_id: str,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> StreamingResponse:
    """Stream Server-Sent Events (SSE) for an owned execution run."""
    run = get_owned_run(session, run_id, user)
    events = session.scalars(
        select(AuditEventRecord)
        .where(AuditEventRecord.run_id == run.id)
        .order_by(AuditEventRecord.id.asc())
    ).all()

    def event_stream() -> Iterator[str]:
        for ev in events:
            payload = {
                "id": ev.id,
                "event_type": ev.event_type,
                "tree_hash": ev.tree_hash,
                "detail": ev.detail,
                "created_at": ev.created_at.isoformat(),
            }
            yield f"event: {ev.event_type}\ndata: {json.dumps(payload)}\n\n"
        status_payload = {"run_id": run.id, "status": run.status}
        yield f"event: STATUS\ndata: {json.dumps(status_payload)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/{run_id}/review")
def get_run_review(
    run_id: str,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Return the reviewable diff, commit plan, and verification report for a run."""
    run = get_owned_run(session, run_id, user)
    if not run.package_json:
        raise ApprovalError("Review package is not ready for this run")
    return dict(json.loads(run.package_json))
