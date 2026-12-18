"""Tests for verification check result states."""

from repopilot.verify.models import CheckResult, all_checks_passed


def test_all_checks_passed_requires_non_empty_and_all_passed() -> None:
    assert all_checks_passed({}) is False
    assert (
        all_checks_passed({"tests": CheckResult(name="tests", status="passed", exit_code=0)})
        is True
    )
    assert (
        all_checks_passed(
            {
                "tests": CheckResult(name="tests", status="passed", exit_code=0),
                "lint": CheckResult(name="lint", status="inconclusive", exit_code=127),
            }
        )
        is False
    )
    assert (
        all_checks_passed(
            {"tests": CheckResult(name="tests", status="timed_out", timed_out=True)}
        )
        is False
    )
