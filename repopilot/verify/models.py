"""Structured result models and status helpers for verification checks."""

from typing import Literal

from pydantic import BaseModel

CheckStatus = Literal["passed", "failed", "inconclusive", "timed_out"]


class CheckResult(BaseModel):
    """Outcome of a single verification check command."""

    name: str
    status: CheckStatus
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    duration_seconds: float = 0.0


def all_checks_passed(results: dict[str, CheckResult]) -> bool:
    """Return True only when at least one check ran and every check passed."""
    return bool(results) and all(item.status == "passed" for item in results.values())
