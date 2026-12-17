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


def validate_commit_messages(
    plan: Plan,
    *,
    min_words: int = 1,
    max_words: int = 4,
) -> None:
    """Require each task commit message to have between `min_words` and `max_words` words."""
    for task in plan.tasks:
        words = task.commit_message.strip().split()
        if not (min_words <= len(words) <= max_words):
            raise ValidationError(
                f"Task {task.id} commit_message must be {min_words}-{max_words} words: "
                f"{task.commit_message!r}"
            )


def plan_status(plan: Plan) -> str:
    """Return pipeline status for a plan (`PLANNED` or `NOTHING_TO_DO`)."""
    return "PLANNED" if plan.tasks else "NOTHING_TO_DO"


def run_planner(
    analysis: Analysis,
    findings: list[Finding],
    *,
    client: ModelClient,
    settings: Settings,
) -> Plan:
    """Turn confirmed findings into a task plan via the Planner agent."""
    if not findings:
        return Plan(tasks=[])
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
    validate_commit_messages(plan)
    return plan
