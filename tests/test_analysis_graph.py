"""Tests for the LangGraph analysis and planning graph."""

import subprocess
from pathlib import Path

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Finding, Plan, Task
from repopilot.config import Settings
from repopilot.graph.pipeline import build_analysis_graph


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


def test_analysis_graph_runs_analyze_then_plan(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})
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
        }
    )
    app = build_analysis_graph(client=fake, settings=Settings(_env_file=None))
    out = app.invoke(
        {"run_id": "r1", "repo": "demo", "ws": str(tmp_path)},
        {"configurable": {"thread_id": "r1"}},
    )
    assert out["status"] == "PLANNED"
    assert len(out["tasks"]) == 1
    assert out["tasks"][0]["commit_message"] == "Fix addition bug"


def test_analysis_graph_returns_nothing_to_do_when_no_confirmed_findings(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a + b\n"})
    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="math", languages=["Python"]),
            "auditor": Audit(findings=[]),
        }
    )
    app = build_analysis_graph(client=fake, settings=Settings(_env_file=None))
    out = app.invoke(
        {"run_id": "r2", "repo": "demo", "ws": str(tmp_path)},
        {"configurable": {"thread_id": "r2"}},
    )
    assert out["status"] == "NOTHING_TO_DO"
    assert out["tasks"] == []
