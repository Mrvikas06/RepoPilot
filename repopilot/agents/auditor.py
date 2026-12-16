"""Auditor agent node and finding validation filters."""

from typing import Any

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import AUDITOR_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Analysis, Audit
from repopilot.config import Settings


def run_auditor(
    payload: dict[str, Any],
    analysis: Analysis,
    *,
    client: ModelClient,
    settings: Settings,
) -> Audit:
    """Run the Auditor agent with repository files and Analyst context."""
    combined_payload = {**payload, "analysis": analysis.model_dump()}
    return client.parse(
        agent_name="auditor",
        model=settings.model_for("auditor"),
        instructions=build_instructions(AUDITOR_PROMPT),
        user_input=wrap_untrusted_payload(combined_payload),
        schema=Audit,
    )
