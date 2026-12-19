"""Review package construction and commit-plan grouping."""

import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from repopilot.agents.schemas import Task
from repopilot.approval.hashing import (
    hash_commit_plan,
    hash_git_tree,
    hash_verification_report,
)
from repopilot.repo.editor import generate_unified_diff, is_test_file_path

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


def group_files_into_commits(
    tasks: Sequence[Task],
    changed_files: Sequence[str],
) -> list[CommitGroup]:
    """Group changed files by planned task, placing extra test files in a test commit."""
    remaining = {path.replace("\\", "/").strip() for path in changed_files if path.strip()}
    groups: list[CommitGroup] = []

    for task in tasks:
        task_paths = {path.replace("\\", "/").strip() for path in task.files}
        matched = sorted(remaining & task_paths)
        remaining -= set(matched)
        if matched:
            words = task.commit_message.strip().split()[:4]
            groups.append(CommitGroup(message=" ".join(words) or "Apply fix", files=matched))

    if remaining:
        sorted_left = sorted(remaining)
        msg = (
            "Add regression tests"
            if all(is_test_file_path(path) for path in sorted_left)
            else "Update files"
        )
        groups.append(CommitGroup(message=msg, files=sorted_left))

    return groups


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
