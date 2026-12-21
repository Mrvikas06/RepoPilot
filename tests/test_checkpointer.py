"""Tests for durable SQLAlchemy LangGraph checkpointer."""

import subprocess
from pathlib import Path

from langgraph.types import Command

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Edit, Finding, Patch, Plan, Review, Task
from repopilot.config import Settings
from repopilot.db import create_db_engine
from repopilot.graph.checkpointer import SQLAlchemyCheckpointSaver
from repopilot.graph.pipeline import build_approval_graph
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


def test_sqlalchemy_checkpointer_survives_new_graph_instance(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'cp.db').as_posix()}"

    engine1 = create_db_engine(db_url)
    try:
        cp1 = SQLAlchemyCheckpointSaver(engine1)
        app1 = build_approval_graph(
            client=_fake_client(),
            settings=Settings(_env_file=None),
            checkpointer=cp1,
            command_runner=_pass_runner,
        )
        cfg = {"configurable": {"thread_id": "durable-1"}}
        paused = app1.invoke(
            {"run_id": "durable-1", "repo": "demo", "ws": str(repo), "checks": {"tests": "pytest"}},
            cfg,
        )
        pkg = paused["__interrupt__"][0].value
    finally:
        engine1.dispose()

    # Simulate process restart with a brand-new engine, checkpointer, and compiled graph
    engine2 = create_db_engine(db_url)
    try:
        cp2 = SQLAlchemyCheckpointSaver(engine2)
        app2 = build_approval_graph(
            client=_fake_client(),
            settings=Settings(_env_file=None),
            checkpointer=cp2,
            command_runner=_pass_runner,
        )
        out = app2.invoke(Command(resume={**pkg, "action": "approve", "user": "vikas"}), cfg)
        assert out["status"] == "COMPLETED"
        assert run_git(repo, "rev-list", "--count", "--all") == "2"
    finally:
        engine2.dispose()
