"""Tests for safe Git command execution."""

import subprocess
from pathlib import Path

import pytest

from repopilot.errors import RepositoryAccessError
from repopilot.repo.git_ops import (
    ensure_clean_tree,
    get_base_commit,
    is_clean_tree,
    list_tracked_files,
    run_git,
)


def _init_repo(path: Path) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(path), *args], check=True)
    (path / "README.md").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(path), "commit", "-qm", "init"], check=True)


def test_run_git_returns_stdout(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    branch = run_git(tmp_path, "rev-parse", "--abbrev-ref", "HEAD")
    assert branch in ("main", "master")


def test_run_git_raises_repository_access_error_on_failure(tmp_path: Path) -> None:
    with pytest.raises(RepositoryAccessError):
        run_git(tmp_path, "rev-parse", "HEAD")


def test_run_git_disables_repository_hooks(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    hook = tmp_path / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho PWNED > hook_ran.txt\nexit 1\n", encoding="utf-8")
    assert run_git(tmp_path, "config", "--get", "core.hooksPath") == "/dev/null"
    assert not (tmp_path / "hook_ran.txt").exists()


def test_clean_tree_check_passes_and_rejects_dirty(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    assert is_clean_tree(tmp_path) is True
    ensure_clean_tree(tmp_path)

    (tmp_path / "dirty.txt").write_text("x", encoding="utf-8")
    assert is_clean_tree(tmp_path) is False
    with pytest.raises(RepositoryAccessError):
        ensure_clean_tree(tmp_path)


def test_get_base_commit_returns_sha(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    sha = get_base_commit(tmp_path)
    assert len(sha) == 40
    assert all(c in "0123456789abcdef" for c in sha)


def test_list_tracked_files_excludes_untracked(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    (tmp_path / "untracked.py").write_text("x = 1\n", encoding="utf-8")
    assert list_tracked_files(tmp_path) == ["README.md"]


def test_dirty_tree_rejection_for_modified_and_staged_files(tmp_path: Path) -> None:
    _init_repo(tmp_path)

    # Unstaged modification
    (tmp_path / "README.md").write_text("modified\n", encoding="utf-8")
    with pytest.raises(RepositoryAccessError):
        ensure_clean_tree(tmp_path)

    # Staged modification
    subprocess.run(["git", "-C", str(tmp_path), "add", "README.md"], check=True)
    with pytest.raises(RepositoryAccessError):
        ensure_clean_tree(tmp_path)
