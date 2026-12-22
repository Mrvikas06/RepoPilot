"""Tests for the defect benchmark scoring script."""

from pathlib import Path

from benchmarks.score import score_benchmarks


def test_score_benchmarks_detects_all_three_baseline_defects() -> None:
    root = Path(__file__).resolve().parent.parent
    manifest = root / "benchmarks" / "repos" / "manifest.json"
    summary = score_benchmarks(manifest, root)

    assert summary["total"] == 3
    assert summary["failing_baseline"] == 3
    assert summary["passing_baseline"] == 0
    ids = [r["id"] for r in summary["results"]]
    assert ids == ["off_by_one", "null_guard", "sql_injection"]
