"""Tests for repository language, framework, and dependency detection."""

from repopilot.repo.inspector import detect_frameworks, detect_languages


def test_detect_languages_maps_extensions_and_sorts() -> None:
    paths = ["src/app.py", "web/page.tsx", "web/util.ts", "README.md", "db/init.sql"]
    assert detect_languages(paths) == ["Python", "SQL", "TypeScript"]


def test_detect_frameworks_identifies_config_files() -> None:
    paths = ["pyproject.toml", "alembic.ini", "web/next.config.ts", "Dockerfile"]
    assert detect_frameworks(paths) == ["Alembic", "Docker", "Next.js", "Python Project"]
