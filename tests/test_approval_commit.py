"""Tests for pre-commit rechecks, branching, grouped commits, and tree verification."""

import subprocess
from pathlib import Path

import pytest

from repopilot.approval.commit import (
    commit_approved_groups,
    create_feature_branch,
    deliver_approved_package,
    recheck_workspace_before_commit,
    verify_final_tree_hash,
)
from repopilot.approval.package import CommitGroup, build_review_package
from repopilot.errors import ApprovalError
from repopilot.repo.git_ops import get_base_commit, run_git


def _init_repo(root: Path) -> str:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    (root / "m.py").write_text("def add(a, b): return a - b\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)
    return get_base_commit(root)


def test_recheck_workspace_before_commit_blocks_moved_base_or_modified_tree(
    tmp_path: Path,
) -> None:
    base = _init_repo(tmp_path)
    (tmp_path / "m.py").write_text("def add(a, b): return a + b\n", encoding="utf-8")
    pkg = build_review_package(
        tmp_path,
        run_id="c1",
        repo="demo",
        base=base,
        commits=[CommitGroup(message="Fix addition bug", files=["m.py"])],
        report={},
    )
    recheck_workspace_before_commit(tmp_path, pkg)

    (tmp_path / "extra.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(ApprovalError, match="Workspace tree"):
        recheck_workspace_before_commit(tmp_path, pkg)

    (tmp_path / "extra.py").unlink()
    bad_base_pkg = pkg.model_copy(update={"base": "0" * 40})
    with pytest.raises(ApprovalError, match="Base commit"):
        recheck_workspace_before_commit(tmp_path, bad_base_pkg)


def test_create_feature_branch_switches_to_isolated_branch(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    branch = create_feature_branch(tmp_path, "run-42")
    assert branch == "repopilot/run-42"
    assert run_git(tmp_path, "rev-parse", "--abbrev-ref", "HEAD") == "repopilot/run-42"


def test_commit_approved_groups_creates_one_commit_per_group(tmp_path: Path) -> None:
    base = _init_repo(tmp_path)
    (tmp_path / "m.py").write_text("def add(a, b): return a + b\n", encoding="utf-8")
    (tmp_path / "test_m.py").write_text("def test_add(): pass\n", encoding="utf-8")
    pkg = build_review_package(
        tmp_path,
        run_id="grp-1",
        repo="demo",
        base=base,
        commits=[
            CommitGroup(message="Fix addition bug", files=["m.py"]),
            CommitGroup(message="Add regression tests", files=["test_m.py"]),
        ],
        report={},
    )
    create_feature_branch(tmp_path, pkg.run_id)
    commits = commit_approved_groups(tmp_path, pkg)
    assert len(commits) == 2
    assert commits[0].endswith("Add regression tests")
    assert commits[1].endswith("Fix addition bug")


def test_deliver_approved_package_verifies_final_tree_hash(tmp_path: Path) -> None:
    base = _init_repo(tmp_path)
    (tmp_path / "m.py").write_text("def add(a, b): return a + b\n", encoding="utf-8")
    pkg = build_review_package(
        tmp_path,
        run_id="tree-1",
        repo="demo",
        base=base,
        commits=[CommitGroup(message="Fix addition bug", files=["m.py"])],
        report={},
    )
    commits = deliver_approved_package(tmp_path, pkg, push=False)
    assert len(commits) == 1
    verify_final_tree_hash(tmp_path, pkg.tree)

    with pytest.raises(ApprovalError, match="differs from approved tree"):
        verify_final_tree_hash(tmp_path, "0" * 40)
