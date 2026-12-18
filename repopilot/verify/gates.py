"""Verification gates: lint, type-check, and secret scanning."""

import re
from pathlib import Path

from repopilot.verify.models import CheckResult
from repopilot.verify.runner import CommandRunner, run_checks_on_copy

SECRET_REGEXES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("github_token", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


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


def run_secret_scan_gate(ws: str | Path, diff: str = "") -> CheckResult:
    """Scan added diff lines and repository files for accidental secret leaks."""
    hits: list[str] = []

    for line in diff.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            for label, pattern in SECRET_REGEXES:
                if pattern.search(line):
                    hits.append(f"diff:{label}")

    root = Path(ws)
    if root.exists():
        for path in root.rglob("*"):
            if ".git" in path.parts or not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for label, pattern in SECRET_REGEXES:
                if pattern.search(text):
                    hits.append(f"{path.relative_to(root).as_posix()}:{label}")

    if hits:
        return CheckResult(
            name="secret_scan",
            status="failed",
            exit_code=1,
            stderr=f"Secret scan blocked: {', '.join(sorted(set(hits)))}",
        )
    return CheckResult(name="secret_scan", status="passed", exit_code=0, stdout="No secrets found")
