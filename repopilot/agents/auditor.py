"""Auditor agent node and finding validation filters."""

from collections.abc import Iterable
from typing import Any

from repopilot.agents.client import ModelClient
from repopilot.agents.prompts import AUDITOR_PROMPT, build_instructions, wrap_untrusted_payload
from repopilot.agents.schemas import Analysis, Audit, Finding
from repopilot.config import Settings


def has_evidence(finding: Finding) -> bool:
    """Return True when a finding cites both a non-empty path and concrete evidence."""
    return bool(finding.path.strip()) and bool(finding.evidence.strip())


def require_evidence(findings: Iterable[Finding]) -> list[Finding]:
    """Keep only findings that include non-empty path and evidence."""
    return [f for f in findings if has_evidence(f)]


def filter_confirmed(findings: Iterable[Finding]) -> list[Finding]:
    """Keep only findings marked as confirmed."""
    return [f for f in findings if f.confirmed]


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
