"""Read-only repository analysis report generator and CLI command."""

import argparse
from pathlib import Path

from pydantic import BaseModel, Field

from repopilot.agents.analyst import run_analyst
from repopilot.agents.auditor import clean_findings, run_auditor
from repopilot.agents.checks import find_security_issues, find_unused_private_functions
from repopilot.agents.client import ModelClient, OpenAIModelClient
from repopilot.agents.schemas import Analysis, Finding
from repopilot.config import Settings, get_settings
from repopilot.repo.git_ops import ensure_clean_tree, get_base_commit
from repopilot.repo.reader import read_repository_files


class AnalysisReport(BaseModel):
    """Evidence-backed, read-only repository analysis report."""

    repo: str
    base_commit: str
    analysis: Analysis
    findings: list[Finding] = Field(default_factory=list)
    not_shown: list[str] = Field(default_factory=list)


def analyze_repository(
    ws: str | Path,
    *,
    client: ModelClient,
    settings: Settings,
) -> AnalysisReport:
    """Analyze a clean repository clone without modifying any files."""
    root = Path(ws).resolve()
    ensure_clean_tree(root)
    base_commit = get_base_commit(root)
    read_result = read_repository_files(root)

    payload = {"files": read_result.files, "not_shown": read_result.not_shown}
    analysis = run_analyst(payload, client=client, settings=settings)
    audit = run_auditor(payload, analysis, client=client, settings=settings)

    combined_findings = [
        *audit.findings,
        *find_security_issues(read_result.files),
        *find_unused_private_functions(read_result.files),
    ]
    return AnalysisReport(
        repo=root.name,
        base_commit=base_commit,
        analysis=analysis,
        findings=clean_findings(combined_findings),
        not_shown=read_result.not_shown,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for printing an analysis report as JSON."""
    parser = argparse.ArgumentParser(description="Analyze a clean repository clone.")
    parser.add_argument("workspace", help="Path to a clean local Git repository clone.")
    args = parser.parse_args(argv)

    settings = get_settings()
    client = OpenAIModelClient(settings)
    report = analyze_repository(args.workspace, client=client, settings=settings)
    print(report.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
