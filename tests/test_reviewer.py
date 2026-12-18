"""Tests for the Reviewer agent node and blocking rules."""

from repopilot.agents.client import FakeModelClient
from repopilot.agents.reviewer import run_reviewer
from repopilot.agents.schemas import Review, Task
from repopilot.config import Settings
from repopilot.verify.models import CheckResult


def test_run_reviewer_returns_structured_review() -> None:
    tasks = [
        Task(
            id="T1",
            instruction="Fix add",
            files=["m.py"],
            acceptance="add(1,2)==3",
            commit_message="Fix addition bug",
        )
    ]
    fake = FakeModelClient({"reviewer": Review(verdict="APPROVED", issues=[])})
    review = run_reviewer(
        tasks,
        "--- a/m.py\n+++ b/m.py\n",
        {"tests": CheckResult(name="tests", status="passed", exit_code=0)},
        {"tests": CheckResult(name="tests", status="failed", exit_code=1)},
        client=fake,
        settings=Settings(_env_file=None),
    )
    assert review.verdict == "APPROVED"
    assert len(fake.calls) == 1
