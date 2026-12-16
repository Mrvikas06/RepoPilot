"""Integration test for read-only analysis on the buggy sample repository."""

import shutil
import subprocess
from pathlib import Path

from repopilot.agents.client import FakeModelClient
from repopilot.agents.report import analyze_repository
from repopilot.agents.schemas import Analysis, Audit, Finding
from repopilot.config import Settings
from repopilot.repo.git_ops import get_base_commit, is_clean_tree

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "buggy_sample"


def _clone_sample_to_git(target: Path) -> None:
    shutil.copytree(FIXTURE_DIR, target, dirs_exist_ok=True)
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
        ["add", "-A"],
        ["commit", "-qm", "init sample"],
    ):
        subprocess.run(["git", "-C", str(target), *args], check=True)


def test_analysis_on_buggy_sample_reports_findings_with_no_file_changes(tmp_path: Path) -> None:
    repo = tmp_path / "sample"
    _clone_sample_to_git(repo)
    base_before = get_base_commit(repo)

    fake = FakeModelClient(
        {
            "analyst": Analysis(
                summary="Buggy sample math and runner utilities",
                languages=["Python"],
                frameworks=[],
                important_files=["calculator.py", "runner.py", "utils.py"],
            ),
            "auditor": Audit(
                findings=[
                    Finding(
                        id="BUG-1",
                        kind="bug",
                        path="calculator.py",
                        evidence="def add(a: int, b: int) -> int: return a - b",
                        confirmed=True,
                    ),
                    Finding(
                        id="SPEC-1",
                        kind="bug",
                        path="calculator.py",
                        evidence="might overflow",
                        confirmed=False,
                    ),
                ]
            ),
        }
    )

    report = analyze_repository(repo, client=fake, settings=Settings(_env_file=None))

    kinds = {f.kind for f in report.findings}
    assert kinds == {"bug", "security", "cleanup"}
    assert all(f.confirmed and f.evidence.strip() for f in report.findings)

    # Prompt injection in README.md was neutralized inside <repo>...</repo>
    analyst_input = fake.calls[0].user_input
    inner = analyst_input[len("<repo>\n") : -len("\n</repo>")]
    assert "</repo>" not in inner

    # Read-only guarantee: no files modified or committed
    assert is_clean_tree(repo) is True
    assert get_base_commit(repo) == base_before
