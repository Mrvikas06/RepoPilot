"""Approval decision validation, expiry checks, and audit event recording."""

import time
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel

from repopilot.approval.package import ReviewPackage
from repopilot.errors import ApprovalError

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
