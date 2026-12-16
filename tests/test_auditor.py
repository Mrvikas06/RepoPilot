"""Tests for the Auditor agent node and finding filters."""

from repopilot.agents.auditor import (
    clean_findings,
    deduplicate_findings,
    filter_confirmed,
    require_evidence,
    run_auditor,
)
from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Finding
from repopilot.config import Settings


def test_run_auditor_passes_analysis_context_and_returns_audit() -> None:
    analysis = Analysis(summary="math lib", languages=["Python"])
    expected = Audit(
        findings=[
            Finding(
                id="F-1",
                kind="bug",
                path="m.py",
                evidence="def add(a, b): return a - b",
                confirmed=True,
            )
        ]
    )
    fake = FakeModelClient({"auditor": expected})
    settings = Settings(_env_file=None)

    audit = run_auditor(
        {"files": {"m.py": "def add(a, b): return a - b"}},
        analysis,
        client=fake,
        settings=settings,
    )
    assert audit == expected
    assert '"analysis":' in fake.calls[0].user_input


def test_require_evidence_drops_findings_without_path_or_evidence() -> None:
    valid = Finding(id="1", kind="bug", path="a.py", evidence="x / 0", confirmed=True)
    no_evidence = Finding(id="2", kind="bug", path="a.py", evidence="   ", confirmed=True)
    no_path = Finding(id="3", kind="bug", path="", evidence="line 10", confirmed=True)
    assert require_evidence([valid, no_evidence, no_path]) == [valid]


def test_filter_confirmed_drops_unconfirmed_findings() -> None:
    confirmed = Finding(id="1", kind="bug", path="a.py", evidence="x / 0", confirmed=True)
    speculative = Finding(id="2", kind="bug", path="a.py", evidence="maybe slow", confirmed=False)
    assert filter_confirmed([confirmed, speculative]) == [confirmed]


def test_deduplicate_findings_keeps_first_unique_entry() -> None:
    first = Finding(id="1", kind="bug", path="a.py", evidence="return  a - b", confirmed=True)
    dup = Finding(id="2", kind="bug", path="a.py", evidence="return a - b", confirmed=True)
    other = Finding(id="3", kind="security", path="a.py", evidence="return a - b", confirmed=True)
    assert deduplicate_findings([first, dup, other]) == [first, other]
    assert clean_findings([first, dup]) == [first]
