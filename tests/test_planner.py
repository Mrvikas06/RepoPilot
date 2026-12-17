"""Tests for the Planner agent node and task validation rules."""

import pytest

from repopilot.agents.client import FakeModelClient
from repopilot.agents.planner import (
    plan_status,
    run_planner,
    validate_commit_messages,
    validate_no_overlapping_files,
)
from repopilot.agents.schemas import Analysis, Finding, Plan, Task
from repopilot.config import Settings
from repopilot.errors import ValidationError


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


def test_validate_no_overlapping_files_rejects_duplicate_file() -> None:
    plan = Plan(
        tasks=[
            Task(
                id="T1",
                instruction="Fix bug A",
                files=["m.py"],
                acceptance="a",
                commit_message="Fix bug A",
            ),
            Task(
                id="T2",
                instruction="Fix bug B",
                files=["m.py"],
                acceptance="b",
                commit_message="Fix bug B",
            ),
        ]
    )
    with pytest.raises(ValidationError):
        validate_no_overlapping_files(plan)


@pytest.mark.parametrize("bad_message", ["", "   ", "This commit message has way too many words"])
def test_validate_commit_messages_rejects_out_of_bounds_length(bad_message: str) -> None:
    plan = Plan(
        tasks=[
            Task(
                id="T1",
                instruction="Fix bug",
                files=["m.py"],
                acceptance="ok",
                commit_message=bad_message,
            )
        ]
    )
    with pytest.raises(ValidationError):
        validate_commit_messages(plan)


def test_run_planner_handles_empty_findings_without_calling_model() -> None:
    analysis = Analysis(summary="clean", languages=["Python"])
    fake = FakeModelClient({})
    plan = run_planner(analysis, [], client=fake, settings=Settings(_env_file=None))
    assert plan.tasks == []
    assert plan_status(plan) == "NOTHING_TO_DO"
    assert fake.calls == []


def test_planner_normalizes_overlapping_paths_and_allows_four_word_message() -> None:
    overlapping = Plan(
        tasks=[
            Task(
                id="T1",
                instruction="Fix a",
                files=["src\\m.py"],
                acceptance="ok",
                commit_message="Fix addition bug now",
            ),
            Task(
                id="T2",
                instruction="Fix b",
                files=["src/m.py"],
                acceptance="ok",
                commit_message="Update math",
            ),
        ]
    )
    validate_commit_messages(overlapping)
    with pytest.raises(ValidationError):
        validate_no_overlapping_files(overlapping)
