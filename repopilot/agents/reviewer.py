"""Reviewer agent node and approval gating helpers."""

from collections.abc import Mapping
from typing import Any

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import REVIEWER_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Review, Task
from repopilot.config import Settings
from repopilot.verify.models import CheckResult


def _serialize_checks(checks: Mapping[str, CheckResult | Mapping[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, item in checks.items():
        out[name] = item.model_dump() if isinstance(item, CheckResult) else dict(item)
    return out


def run_reviewer(
    tasks: list[Task],
    diff: str,
    results: Mapping[str, CheckResult | Mapping[str, Any]],
    baseline: Mapping[str, CheckResult | Mapping[str, Any]],
    *,
    client: ModelClient,
    settings: Settings,
    feedback: str = "",
) -> Review:
    """Invoke the independent Reviewer agent on the diff and verification results."""
    payload = {
        "tasks": [t.model_dump() for t in tasks],
        "feedback": feedback,
        "diff": diff,
        "results": _serialize_checks(results),
        "baseline": _serialize_checks(baseline),
    }
    return client.parse(
        agent_name="reviewer",
        model=settings.model_for("reviewer"),
        instructions=build_instructions(REVIEWER_PROMPT),
        user_input=wrap_untrusted_payload(payload),
        schema=Review,
    )
