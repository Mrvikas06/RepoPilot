"""Tests for review package construction and commit grouping."""

import subprocess
from pathlib import Path

from repopilot.agents.schemas import Task
from repopilot.approval.package import CommitGroup, build_review_package, group_files_into_commits
from repopilot.repo.git_ops import get_base_commit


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


def test_build_review_package_hashes_tree_plan_and_report(tmp_path: Path) -> None:
    base = _init_repo(tmp_path)
    (tmp_path / "m.py").write_text("def add(a, b): return a + b\n", encoding="utf-8")

    pkg = build_review_package(
        tmp_path,
        run_id="run-1",
        repo="demo",
        base=base,
        commits=[CommitGroup(message="Fix addition bug", files=["m.py"])],
        report={"results": {"tests": {"status": "passed"}}},
        now=1_000.0,
        ttl_seconds=600.0,
    )
    assert pkg.run_id == "run-1"
    assert len(pkg.tree) == 40
    assert len(pkg.plan_hash) == 64
    assert len(pkg.report_hash) == 64
    assert pkg.expires == 1_600.0
    assert "+def add(a, b): return a + b" in pkg.diff


def test_group_files_into_commits_assigns_tasks_and_leftover_tests() -> None:
    tasks = [
        Task(
            id="T1",
            instruction="Fix add",
            files=["m.py"],
            acceptance="ok",
            commit_message="Fix addition bug",
        ),
        Task(
            id="T2",
            instruction="Unused",
            files=["other.py"],
            acceptance="ok",
            commit_message="Update other",
        ),
    ]
    groups = group_files_into_commits(tasks, ["m.py", "tests/test_m.py"])
    assert [g.model_dump() for g in groups] == [
        {"message": "Fix addition bug", "files": ["m.py"]},
        {"message": "Add regression tests", "files": ["tests/test_m.py"]},
    ]
