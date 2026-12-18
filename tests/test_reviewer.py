"""Tests for the Reviewer agent node and blocking rules."""

from repopilot.agents.client import FakeModelClient
from repopilot.agents.reviewer import has_blocking_issues, is_review_approved, run_reviewer
from repopilot.agents.schemas import Issue, Review, Task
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


def test_is_review_approved_blocks_critical_and_high_issues() -> None:
    critical = Review(
        verdict="APPROVED",  # Even if verdict says APPROVED, critical issue must block!
        issues=[
            Issue(severity="critical", path="m.py", problem="sql injection", fix="parameterize")
        ],
    )
    assert has_blocking_issues(critical) is True
    assert is_review_approved(critical) is False

    warning_only = Review(
        verdict="APPROVED_WITH_WARNINGS",
        issues=[Issue(severity="low", path="m.py", problem="docstring", fix="add docstring")],
    )
    assert is_review_approved(warning_only) is True
