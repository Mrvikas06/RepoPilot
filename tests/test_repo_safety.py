"""Tests for repository path safety rules."""

from pathlib import Path

import pytest

from repopilot.errors import RepositoryAccessError
from repopilot.repo.safety import ensure_writable_path, resolve_safe_path


def test_resolve_safe_path_allows_nested_file(tmp_path: Path) -> None:
    target = resolve_safe_path(tmp_path, "src/app.py")
    assert target == tmp_path.resolve() / "src" / "app.py"


@pytest.mark.parametrize(
    "bad",
    ["", "../secret.txt", "a/../../outside.txt", "/etc/passwd", "a\x00b"],
)
def test_resolve_safe_path_blocks_traversal(tmp_path: Path, bad: str) -> None:
    with pytest.raises(RepositoryAccessError):
        resolve_safe_path(tmp_path, bad)


@pytest.mark.parametrize(
    "git_path",
    [".git", ".git/config", ".git/hooks/pre-commit", "sub/.git/HEAD"],
)
def test_ensure_writable_path_blocks_git_folder(tmp_path: Path, git_path: str) -> None:
    with pytest.raises(RepositoryAccessError):
        ensure_writable_path(tmp_path, git_path)
