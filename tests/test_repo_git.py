"""Tests for safe Git command execution."""

import subprocess
from pathlib import Path

import pytest

from repopilot.errors import RepositoryAccessError
from repopilot.repo.git_ops import run_git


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
