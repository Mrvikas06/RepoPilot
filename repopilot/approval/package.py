"""Review package construction and commit-plan grouping."""

import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from repopilot.approval.hashing import (
    hash_commit_plan,
    hash_git_tree,
    hash_verification_report,
)
from repopilot.repo.editor import generate_unified_diff

DEFAULT_APPROVAL_TTL_SECONDS = 86_400


class CommitGroup(BaseModel):
    """Single planned commit message and its scoped file paths."""

    message: str
    files: list[str] = Field(default_factory=list)


class ReviewPackage(BaseModel):
    """Immutable snapshot presented to a human reviewer for approval."""

    run_id: str
    repo: str
    base: str
    tree: str
    commits: list[CommitGroup]
    plan_hash: str
    report: dict[str, Any]
    report_hash: str
    expires: float
    diff: str


def build_review_package(
    ws: str | Path,
    *,
    run_id: str,
    repo: str,
    base: str,
    commits: Sequence[CommitGroup],
    report: Mapping[str, Any],
    ttl_seconds: float = DEFAULT_APPROVAL_TTL_SECONDS,
    now: float | None = None,
) -> ReviewPackage:
    """Build a ReviewPackage with cryptographic hashes of the tree, plan, and report."""
    tree_hash = hash_git_tree(ws)
    diff = generate_unified_diff(ws, base)
    commit_dicts = [c.model_dump() for c in commits]
    report_dict = dict(report)
    issued_at = time.time() if now is None else now
    return ReviewPackage(
        run_id=run_id,
        repo=repo,
        base=base,
        tree=tree_hash,
        commits=list(commits),
        plan_hash=hash_commit_plan(commit_dicts),
        report=report_dict,
        report_hash=hash_verification_report(report_dict),
        expires=issued_at + ttl_seconds,
        diff=diff,
    )
