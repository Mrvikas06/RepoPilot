"""Tests for the Planner agent node and task validation rules."""

from repopilot.agents.client import FakeModelClient
from repopilot.agents.planner import run_planner
from repopilot.agents.schemas import Analysis, Finding, Plan, Task
from repopilot.config import Settings


def test_run_planner_returns_plan_from_model_client() -> None:
    analysis = Analysis(summary="math", languages=["Python"])
    findings = [Finding(id="1", kind="bug", path="m.py", evidence="a - b", confirmed=True)]
    expected = Plan(
        tasks=[
            Task(
                id="T1",
                instruction="Fix addition bug",
                files=["m.py"],
                acceptance="add(1, 2) == 3",
                commit_message="Fix addition bug",
            )
        ]
    )
    fake = FakeModelClient({"planner": expected})
    plan = run_planner(analysis, findings, client=fake, settings=Settings(_env_file=None))
    assert plan == expected
    assert len(fake.calls) == 1
