"""Tests for deterministic dead code and security checks."""

from repopilot.agents.checks import find_security_issues, find_unused_private_functions


def test_find_unused_private_functions_detects_unreferenced_helper() -> None:
    files = {
        "app.py": (
            "def _used():\n    return 1\n\n"
            "def _unused_helper():\n    return 2\n\n"
            "def public():\n    return _used()\n"
        )
    }
    findings = find_unused_private_functions(files)
    assert len(findings) == 1
    assert findings[0].kind == "cleanup"
    assert "_unused_helper" in findings[0].evidence
    assert findings[0].confirmed is True


def test_find_security_issues_flags_eval_and_shell_true() -> None:
    files = {
        "danger.py": (
            "import subprocess\n"
            "def run(cmd):\n"
            "    subprocess.run(cmd, shell=True)\n"
            "    return eval(cmd)\n"
        )
    }
    findings = find_security_issues(files)
    assert len(findings) == 2
    assert all(f.kind == "security" and f.confirmed for f in findings)
    evidences = " ".join(f.evidence for f in findings)
    assert "shell=True" in evidences
    assert "eval()" in evidences


def test_dead_code_uses_word_boundaries_and_skips_syntax_errors() -> None:
    files = {
        "a.py": (
            "def _helper():\n    return 1\n\n"
            "def _helper_v2():\n    return 2\n\n"
            "def run():\n    return _helper_v2()\n"
        ),
        "broken.py": "def broken(:\n",
    }
    findings = find_unused_private_functions(files)
    assert [f.evidence for f in findings] == ["def _helper at line 1 has no references"]
    assert find_security_issues(files) == []
