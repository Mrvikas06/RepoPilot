"""Deterministic Git branch creation, grouped commits, and tree verification."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from repopilot.approval.hashing import hash_git_tree
from repopilot.approval.package import ReviewPackage
from repopilot.errors import ApprovalError
from repopilot.repo.git_ops import get_base_commit, run_git


def _as_package(package: ReviewPackage | Mapping[str, Any]) -> ReviewPackage:
    return package if isinstance(package, ReviewPackage) else ReviewPackage.model_validate(package)


def recheck_workspace_before_commit(
    ws: str | Path,
    package: ReviewPackage | Mapping[str, Any],
) -> None:
    """Verify neither the base commit nor the working tree changed since review."""
    pkg = _as_package(package)
    if get_base_commit(ws) != pkg.base:
        raise ApprovalError("Base commit changed after review")
    if hash_git_tree(ws) != pkg.tree:
        raise ApprovalError("Workspace tree changed after review")


def create_feature_branch(ws: str | Path, run_id: str) -> str:
    """Create and switch to an isolated `repopilot/<run_id>` feature branch."""
    clean_id = run_id.strip()
    if not clean_id or any(ch.isspace() for ch in clean_id) or ".." in clean_id:
        raise ApprovalError(f"Invalid run_id for feature branch: {run_id!r}")
    branch = f"repopilot/{clean_id}"
    run_git(ws, "switch", "-c", branch)
    run_git(ws, "reset", "-q")
    return branch


def commit_approved_groups(
    ws: str | Path,
    package: ReviewPackage | Mapping[str, Any],
) -> list[str]:
    """Commit each approved file group sequentially and return `<sha> <subject>` lines."""
    pkg = _as_package(package)
    for group in pkg.commits:
        if not group.files:
            continue
        run_git(ws, "add", "-A", "--", *group.files)
        run_git(ws, "commit", "-qm", group.message)
    raw = run_git(ws, "log", "--format=%H %s", f"{pkg.base}..HEAD")
    return [line for line in raw.splitlines() if line.strip()]


def verify_final_tree_hash(ws: str | Path, expected_tree: str) -> None:
    """Verify `HEAD^{tree}` matches the exact approved tree hash before any push."""
    actual = run_git(ws, "rev-parse", "HEAD^{tree}")
    if actual != expected_tree:
        raise ApprovalError(
            f"Committed tree {actual} differs from approved tree {expected_tree}; refusing push"
        )


def deliver_approved_package(
    ws: str | Path,
    package: ReviewPackage | Mapping[str, Any],
    *,
    push: bool = False,
) -> list[str]:
    """Recheck workspace, branch, commit approved groups, verify tree, and optionally push."""
    pkg = _as_package(package)
    recheck_workspace_before_commit(ws, pkg)
    branch = create_feature_branch(ws, pkg.run_id)
    commits = commit_approved_groups(ws, pkg)
    verify_final_tree_hash(ws, pkg.tree)
    if push:
        run_git(ws, "push", "origin", branch)
    return commits
