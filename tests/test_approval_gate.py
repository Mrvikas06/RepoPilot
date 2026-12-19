"""Tests for approval hash verification, expiry, and duplicate guards."""

import pytest

from repopilot.approval.gate import (
    ApprovalAuditLog,
    ApprovalDecision,
    validate_approval_decision,
    verify_approval_hashes,
)
from repopilot.approval.package import CommitGroup, ReviewPackage
from repopilot.errors import ApprovalError


def _sample_package(expires: float = 2_000.0) -> ReviewPackage:
    return ReviewPackage(
        run_id="r1",
        repo="demo",
        base="a" * 40,
        tree="b" * 40,
        commits=[CommitGroup(message="Fix bug", files=["m.py"])],
        plan_hash="p" * 64,
        report={"results": {}},
        report_hash="r" * 64,
        expires=expires,
        diff="--- a/m.py\n+++ b/m.py\n",
    )


def test_verify_approval_hashes_accepts_matching_decision() -> None:
    pkg = _sample_package()
    decision = ApprovalDecision(
        action="approve",
        user="vikas",
        run_id=pkg.run_id,
        repo=pkg.repo,
        base=pkg.base,
        tree=pkg.tree,
        plan_hash=pkg.plan_hash,
        report_hash=pkg.report_hash,
    )
    verify_approval_hashes(decision, pkg)


def test_verify_approval_hashes_rejects_mismatch_or_missing_user() -> None:
    pkg = _sample_package()
    base_decision = ApprovalDecision(
        action="approve",
        user="vikas",
        run_id=pkg.run_id,
        repo=pkg.repo,
        base=pkg.base,
        tree=pkg.tree,
        plan_hash=pkg.plan_hash,
        report_hash=pkg.report_hash,
    )

    with pytest.raises(ApprovalError):
        verify_approval_hashes(base_decision.model_copy(update={"tree": "c" * 40}), pkg)

    with pytest.raises(ApprovalError):
        verify_approval_hashes(base_decision.model_copy(update={"user": ""}), pkg)


def test_validate_approval_decision_expires_old_requests() -> None:
    pkg = _sample_package(expires=1_000.0)
    decision = ApprovalDecision(
        action="approve",
        user="vikas",
        run_id=pkg.run_id,
        repo=pkg.repo,
        base=pkg.base,
        tree=pkg.tree,
        plan_hash=pkg.plan_hash,
        report_hash=pkg.report_hash,
    )
    validate_approval_decision(decision, pkg, now=999.0)
    with pytest.raises(ApprovalError, match="expired"):
        validate_approval_decision(decision, pkg, now=1_001.0)


def test_approval_audit_log_records_events_and_blocks_duplicate_requests() -> None:
    log = ApprovalAuditLog()
    ev = log.record("PACKAGE_CREATED", run_id="r1", tree_hash="b" * 40, detail="1 commit(s)")
    assert ev.event_type == "PACKAGE_CREATED"
    assert len(log.events) == 1

    log.claim_request("r1", "req-123")
    with pytest.raises(ApprovalError, match="Duplicate"):
        log.claim_request("r1", "req-123")
