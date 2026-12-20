"""Remote Git operations without persisting credentials on disk."""

import base64
import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlparse

from repopilot.errors import ApprovalError, RepositoryAccessError


class GitHubPushRejectedError(RepositoryAccessError):
    """Raised when a remote Git push is rejected by branch protection or history rules."""

    code = "git_push_rejected"
    status_code = 409

    def __init__(self, message: str, *, reason: str = "rejected") -> None:
        super().__init__(message, status_code=409)
        self.reason = reason


def _classify_push_error(stderr: str) -> str:
    lowered = stderr.lower()
    if "non-fast-forward" in lowered or "fetch first" in lowered:
        return "non_fast_forward"
    if "protected branch" in lowered:
        return "protected_branch"
    if "permission" in lowered or "403" in lowered:
        return "permission_denied"
    return "rejected"

GitRunner = Callable[
    [list[str], dict[str, str], float],
    subprocess.CompletedProcess[str],
]


def _default_git_runner(
    cmd: list[str], env: dict[str, str], timeout: float
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=timeout, env=env)


def _git_auth_header(token: str) -> str:
    encoded = base64.b64encode(f"x-access-token:{token}".encode("ascii")).decode("ascii")
    return f"AUTHORIZATION: basic {encoded}"


def clone_without_persisting_tokens(
    clone_url: str,
    dest: str | Path,
    *,
    token: str | None = None,
    timeout: int = 120,
    runner: GitRunner | None = None,
) -> Path:
    """Clone `clone_url` into `dest` without embedding credentials in `.git/config`."""
    parsed = urlparse(clone_url)
    if parsed.username or parsed.password:
        raise RepositoryAccessError("Clone URL must not contain embedded credentials")

    cmd = ["git", "-c", "core.hooksPath=/dev/null"]
    if token:
        cmd.extend(["-c", f"http.extraheader={_git_auth_header(token)}"])
    cmd.extend(["clone", "--", clone_url, str(dest)])

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    exec_fn = runner or _default_git_runner
    try:
        exec_fn(cmd, env, float(timeout))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise RepositoryAccessError(f"Git clone failed: {detail}") from exc
    return Path(dest)


def list_remote_branches(
    ws: str | Path,
    *,
    remote: str = "origin",
    token: str | None = None,
    timeout: int = 30,
    runner: GitRunner | None = None,
) -> dict[str, str]:
    """Return `{branch_name: commit_sha}` from `git ls-remote --heads`."""
    cmd = ["git", "-c", "core.hooksPath=/dev/null", "-C", str(ws)]
    if token:
        cmd.extend(["-c", f"http.extraheader={_git_auth_header(token)}"])
    cmd.extend(["ls-remote", "--heads", remote])

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    exec_fn = runner or _default_git_runner
    try:
        completed = exec_fn(cmd, env, float(timeout))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        raise RepositoryAccessError(f"Failed to list remote branches: {detail}") from exc

    branches: dict[str, str] = {}
    for line in completed.stdout.splitlines():
        if "\trefs/heads/" in line:
            sha, ref = line.split("\t", 1)
            branches[ref.removeprefix("refs/heads/")] = sha.strip()
    return branches


def detect_moved_base_branch(
    ws: str | Path,
    base_branch: str,
    expected_base_sha: str,
    *,
    remote: str = "origin",
    token: str | None = None,
    runner: GitRunner | None = None,
) -> None:
    """Raise ApprovalError if `base_branch` on `remote` moved since review."""
    branches = list_remote_branches(ws, remote=remote, token=token, runner=runner)
    remote_sha = branches.get(base_branch)
    if remote_sha is None:
        raise ApprovalError(f"Remote base branch {base_branch!r} no longer exists")
    if remote_sha != expected_base_sha:
        raise ApprovalError(
            f"Base branch {base_branch!r} moved from {expected_base_sha} to {remote_sha}"
        )


def push_approved_branch(
    ws: str | Path,
    branch: str,
    *,
    default_branch: str = "main",
    remote: str = "origin",
    token: str | None = None,
    timeout: int = 60,
    runner: GitRunner | None = None,
) -> None:
    """Push an approved `repopilot/*` feature branch to `remote`, refusing default branches."""
    clean = branch.strip()
    protected = {default_branch.strip(), "main", "master"}
    if not clean or clean in protected or not clean.startswith("repopilot/"):
        raise RepositoryAccessError(f"Refused push to protected or non-feature branch: {branch!r}")

    cmd = ["git", "-c", "core.hooksPath=/dev/null", "-C", str(ws)]
    if token:
        cmd.extend(["-c", f"http.extraheader={_git_auth_header(token)}"])
    cmd.extend(["push", remote, branch])

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    exec_fn = runner or _default_git_runner
    try:
        exec_fn(cmd, env, float(timeout))
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or str(exc)).strip()
        reason = _classify_push_error(detail)
        raise GitHubPushRejectedError(
            f"Git push rejected ({reason}): {detail}",
            reason=reason,
        ) from exc
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        raise RepositoryAccessError(f"Git push failed: {exc}") from exc
