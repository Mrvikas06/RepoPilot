"""Tests for deterministic approval hashing."""

import subprocess
from pathlib import Path

from repopilot.approval.hashing import (
    hash_commit_plan,
    hash_git_tree,
    hash_verification_report,
)


def _init_repo(root: Path) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    (root / "m.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)


def test_hash_git_tree_is_deterministic_and_changes_on_edit(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    first = hash_git_tree(tmp_path)
    assert len(first) == 40
    assert hash_git_tree(tmp_path) == first

    (tmp_path / "m.py").write_text("x = 2\n", encoding="utf-8")
    second = hash_git_tree(tmp_path)
    assert second != first


def test_hash_commit_plan_normalizes_file_order_and_detects_changes() -> None:
    plan_a = [{"message": "Fix bug", "files": ["b.py", "a.py"]}]
    plan_b = [{"message": "Fix bug", "files": ["a.py", "b.py"]}]
    plan_c = [{"message": "Rename commit", "files": ["a.py", "b.py"]}]

    digest_a = hash_commit_plan(plan_a)
    assert len(digest_a) == 64
    assert digest_a == hash_commit_plan(plan_b)
    assert digest_a != hash_commit_plan(plan_c)


def test_hash_verification_report_is_key_order_independent() -> None:
    report_a = {
        "results": {"tests": {"status": "passed"}},
        "baseline": {},
        "review": {"verdict": "APPROVED"},
    }
    report_b = {
        "review": {"verdict": "APPROVED"},
        "baseline": {},
        "results": {"tests": {"status": "passed"}},
    }
    report_c = {
        "review": {"verdict": "REJECTED"},
        "baseline": {},
        "results": {"tests": {"status": "passed"}},
    }

    assert hash_verification_report(report_a) == hash_verification_report(report_b)
    assert hash_verification_report(report_a) != hash_verification_report(report_c)
