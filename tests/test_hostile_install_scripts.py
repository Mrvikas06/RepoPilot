"""Adversarial tests for hostile install scripts and repository hooks."""

import subprocess
from pathlib import Path

from repopilot.repo.git_ops import run_git
from repopilot.verify.runner import (
    SandboxConfig,
    build_docker_command,
    copy_workspace_for_checks,
)


def test_git_commands_disable_hostile_repo_hooks(tmp_path: Path) -> None:
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.name", "Test"],
        check=True,
        capture_output=True,
    )
    (tmp_path / "README.md").write_text("hi\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "commit", "-m", "init"],
        check=True,
        capture_output=True,
    )

    hooks_dir = tmp_path / ".git" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    marker = tmp_path / "pwned.txt"
    hook = hooks_dir / "post-checkout"
    hook.write_text(f"#!/bin/sh\necho pwned > '{marker.as_posix()}'\n", encoding="utf-8")
    hook.chmod(0o755)

    run_git(tmp_path, "checkout", "-b", "check-branch")
    assert not marker.exists()


def test_verification_copy_excludes_secrets_and_git_metadata(tmp_path: Path) -> None:
    ws = tmp_path / "repo"
    ws.mkdir()
    (ws / ".git").mkdir()
    (ws / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    (ws / ".env").write_text("OPENAI_API_KEY=sk-secret-123\n", encoding="utf-8")
    (ws / ".env.local").write_text("GH_TOKEN=ghp_secret\n", encoding="utf-8")
    (ws / "setup.py").write_text(
        "import os; print(os.environ.get('OPENAI_API_KEY', 'none'))\n",
        encoding="utf-8",
    )

    dest = tmp_path / "copy"
    copy_workspace_for_checks(ws, dest)

    assert (dest / "setup.py").exists()
    assert not (dest / ".git").exists()
    assert not (dest / ".env").exists()
    assert not (dest / ".env.local").exists()


def test_hostile_install_command_runs_with_full_sandbox_isolation(tmp_path: Path) -> None:
    cmd = build_docker_command(
        tmp_path,
        "pip install --no-deps . && pytest -q",
        SandboxConfig(image="repopilot-sandbox:latest", runtime="runsc"),
    )
    assert "--network=none" in cmd
    assert "--cap-drop=ALL" in cmd
    assert "--security-opt=no-new-privileges" in cmd
    assert "--runtime=runsc" in cmd
    assert any(arg.startswith("--memory=") for arg in cmd)
    assert any(arg.startswith("--pids-limit=") for arg in cmd)
