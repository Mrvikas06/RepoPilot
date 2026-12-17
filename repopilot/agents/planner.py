"""Planner agent node and task validation rules."""

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import PLANNER_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Analysis, Finding, Plan
from repopilot.config import Settings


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
    return client.parse(
        agent_name="planner",
        model=settings.model_for("planner"),
        instructions=build_instructions(PLANNER_PROMPT),
        user_input=wrap_untrusted_payload(payload),
        schema=Plan,
    )
