"""Pull Request title and body formatting from approved review packages."""

from collections.abc import Mapping
from typing import Any

from repopilot.approval.package import ReviewPackage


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
