"""Tests for tokenless cloning, remote branch inspection, and safe pushing."""

import subprocess
from pathlib import Path

import pytest

from repopilot.errors import ApprovalError, RepositoryAccessError
from repopilot.github.git_remote import (
    GitHubPushRejectedError,
    clone_without_persisting_tokens,
    detect_moved_base_branch,
    list_remote_branches,
    push_approved_branch,
)


def test_clone_without_persisting_tokens_uses_transient_header_and_blocks_url_creds(
    tmp_path: Path,
) -> None:
    seen: list[tuple[list[str], dict[str, str]]] = []

    def fake_runner(
        cmd: list[str], env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        seen.append((cmd, env))
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    dest = tmp_path / "clone"
    clone_without_persisting_tokens(
        "https://github.com/Mrvikas06/RepoPilot.git",
        dest,
        token="ghs_secret_tok",
        runner=fake_runner,
    )
    cmd, env = seen[0]
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    assert any("http.extraheader=AUTHORIZATION: basic " in arg for arg in cmd)
    assert cmd[-2:] == ["https://github.com/Mrvikas06/RepoPilot.git", str(dest)]

    with pytest.raises(RepositoryAccessError, match="embedded credentials"):
        clone_without_persisting_tokens(
            "https://x-access-token:ghs_tok@github.com/a/b.git",
            dest,
            runner=fake_runner,
        )


def test_list_remote_branches_parses_ls_remote_heads(tmp_path: Path) -> None:
    def fake_runner(
        cmd: list[str], _env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        stdout = (
            f"{'a' * 40}\trefs/heads/main\n"
            f"{'b' * 40}\trefs/heads/feature/auth\n"
        )
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    branches = list_remote_branches(tmp_path, runner=fake_runner)
    assert branches == {"main": "a" * 40, "feature/auth": "b" * 40}


def test_detect_moved_base_branch_raises_when_remote_sha_changes(tmp_path: Path) -> None:
    def fake_runner(
        cmd: list[str], _env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            cmd, 0, stdout=f"{'b' * 40}\trefs/heads/main\n", stderr=""
        )

    detect_moved_base_branch(tmp_path, "main", "b" * 40, runner=fake_runner)
    with pytest.raises(ApprovalError, match="moved from"):
        detect_moved_base_branch(tmp_path, "main", "a" * 40, runner=fake_runner)
    with pytest.raises(ApprovalError, match="no longer exists"):
        detect_moved_base_branch(tmp_path, "develop", "a" * 40, runner=fake_runner)


def test_push_approved_branch_pushes_feature_branch_without_force(tmp_path: Path) -> None:
    seen: list[list[str]] = []

    def fake_runner(
        cmd: list[str], _env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        seen.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    push_approved_branch(tmp_path, "repopilot/run-1", token="ghs_tok", runner=fake_runner)
    assert seen[0][-3:] == ["push", "origin", "repopilot/run-1"]
    assert "--force" not in seen[0]
    assert "-f" not in seen[0]


@pytest.mark.parametrize("bad_branch", ["main", "master", "develop", "feature/other", ""])
def test_push_approved_branch_refuses_default_and_non_feature_branches(
    tmp_path: Path, bad_branch: str
) -> None:
    called = False

    def fake_runner(
        cmd: list[str], _env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        nonlocal called
        called = True
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    with pytest.raises(RepositoryAccessError, match="Refused push"):
        push_approved_branch(tmp_path, bad_branch, default_branch="develop", runner=fake_runner)
    assert called is False


@pytest.mark.parametrize(
    ("stderr", "expected_reason"),
    [
        ("! [rejected] repopilot/r1 -> repopilot/r1 (non-fast-forward)", "non_fast_forward"),
        ("remote: error: GH006: Protected branch update failed", "protected_branch"),
        ("remote: Permission to repo.git denied to user.", "permission_denied"),
    ],
)
def test_push_approved_branch_classifies_rejected_push_errors(
    tmp_path: Path, stderr: str, expected_reason: str
) -> None:
    def failing_runner(
        cmd: list[str], _env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        raise subprocess.CalledProcessError(1, cmd, stderr=stderr)

    with pytest.raises(GitHubPushRejectedError) as exc_info:
        push_approved_branch(tmp_path, "repopilot/r1", runner=failing_runner)
    assert exc_info.value.reason == expected_reason
    assert exc_info.value.status_code == 409
