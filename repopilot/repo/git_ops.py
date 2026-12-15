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
