"""Pull Request title and body formatting from approved review packages."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from repopilot.approval.package import ReviewPackage
from repopilot.github.client import GitHubClient, PullRequestInfo
from repopilot.github.git_remote import (
    GitRunner,
    detect_moved_base_branch,
    push_approved_branch,
)


def format_pull_request_description(
    package: ReviewPackage | Mapping[str, Any],
    *,
    summary: str = "",
) -> str:
    """Format a factual, emoji-free Markdown Pull Request description."""
    pkg = package if isinstance(package, ReviewPackage) else ReviewPackage.model_validate(package)

    lines = ["## Summary"]
    lines.append(summary.strip() or f"Automated fix approved for run `{pkg.run_id}`.")
    lines.append("")
    lines.append("## Commits")
    for group in pkg.commits:
        files_text = ", ".join(f"`{path}`" for path in group.files)
        lines.append(f"- **{group.message}** ({files_text})")

    results = pkg.report.get("results", {})
    if isinstance(results, Mapping) and results:
        lines.append("")
        lines.append("## Verification Checks")
        for name, item in sorted(results.items()):
            status = item.get("status", "unknown") if isinstance(item, Mapping) else str(item)
            lines.append(f"- `{name}`: {status}")

    review = pkg.report.get("review", {})
    if isinstance(review, Mapping) and review.get("verdict"):
        lines.append("")
        lines.append("## Review")
        lines.append(f"- Verdict: `{review['verdict']}`")

    lines.append("")
    lines.append("## Provenance")
    lines.append(f"- Run ID: `{pkg.run_id}`")
    lines.append(f"- Base Commit: `{pkg.base}`")
    lines.append(f"- Approved Tree: `{pkg.tree}`")
    return "\n".join(lines)


def publish_approved_pull_request(
    ws: str | Path,
    package: ReviewPackage | Mapping[str, Any],
    *,
    installation_id: int,
    full_name: str,
    gh_client: GitHubClient,
    token: str,
    title: str | None = None,
    summary: str = "",
    git_runner: GitRunner | None = None,
) -> PullRequestInfo:
    """Verify remote base, push the approved feature branch, and open a Pull Request."""
    pkg = package if isinstance(package, ReviewPackage) else ReviewPackage.model_validate(package)
    repo_info = gh_client.check_repository_access(installation_id, full_name, require_push=True)
    default_branch = repo_info.default_branch
    branch = f"repopilot/{pkg.run_id}"

    detect_moved_base_branch(
        ws,
        default_branch,
        pkg.base,
        token=token,
        runner=git_runner,
    )
    push_approved_branch(
        ws,
        branch,
        default_branch=default_branch,
        token=token,
        runner=git_runner,
    )
    pr_title = title or (pkg.commits[0].message if pkg.commits else f"RepoPilot fix {pkg.run_id}")
    body = format_pull_request_description(pkg, summary=summary)
    return gh_client.create_pull_request(
        installation_id,
        full_name,
        title=pr_title,
        body=body,
        head=branch,
        base=default_branch,
    )
