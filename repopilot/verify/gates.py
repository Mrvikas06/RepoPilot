"""Verification gates: lint, type-check, and secret scanning."""

from pathlib import Path

from repopilot.verify.models import CheckResult
from repopilot.verify.runner import CommandRunner, run_checks_on_copy


def run_lint_gate(
    ws: str | Path,
    command: str | list[str] = "ruff check .",
    *,
    image: str = "",
    timeout_seconds: float = 120.0,
    runner: CommandRunner | None = None,
) -> CheckResult:
    """Run the configured lint gate on an isolated copy of `ws`."""
    return run_checks_on_copy(
        ws,
        {"lint": command},
        image=image,
        timeout_seconds=timeout_seconds,
        runner=runner,
    )["lint"]


def run_type_gate(
    ws: str | Path,
    command: str | list[str] = "mypy .",
    *,
    image: str = "",
    timeout_seconds: float = 180.0,
    runner: CommandRunner | None = None,
) -> CheckResult:
    """Run the configured type-check gate on an isolated copy of `ws`."""
    return run_checks_on_copy(
        ws,
        {"typecheck": command},
        image=image,
        timeout_seconds=timeout_seconds,
        runner=runner,
    )["typecheck"]
