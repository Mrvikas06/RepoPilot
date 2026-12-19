"""Tests for the LangGraph approval interrupt and decision routing."""

import subprocess
from pathlib import Path

from langgraph.types import Command

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Edit, Finding, Patch, Plan, Review, Task
from repopilot.config import Settings
from repopilot.graph.pipeline import build_approval_graph
from repopilot.repo.git_ops import run_git


def _init_repo(root: Path, files: dict[str, str]) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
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


def test_approval_graph_pauses_at_interrupt_with_review_package(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})
    app = build_approval_graph(
        client=_fake_client(),
        settings=Settings(_env_file=None),
        command_runner=_pass_runner,
    )
    out = app.invoke(
        {"run_id": "app-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        {"configurable": {"thread_id": "app-1"}},
    )
    assert "__interrupt__" in out
    pkg = out["__interrupt__"][0].value
    assert pkg["run_id"] == "app-1"
    assert len(pkg["tree"]) == 40
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "1"


def test_approval_graph_handles_change_request_feedback(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})
    engineer_calls = 0

    def engineer_fn(payload: str) -> Patch:
        nonlocal engineer_calls
        engineer_calls += 1
        body = (
            "def add(a, b): return a + b\n"
            if engineer_calls == 1
            else "def add(a: int, b: int) -> int: return a + b\n"
        )
        return Patch(edits=[Edit(path="m.py", content=body, delete=False)], notes="fix")

    fake = FakeModelClient(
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
            "engineer": engineer_fn,
            "reviewer": Review(verdict="APPROVED", issues=[]),
        }
    )
    app = build_approval_graph(
        client=fake,
        settings=Settings(_env_file=None),
        command_runner=_pass_runner,
    )
    cfg = {"configurable": {"thread_id": "chg-1"}}
    paused = app.invoke(
        {"run_id": "chg-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        cfg,
    )
    assert "__interrupt__" in paused

    paused_again = app.invoke(
        Command(resume={"action": "request_changes", "feedback": "Add type annotations"}),
        cfg,
    )
    assert "__interrupt__" in paused_again
    assert engineer_calls == 2
    assert "a: int, b: int" in paused_again["__interrupt__"][0].value["diff"]


def test_approval_graph_handles_rejected_change_set(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})
    app = build_approval_graph(
        client=_fake_client(),
        settings=Settings(_env_file=None),
        command_runner=_pass_runner,
    )
    cfg = {"configurable": {"thread_id": "rej-1"}}
    paused = app.invoke(
        {"run_id": "rej-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        cfg,
    )
    assert "__interrupt__" in paused

    out = app.invoke(Command(resume={"action": "reject", "user": "vikas"}), cfg)
    assert out["status"] == "REJECTED"
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "1"
