"""Tests for repository language, framework, and dependency detection."""

from repopilot.repo.inspector import detect_languages


def test_detect_languages_maps_extensions_and_sorts() -> None:
    paths = ["src/app.py", "web/page.tsx", "web/util.ts", "README.md", "db/init.sql"]
    assert detect_languages(paths) == ["Python", "SQL", "TypeScript"]
