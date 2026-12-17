"""Engineer agent node for generating structured code patches."""

from typing import Any

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import ENGINEER_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Patch, Task
from repopilot.config import Settings


def run_engineer(
    files: dict[str, str],
    tasks: list[Task],
    *,
    client: ModelClient,
    settings: Settings,
    feedback: str = "",
    results: dict[str, str] | None = None,
    review: dict[str, Any] | None = None,
) -> Patch:
    """Generate a structured patch for `tasks` using only the provided `files`."""
    payload: dict[str, Any] = {
        "files": files,
        "tasks": [t.model_dump() for t in tasks],
        "feedback": feedback,
        "results": results,
        "review": review,
    }
    return client.parse(
        agent_name="engineer",
        model=settings.model_for("engineer"),
        instructions=build_instructions(ENGINEER_PROMPT),
        user_input=wrap_untrusted_payload(payload),
        schema=Patch,
    )
