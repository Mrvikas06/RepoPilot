"""Tests for Pull Request description formatting."""

from repopilot.approval.package import CommitGroup, ReviewPackage
from repopilot.github.pr import format_pull_request_description


def test_format_pull_request_description_includes_commits_checks_and_hashes() -> None:
    pkg = ReviewPackage(
        run_id="run-7",
        repo="Mrvikas06/RepoPilot",
        base="a" * 40,
        tree="b" * 40,
        commits=[CommitGroup(message="Fix addition bug", files=["m.py", "tests/test_m.py"])],
        plan_hash="p" * 64,
        report={
            "results": {"tests": {"status": "passed"}, "secret_scan": {"status": "passed"}},
            "review": {"verdict": "APPROVED", "issues": []},
        },
        report_hash="r" * 64,
        expires=2_000.0,
        diff="--- a/m.py\n+++ b/m.py\n",
    )
    body = format_pull_request_description(pkg, summary="Fix sign error in add().")
    assert "## Summary" in body
    assert "Fix sign error in add()." in body
    assert "**Fix addition bug**" in body
    assert "`tests`: passed" in body
    assert "Verdict: `APPROVED`" in body
    assert f"Approved Tree: `{'b' * 40}`" in body
