"""Execution run management, review, and approval HTTP routes."""

import json
import uuid
from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from repopilot.approval.gate import validate_approval_decision
from repopilot.auth import get_current_user, get_owned_repository, get_owned_run
from repopilot.db import get_db_session
from repopilot.errors import ApprovalError, ConflictError, ValidationError
from repopilot.models.entities import (
    ApprovalRecord,
    AuditEventRecord,
    ExecutionRun,
    FindingRecord,
    User,
)

router = APIRouter(prefix="/runs", tags=["runs"])


class CreateRunRequest(BaseModel):
    """Payload to start a new RepoPilot execution run."""

    repository_id: int
    checks: dict[str, str] = Field(default_factory=dict)
    workspace: str = ""
    image: str = ""


class ApproveRunRequest(BaseModel):
    """Payload to approve an exact reviewed diff, plan, and report."""

    base: str
    tree: str
    plan_hash: str
    report_hash: str
    request_id: str = ""


class RequestChangesBody(BaseModel):
    """Payload to request changes and re-enter repair."""

    feedback: str
    request_id: str = ""


class RejectRunBody(BaseModel):
    """Optional payload when rejecting a proposed change set."""

    reason: str = ""
    request_id: str = ""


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


def _resolve_request_id(request: Request, explicit: str) -> str:
    return explicit.strip() or request.headers.get("Idempotency-Key", "").strip()


def _find_existing_approval(
    session: Session,
    run_id: str,
    request_id: str,
) -> ApprovalRecord | None:
    if not request_id:
        return None
    return session.scalars(
        select(ApprovalRecord).where(
            ApprovalRecord.run_id == run_id,
            ApprovalRecord.request_id == request_id,
        )
    ).first()


ACTIVE_RUN_STATUSES = ("QUEUED", "RUNNING", "AWAITING_APPROVAL")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_run(
    body: CreateRunRequest,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Create a new queued execution run for an owned repository."""
    repo = get_owned_repository(session, body.repository_id, user)
    existing = session.scalars(
        select(ExecutionRun).where(
            ExecutionRun.repository_id == repo.id,
            ExecutionRun.status.in_(ACTIVE_RUN_STATUSES),
        )
    ).first()
    if existing is not None:
        raise ConflictError(
            f"Repository {repo.full_name} already has an active run ({existing.id})"
        )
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


@router.post("/{run_id}/approve")
def approve_run(
    run_id: str,
    body: ApproveRunRequest,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Approve an awaiting run if all reviewed hashes and expiry match."""
    run = get_owned_run(session, run_id, user)
    client_req_id = _resolve_request_id(request, body.request_id)
    if _find_existing_approval(session, run.id, client_req_id) is not None:
        return {**_serialize_run(run), "idempotent_replay": True}

    if not run.package_json:
        raise ApprovalError("Review package is not ready for approval")
    package = dict(json.loads(run.package_json))
    decision: dict[str, Any] = {
        "action": "approve",
        "user": user.username,
        "run_id": run.id,
        "repo": package.get("repo", ""),
        "base": body.base,
        "tree": body.tree,
        "plan_hash": body.plan_hash,
        "report_hash": body.report_hash,
        "request_id": client_req_id,
    }
    validate_approval_decision(decision, package)

    req_id = client_req_id or uuid.uuid4().hex
    session.add(
        ApprovalRecord(
            run_id=run.id,
            user_id=user.id,
            action="approve",
            request_id=req_id,
            tree_hash=body.tree,
            plan_hash=body.plan_hash,
            report_hash=body.report_hash,
        )
    )
    session.add(
        AuditEventRecord(
            run_id=run.id,
            user_id=user.id,
            event_type="APPROVED",
            tree_hash=body.tree,
            detail=f"Approved by {user.username}",
        )
    )
    run.status = "APPROVED"
    session.commit()

    resume_handler = getattr(request.app.state, "resume_handler", None)
    if resume_handler is not None:
        result = resume_handler(run.id, decision)
        if isinstance(result, dict) and result.get("status"):
            run.status = str(result["status"])
            session.commit()

    session.refresh(run)
    return _serialize_run(run)


@router.post("/{run_id}/request-changes")
def request_changes(
    run_id: str,
    body: RequestChangesBody,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Request changes on an awaiting run with human feedback."""
    run = get_owned_run(session, run_id, user)
    client_req_id = _resolve_request_id(request, body.request_id)
    if _find_existing_approval(session, run.id, client_req_id) is not None:
        return {**_serialize_run(run), "idempotent_replay": True}

    feedback = body.feedback.strip()
    if not feedback:
        raise ValidationError("Feedback is required when requesting changes")

    req_id = client_req_id or uuid.uuid4().hex
    session.add(
        ApprovalRecord(
            run_id=run.id,
            user_id=user.id,
            action="request_changes",
            request_id=req_id,
            feedback=feedback,
        )
    )
    session.add(
        AuditEventRecord(
            run_id=run.id,
            user_id=user.id,
            event_type="CHANGES_REQUESTED",
            detail=feedback,
        )
    )
    run.status = "REPAIR"
    session.commit()

    resume_handler = getattr(request.app.state, "resume_handler", None)
    if resume_handler is not None:
        resume_handler(run.id, {"action": "request_changes", "feedback": feedback})

    session.refresh(run)
    return _serialize_run(run)


@router.post("/{run_id}/reject")
def reject_run(
    run_id: str,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
    body: RejectRunBody | None = None,
) -> dict[str, Any]:
    """Reject a proposed change set without committing or pushing."""
    run = get_owned_run(session, run_id, user)
    payload = body or RejectRunBody()
    client_req_id = _resolve_request_id(request, payload.request_id)
    if _find_existing_approval(session, run.id, client_req_id) is not None:
        return {**_serialize_run(run), "idempotent_replay": True}

    req_id = client_req_id or uuid.uuid4().hex
    session.add(
        ApprovalRecord(
            run_id=run.id,
            user_id=user.id,
            action="reject",
            request_id=req_id,
            feedback=payload.reason.strip(),
        )
    )
    session.add(
        AuditEventRecord(
            run_id=run.id,
            user_id=user.id,
            event_type="REJECTED",
            detail=payload.reason.strip() or f"Rejected by {user.username}",
        )
    )
    run.status = "REJECTED"
    session.commit()

    resume_handler = getattr(request.app.state, "resume_handler", None)
    if resume_handler is not None:
        resume_handler(run.id, {"action": "reject", "user": user.username})

    session.refresh(run)
    return _serialize_run(run)


TERMINAL_RUN_STATUSES = ("COMPLETED", "FAILED", "REJECTED")


@router.post("/{run_id}/cancel")
def cancel_run(
    run_id: str,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Safely cancel a queued, running, or awaiting-approval execution run."""
    run = get_owned_run(session, run_id, user)
    if run.status == "CANCELLED":
        return _serialize_run(run)
    if run.status in TERMINAL_RUN_STATUSES:
        raise ConflictError(f"Cannot cancel run in terminal status {run.status}")

    run.status = "CANCELLED"
    session.add(
        AuditEventRecord(
            run_id=run.id,
            user_id=user.id,
            event_type="RUN_CANCELLED",
            detail=f"Cancelled by {user.username}",
        )
    )
    session.commit()

    worker = getattr(request.app.state, "worker", None)
    if worker is not None:
        worker.cancel(run.id)

    session.refresh(run)
    return _serialize_run(run)
