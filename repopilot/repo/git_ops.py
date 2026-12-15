"""Safe Git command execution and repository state inspection."""

import subprocess
from pathlib import Path

from repopilot.errors import RepositoryAccessError


def run_git(ws: str | Path, *args: str, timeout: int = 30) -> str:
    """Run a Git command in `ws` and return stripped stdout."""
    cmd = ["git", "-C", str(ws), *args]
    try:
        completed = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise RepositoryAccessError(f"Git command failed ({' '.join(args)}): {detail}") from exc
    return completed.stdout.strip()
