"""Tests for repository path safety rules."""

from pathlib import Path

import pytest

from repopilot.errors import RepositoryAccessError
from repopilot.repo.safety import ensure_writable_path, is_secret_path, resolve_safe_path


def test_resolve_safe_path_allows_nested_file(tmp_path: Path) -> None:
    target = resolve_safe_path(tmp_path, "src/app.py")
    assert target == tmp_path.resolve() / "src" / "app.py"


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "../secret.txt",
        r"..\secret.txt",
        "a/../../outside.txt",
        "/etc/passwd",
        "C:/Windows/System32/cmd.exe",
        "a\x00b",
    ],
)
def test_resolve_safe_path_blocks_traversal(tmp_path: Path, bad: str) -> None:
    with pytest.raises(RepositoryAccessError):
        resolve_safe_path(tmp_path, bad)


def test_resolve_safe_path_blocks_symlink_escape(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside_target.txt"
    outside.write_text("secret", encoding="utf-8")
    link = tmp_path / "escape.txt"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("Symlink creation requires elevated privileges on this host")
    with pytest.raises(RepositoryAccessError):
        resolve_safe_path(tmp_path, "escape.txt")


@pytest.mark.parametrize(
    "git_path",
    [".git", ".git/config", ".git/hooks/pre-commit", "sub/.git/HEAD"],
)
def test_ensure_writable_path_blocks_git_folder(tmp_path: Path, git_path: str) -> None:
    with pytest.raises(RepositoryAccessError):
        ensure_writable_path(tmp_path, git_path)


@pytest.mark.parametrize(
    "secret_path",
    [
        ".env",
        "config/.env.production",
        "keys/server.pem",
        "id_rsa",
        "id_ed25519",
        "credentials.json",
    ],
)
def test_is_secret_path_detects_sensitive_files(secret_path: str) -> None:
    assert is_secret_path(secret_path) is True
    assert is_secret_path("src/app.py") is False
