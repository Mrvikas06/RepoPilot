"""Planner agent node and task validation rules."""

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import PLANNER_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Analysis, Finding, Plan
from repopilot.config import Settings
from repopilot.errors import ValidationError


def validate_no_overlapping_files(plan: Plan) -> None:
    """Reject plans where the same file is assigned to multiple tasks."""
    seen: dict[str, str] = {}
    for task in plan.tasks:
        for raw_path in task.files:
            norm = raw_path.replace("\\", "/").strip()
            if norm in seen:
                raise ValidationError(
                    f"File {norm!r} assigned to multiple tasks ({seen[norm]} and {task.id})"
                )
            seen[norm] = task.id


def run_planner(
    analysis: Analysis,
    findings: list[Finding],
    *,
    client: ModelClient,
    settings: Settings,
) -> Plan:
    """Turn confirmed findings into a task plan via the Planner agent."""
    payload = {
        "analysis": analysis.model_dump(),
        "findings": [f.model_dump() for f in findings],
    }
    plan = client.parse(
        agent_name="planner",
        model=settings.model_for("planner"),
        instructions=build_instructions(PLANNER_PROMPT),
        user_input=wrap_untrusted_payload(payload),
        schema=Plan,
    )
    validate_no_overlapping_files(plan)
    return plan
