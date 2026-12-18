"""Tests for verification quality gates."""

import subprocess
from pathlib import Path

from repopilot.verify.gates import run_lint_gate, run_type_gate


def test_run_lint_gate_passes_and_blocks_on_failure(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")

    def ok_runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout="All checks passed!", stderr="")

    def fail_runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout="F401 unused import", stderr="")

    assert run_lint_gate(tmp_path, runner=ok_runner).status == "passed"
    failed = run_lint_gate(tmp_path, runner=fail_runner)
    assert failed.status == "failed"
    assert "F401" in failed.stdout


def test_run_type_gate_passes_and_blocks_on_type_error(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("x: int = 1\n", encoding="utf-8")

    def ok_runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout="Success: no issues found", stderr="")

    def fail_runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout="error: Incompatible types", stderr="")

    assert run_type_gate(tmp_path, runner=ok_runner).status == "passed"
    failed = run_type_gate(tmp_path, runner=fail_runner)
    assert failed.status == "failed"
    assert "Incompatible types" in failed.stdout
