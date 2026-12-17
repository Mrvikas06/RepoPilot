"""Typed LangGraph state definition for RepoPilot runs."""

from typing import Any, TypedDict


class RunState(TypedDict, total=False):
    """Shared state passed across LangGraph pipeline nodes."""

    run_id: str
    repo: str
    ws: str
    base: str
    checks: dict[str, str]
    image: str
    push: bool
    files: dict[str, str]
    not_shown: list[str]
    baseline: dict[str, str]
    analysis: dict[str, Any]
    findings: list[dict[str, Any]]
    tasks: list[dict[str, Any]]
    edits: list[dict[str, Any]]
    diff: str
    results: dict[str, str]
    review: dict[str, Any]
    attempts: int
    feedback: str
    package: dict[str, Any]
    decision: dict[str, Any]
    commits: list[str]
    status: str
