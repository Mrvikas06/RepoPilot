"""Tests for deterministic approval hashing."""

import subprocess
from pathlib import Path

from repopilot.approval.hashing import hash_git_tree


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
