"""Tests for the read-only analysis report command."""

import subprocess
from pathlib import Path

from repopilot.agents.client import FakeModelClient
from repopilot.agents.report import analyze_repository, main
from repopilot.agents.schemas import Analysis, Audit, Finding
from repopilot.config import Settings
from repopilot.repo.git_ops import is_clean_tree


def _init_repo(root: Path, files: dict[str, str]) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)


def test_analyze_repository_returns_report_without_modifying_files(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"app.py": "def add(a, b): return a - b\n"})
    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="app", languages=["Python"], important_files=["app.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="app.py", evidence="a - b", confirmed=True),
                    Finding(id="2", kind="bug", path="app.py", evidence="guess", confirmed=False),
                ]
            ),
        }
    )
    report = analyze_repository(tmp_path, client=fake, settings=Settings(_env_file=None))
    assert report.repo == tmp_path.name
    assert len(report.base_commit) == 40
    assert [f.id for f in report.findings] == ["1"]
    assert is_clean_tree(tmp_path) is True


def test_report_cli_main_prints_json(tmp_path: Path, monkeypatch, capsys) -> None:
    _init_repo(tmp_path, {"app.py": "x = 1\n"})
    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="app", languages=["Python"]),
            "auditor": Audit(findings=[]),
        }
    )
    monkeypatch.setattr("repopilot.agents.report.OpenAIModelClient", lambda _s: fake)
    code = main([str(tmp_path)])
    assert code == 0
    assert '"base_commit":' in capsys.readouterr().out
