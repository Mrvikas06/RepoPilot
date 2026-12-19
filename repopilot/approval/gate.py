"""Approval decision validation, expiry checks, and audit event recording."""

import time
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from repopilot.approval.package import ReviewPackage
from repopilot.errors import ApprovalError

AuditEventType = Literal[
    "PACKAGE_CREATED",
    "APPROVED",
    "CHANGES_REQUESTED",
    "REJECTED",
    "COMMITTED",
    "APPROVAL_BLOCKED",
]

REQUIRED_APPROVAL_FIELDS: tuple[str, ...] = (
    "run_id",
    "repo",
    "base",
    "tree",
    "plan_hash",
    "report_hash",
)


class ApprovalDecision(BaseModel):
    """Human decision payload submitted to resume an interrupted run."""

    action: Literal["approve", "request_changes", "reject"]
    user: str = ""
    run_id: str = ""
    repo: str = ""
    base: str = ""
    tree: str = ""
    plan_hash: str = ""
    report_hash: str = ""
    feedback: str = ""
    request_id: str = ""


def verify_approval_hashes(
    decision: ApprovalDecision | Mapping[str, Any],
    package: ReviewPackage | Mapping[str, Any],
) -> None:
    """Ensure every cryptographic hash and identifier in `decision` matches `package`."""
    dec_dict = decision.model_dump() if isinstance(decision, ApprovalDecision) else dict(decision)
    pkg_dict = package.model_dump() if isinstance(package, ReviewPackage) else dict(package)

    if not str(dec_dict.get("user", "")).strip():
        raise ApprovalError("Approval must include an authenticated user")

    for field_name in REQUIRED_APPROVAL_FIELDS:
        if dec_dict.get(field_name) != pkg_dict.get(field_name):
            raise ApprovalError(f"Stale or mismatched approval field: {field_name}")


def verify_approval_not_expired(
    package: ReviewPackage | Mapping[str, Any],
    *,
    now: float | None = None,
) -> None:
    """Raise ApprovalError if the review package approval window has expired."""
    pkg_dict = package.model_dump() if isinstance(package, ReviewPackage) else dict(package)
    current_time = time.time() if now is None else now
    expires = float(pkg_dict.get("expires", 0.0))
    if current_time > expires:
        raise ApprovalError("Approval request expired")


def validate_approval_decision(
    decision: ApprovalDecision | Mapping[str, Any],
    package: ReviewPackage | Mapping[str, Any],
    *,
    now: float | None = None,
) -> None:
    """Verify approval hashes, authenticated user, and expiration window."""
    verify_approval_hashes(decision, package)
    verify_approval_not_expired(package, now=now)


class ApprovalAuditEvent(BaseModel):
    """Immutable audit record for an approval lifecycle event."""

    event_type: AuditEventType
    run_id: str
    user: str = ""
    tree_hash: str = ""
    detail: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ApprovalAuditLog:
    """In-memory append-only audit log and duplicate-request guard."""

    def __init__(self) -> None:
        self.events: list[ApprovalAuditEvent] = []
        self._processed_requests: set[tuple[str, str]] = set()

    def record(
        self,
        event_type: AuditEventType,
        *,
        run_id: str,
        user: str = "",
        tree_hash: str = "",
        detail: str = "",
    ) -> ApprovalAuditEvent:
        event = ApprovalAuditEvent(
            event_type=event_type,
            run_id=run_id,
            user=user,
            tree_hash=tree_hash,
            detail=detail,
        )
        self.events.append(event)
        return event

    def claim_request(self, run_id: str, request_id: str) -> None:
        """Reject duplicate approval submissions carrying the same `request_id`."""
        clean_req = request_id.strip()
        if not clean_req:
            return
        key = (run_id, clean_req)
        if key in self._processed_requests:
            raise ApprovalError(f"Duplicate approval request: {clean_req}")
        self._processed_requests.add(key)
