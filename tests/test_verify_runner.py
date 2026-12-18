"""Tests for isolated copy verification runner."""

from pathlib import Path

from repopilot.verify.runner import run_checks_on_copy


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
