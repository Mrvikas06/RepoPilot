"""Full pipeline fixture test: analyze -> plan -> implement -> reviewable diff."""

import shutil
import subprocess
from pathlib import Path

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Edit, Finding, Patch, Plan, Task
from repopilot.config import Settings
from repopilot.graph.pipeline import build_engineering_graph
from repopilot.repo.git_ops import get_base_commit, run_git

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "buggy_sample"


def _clone_sample_repo(target: Path) -> None:
    shutil.copytree(FIXTURE_DIR, target, dirs_exist_ok=True)
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
        ["add", "-A"],
        ["commit", "-qm", "init sample"],
    ):
        subprocess.run(["git", "-C", str(target), *args], check=True)


def test_full_engineering_pipeline_fixture_produces_reviewable_diff(tmp_path: Path) -> None:
    repo = tmp_path / "sample"
    _clone_sample_repo(repo)
    base_before = get_base_commit(repo)

    fixed_calculator = (
        '"""Sample calculator module."""\n\n\n'
        "def add(a: int, b: int) -> int:\n"
        '    """Return the sum of two integers."""\n'
        "    return a + b\n\n\n"
        "def divide(a: float, b: float) -> float:\n"
        '    """Divide `a` by `b`."""\n'
        "    return a / b\n"
    )
    regression_test = (
        "from calculator import add\n\n\n"
        "def test_add_returns_sum() -> None:\n"
        "    assert add(2, 3) == 5\n"
    )

    fake = FakeModelClient(
        {
            "analyst": Analysis(
                summary="Buggy sample repo",
                languages=["Python"],
                important_files=["calculator.py"],
            ),
            "auditor": Audit(
                findings=[
                    Finding(
                        id="BUG-1",
                        kind="bug",
                        path="calculator.py",
                        evidence="return a - b",
                        confirmed=True,
                    )
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Fix add() to return a + b",
                        files=["calculator.py"],
                        acceptance="add(2, 3) == 5",
                        commit_message="Fix addition bug",
                    )
                ]
            ),
            "engineer": Patch(
                edits=[
                    Edit(path="calculator.py", content=fixed_calculator, delete=False),
                    Edit(path="tests/test_calculator.py", content=regression_test, delete=False),
                ],
                notes="Fixed add() and added regression test",
            ),
        }
    )

    app = build_engineering_graph(client=fake, settings=Settings(_env_file=None))
    out = app.invoke(
        {"run_id": "fixture-1", "repo": "sample", "ws": str(repo)},
        {"configurable": {"thread_id": "fixture-1"}},
    )

    assert out["status"] == "IMPLEMENTED"
    assert out["attempts"] == 1
    assert "return a + b" in out["diff"]
    assert "+++ b/tests/test_calculator.py" in out["diff"]
    # No commits were created without approval
    assert get_base_commit(repo) == base_before
    assert run_git(repo, "rev-list", "--count", "HEAD") == "1"
