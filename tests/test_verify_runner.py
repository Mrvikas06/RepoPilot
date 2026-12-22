"""Tests for isolated copy verification runner."""

import subprocess
from pathlib import Path

from repopilot.verify.runner import (
    SandboxConfig,
    build_docker_command,
    find_new_regressions,
    record_baseline_results,
    run_checks_on_copy,
)


def test_run_checks_on_copy_isolates_workspace_and_excludes_git_and_env(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=123\n", encoding="utf-8")
    (tmp_path / "app.py").write_text("VAL = 42\n", encoding="utf-8")

    # Side effect inside check copy must NOT affect original workspace
    import sys

    check_cmd = [
        sys.executable,
        "-c",
        (
            "from pathlib import Path; "
            "assert not Path('.git').exists(); "
            "assert not Path('.env').exists(); "
            "Path('side_effect.txt').write_text('mutated'); "
            "import app; assert app.VAL == 42"
        ),
    ]
    results = run_checks_on_copy(tmp_path, {"unit": check_cmd})
    assert results["unit"].status == "passed"
    assert not (tmp_path / "side_effect.txt").exists()


def test_sandbox_dockerfile_sets_non_root_user() -> None:
    dockerfile = Path("Dockerfile.sandbox").read_text(encoding="utf-8")
    assert "USER sandbox" in dockerfile
    assert "WORKDIR /w" in dockerfile


def test_docker_sandbox_disables_network_access(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    seen_cmds: list[list[str]] = []

    def fake_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        seen_cmds.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    results = run_checks_on_copy(
        tmp_path,
        {"tests": "pytest -q"},
        image="repopilot-sandbox:latest",
        runner=fake_runner,
    )
    assert results["tests"].status == "passed"
    assert "--network=none" in seen_cmds[0]
    assert "--memory=1g" in seen_cmds[0]
    assert "--cpus=1" in seen_cmds[0]
    assert "--pids-limit=256" in seen_cmds[0]
    assert "--cap-drop=ALL" in seen_cmds[0]
    assert "--security-opt=no-new-privileges" in seen_cmds[0]
    assert any(arg.startswith("--user=") for arg in seen_cmds[0])


def test_run_checks_on_copy_handles_timeout_safely(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")

    def timeout_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=timeout)

    results = run_checks_on_copy(
        tmp_path,
        {"slow": "pytest -q"},
        timeout_seconds=5.0,
        runner=timeout_runner,
    )
    assert results["slow"].status == "timed_out"
    assert results["slow"].timed_out is True
    assert "timed out after 5.0s" in results["slow"].stderr


def test_timed_out_docker_container_is_force_removed(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    killed: list[list[str]] = []

    def timeout_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=timeout)

    results = run_checks_on_copy(
        tmp_path,
        {"slow": "pytest -q"},
        image="repopilot-sandbox:latest",
        timeout_seconds=2.0,
        runner=timeout_runner,
        container_killer=killed.append,
    )
    assert results["slow"].status == "timed_out"
    assert len(killed) == 1
    assert killed[0][:3] == ["docker", "rm", "-f"]
    assert killed[0][3].startswith("repopilot-chk-")


def test_run_checks_captures_and_truncates_output_logs(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")

    def noisy_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout="A" * 10_000, stderr="AssertionError")

    results = run_checks_on_copy(tmp_path, {"tests": "pytest -q"}, runner=noisy_runner)
    res = results["tests"]
    assert res.status == "failed"
    assert res.stdout.startswith("...[truncated]\n")
    assert len(res.stdout) < 8_100
    assert res.stderr == "AssertionError"


def test_record_baseline_results_and_detect_regressions(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")

    def pass_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    def fail_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="fail")

    baseline = record_baseline_results(tmp_path, {"tests": "pytest -q"}, runner=pass_runner)
    after = run_checks_on_copy(tmp_path, {"tests": "pytest -q"}, runner=fail_runner)
    assert baseline["tests"].status == "passed"
    assert find_new_regressions(baseline, after) == ["tests"]


def test_build_docker_command_supports_gvisor_runtime(tmp_path: Path) -> None:
    default_cmd = build_docker_command(
        tmp_path, "pytest -q", SandboxConfig(image="repopilot-sandbox:latest")
    )
    assert not any(arg.startswith("--runtime=") for arg in default_cmd)

    gvisor_cmd = build_docker_command(
        tmp_path,
        "pytest -q",
        SandboxConfig(image="repopilot-sandbox:latest", runtime="runsc"),
    )
    assert "--runtime=runsc" in gvisor_cmd
