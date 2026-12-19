"""Tests for the interactive terminal approval command."""

import subprocess
from pathlib import Path

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Edit, Finding, Patch, Plan, Review, Task
from repopilot.approval.cli import run_terminal_approval
from repopilot.config import Settings
from repopilot.repo.git_ops import run_git


def _init_repo(root: Path) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    (root / "m.py").write_text("def add(a, b): return a - b\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)


def _pass_runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")


def _fake_client() -> FakeModelClient:
    return FakeModelClient(
        {
            "analyst": Analysis(summary="math", languages=["Python"], important_files=["m.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="m.py", evidence="a - b", confirmed=True)
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Fix add",
                        files=["m.py"],
                        acceptance="add(1,2)==3",
                        commit_message="Fix addition bug",
                    )
                ]
            ),
            "engineer": Patch(
                edits=[Edit(path="m.py", content="def add(a, b): return a + b\n", delete=False)],
                notes="fixed",
            ),
            "reviewer": Review(verdict="APPROVED", issues=[]),
        }
    )


def test_run_terminal_approval_commits_on_approve(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    printed: list[str] = []
    out = run_terminal_approval(
        tmp_path,
        "pytest",
        client=_fake_client(),
        settings=Settings(_env_file=None),
        command_runner=_pass_runner,
        input_fn=lambda _prompt: "approve",
        output_fn=printed.append,
        user="vikas",
    )
    assert out["status"] == "COMPLETED"
    assert len(out["commits"]) == 1
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "2"
    assert any("status=COMPLETED" in line for line in printed)
