"""Tests for deterministic dead code and security checks."""

from repopilot.agents.checks import find_unused_private_functions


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
