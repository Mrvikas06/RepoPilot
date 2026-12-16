"""Tests for structured agent output schemas."""

import pytest
from pydantic import ValidationError

from repopilot.agents.schemas import Analysis, Audit, Finding, Patch, Plan, Review


def test_schemas_validate_expected_payloads() -> None:
    analysis = Analysis(
        summary="FastAPI service",
        languages=["Python"],
        frameworks=["FastAPI"],
        important_files=["repopilot/app.py"],
    )
    audit = Audit(
        findings=[
            Finding(
                id="F-1",
                kind="bug",
                path="m.py",
                evidence="return a - b instead of a + b",
                confirmed=True,
            )
        ]
    )
    plan = Plan(tasks=[])
    patch = Patch(edits=[], notes="none")
    review = Review(verdict="APPROVED", issues=[])

    assert analysis.languages == ["Python"]
    assert audit.findings[0].confirmed is True
    assert plan.tasks == []
    assert patch.edits == []
    assert review.verdict == "APPROVED"


def test_finding_rejects_unknown_kind() -> None:
    with pytest.raises(ValidationError):
        Finding(id="1", kind="unknown", path="a.py", evidence="x", confirmed=True)  # type: ignore[arg-type]
