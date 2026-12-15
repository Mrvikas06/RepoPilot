"""Safe Git command execution and repository state inspection."""

import os
import subprocess
from pathlib import Path

from repopilot.errors import RepositoryAccessError


def run_git(ws: str | Path, *args: str, timeout: int = 30) -> str:
    """Run a Git command in `ws` with repository hooks disabled."""
    cmd = ["git", "-c", "core.hooksPath=/dev/null", "-C", str(ws), *args]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        completed = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise RepositoryAccessError(f"Git command failed ({' '.join(args)}): {detail}") from exc
    return completed.stdout.strip()


def is_clean_tree(ws: str | Path) -> bool:
    """Return True when the repository has no uncommitted or untracked changes."""
    return run_git(ws, "status", "--porcelain") == ""


def ensure_clean_tree(ws: str | Path) -> None:
    """Raise RepositoryAccessError if the working tree has uncommitted changes."""
    status = run_git(ws, "status", "--porcelain")
    if status:
        raise RepositoryAccessError("Workspace must be a clean, disposable clone")


def get_base_commit(ws: str | Path) -> str:
    """Return the full 40-character commit SHA of HEAD."""
    sha = run_git(ws, "rev-parse", "--verify", "HEAD")
    if len(sha) != 40:
        raise RepositoryAccessError(f"Unexpected HEAD commit hash: {sha!r}")
    return sha


def list_tracked_files(ws: str | Path) -> list[str]:
    """Return sorted tracked repository file paths relative to `ws`."""
    raw = run_git(ws, "ls-files", "-z")
    if not raw:
        return []
    return sorted(path for path in raw.split("\x00") if path)
