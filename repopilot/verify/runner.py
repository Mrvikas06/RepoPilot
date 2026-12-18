"""Isolated verification runner executing checks on a temporary copy."""

import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from repopilot.verify.models import CheckResult, CheckStatus


@dataclass(frozen=True)
class SandboxConfig:
    """Resource and isolation settings for Docker-based verification."""

    image: str
    network_disabled: bool = True
    memory_limit: str = "1g"
    cpu_limit: str = "1"
    pids_limit: int = 256
    drop_privileges: bool = True
    user: str | None = None


def _default_container_user() -> str:
    getuid = getattr(os, "getuid", None)
    getgid = getattr(os, "getgid", None)
    if callable(getuid) and callable(getgid):
        return f"{getuid()}:{getgid()}"
    return "1000:1000"


def build_docker_command(
    copy_dir: Path,
    command: str,
    config: SandboxConfig,
) -> list[str]:
    """Build a Docker run command with network, resource, and privilege isolation."""
    cmd = ["docker", "run", "--rm"]
    if config.network_disabled:
        cmd.append("--network=none")
    cmd.extend(
        [
            f"--memory={config.memory_limit}",
            f"--cpus={config.cpu_limit}",
            f"--pids-limit={config.pids_limit}",
        ]
    )
    if config.drop_privileges:
        user_spec = config.user or _default_container_user()
        cmd.extend(
            [
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                f"--user={user_spec}",
            ]
        )
    cmd.extend(["-v", f"{copy_dir}:/w", "-w", "/w", config.image, "sh", "-c", command])
    return cmd

CommandRunner = Callable[
    [list[str], Path, float],
    subprocess.CompletedProcess[str],
]


def copy_workspace_for_checks(ws: str | Path, dest: Path) -> Path:
    """Copy `ws` into `dest`, excluding `.git` and `.env*` secret files."""
    shutil.copytree(
        ws,
        dest,
        symlinks=True,
        ignore=shutil.ignore_patterns(".git", ".env*"),
    )
    return dest


def _default_local_command(command: str) -> list[str]:
    if os.name == "nt":
        if command.startswith("python "):
            return [sys.executable, *command.split()[1:]]
        return ["cmd", "/c", command]
    return ["sh", "-c", command]


def _default_runner(
    cmd: list[str], cwd: Path, timeout_seconds: float
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
    )


def _status_from_exit_code(code: int) -> CheckStatus:
    if code == 0:
        return "passed"
    if code in (125, 126, 127):
        return "inconclusive"
    return "failed"


def run_checks_on_copy(
    ws: str | Path,
    checks: Mapping[str, str | list[str]],
    *,
    image: str = "",
    timeout_seconds: float = 600.0,
    runner: CommandRunner | None = None,
) -> dict[str, CheckResult]:
    """Execute each check command on a fresh temporary copy of `ws`."""
    exec_fn = runner or _default_runner
    results: dict[str, CheckResult] = {}

    for name, command in checks.items():
        with tempfile.TemporaryDirectory() as tmp:
            copy = copy_workspace_for_checks(ws, Path(tmp) / "w")
            if image:
                cmd_str = " ".join(command) if isinstance(command, list) else command
                cmd = build_docker_command(copy, cmd_str, SandboxConfig(image=image))
            else:
                cmd = (
                    list(command)
                    if isinstance(command, list)
                    else _default_local_command(command)
                )
            start = time.monotonic()
            try:
                completed = exec_fn(cmd, copy, timeout_seconds)
                elapsed = time.monotonic() - start
                results[name] = CheckResult(
                    name=name,
                    status=_status_from_exit_code(completed.returncode),
                    exit_code=completed.returncode,
                    stdout=completed.stdout or "",
                    stderr=completed.stderr or "",
                    duration_seconds=round(elapsed, 4),
                )
            except subprocess.TimeoutExpired:
                elapsed = time.monotonic() - start
                results[name] = CheckResult(
                    name=name,
                    status="timed_out",
                    timed_out=True,
                    stderr=f"Check '{name}' timed out after {timeout_seconds}s",
                    duration_seconds=round(elapsed, 4),
                )
            except FileNotFoundError as exc:
                elapsed = time.monotonic() - start
                results[name] = CheckResult(
                    name=name,
                    status="inconclusive",
                    stderr=str(exc),
                    duration_seconds=round(elapsed, 4),
                )
    return results
