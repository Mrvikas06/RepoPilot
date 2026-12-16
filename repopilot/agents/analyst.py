"""Analyst agent node for repository mapping."""

from typing import Any

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import ANALYST_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Analysis
from repopilot.config import Settings


def run_analyst(
    payload: dict[str, Any],
    *,
    client: ModelClient,
    settings: Settings,
) -> Analysis:
    """Run the Analyst agent against a repository payload."""
    return client.parse(
        agent_name="analyst",
        model=settings.model_for("analyst"),
        instructions=build_instructions(ANALYST_PROMPT),
        user_input=wrap_untrusted_payload(payload),
        schema=Analysis,
    )
