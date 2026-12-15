"""Tests for repository language, framework, and dependency detection."""

from repopilot.repo.inspector import (
    detect_frameworks,
    detect_languages,
    parse_node_dependencies,
    parse_python_dependencies,
)


def test_detect_languages_maps_extensions_and_sorts() -> None:
    paths = ["src/app.py", "web/page.tsx", "web/util.ts", "README.md", "db/init.sql"]
    assert detect_languages(paths) == ["Python", "SQL", "TypeScript"]


def test_detect_frameworks_identifies_config_files() -> None:
    paths = ["pyproject.toml", "alembic.ini", "web/next.config.ts", "Dockerfile"]
    assert detect_frameworks(paths) == ["Alembic", "Docker", "Next.js", "Python Project"]


def test_parse_python_dependencies_reads_requirements_and_pyproject() -> None:
    files = {
        "requirements.txt": "# comment\nfastapi==0.168.0\nuvicorn[standard]>=0.50\n-r base.txt\n",
        "pyproject.toml": (
            '[project]\nname = "demo"\ndependencies = ["pydantic>=2.0", "SQLAlchemy"]\n'
        ),
    }
    assert parse_python_dependencies(files) == ["fastapi", "pydantic", "sqlalchemy", "uvicorn"]


def test_parse_node_dependencies_reads_package_json() -> None:
    files = {
        "web/package.json": (
            '{"dependencies": {"next": "15.0.0", "react": "19.0.0"}, '
            '"devDependencies": {"tailwindcss": "^4.0.0"}}'
        ),
        "broken/package.json": "{not valid json",
    }
    assert parse_node_dependencies(files) == ["next", "react", "tailwindcss"]


def test_language_and_dependency_edge_cases() -> None:
    assert detect_languages(["README.md", "Makefile", "SRC/MAIN.PY", "cmd/main.go"]) == [
        "Go",
        "Python",
    ]
    assert detect_frameworks(["unknown.cfg", "DOCKERFILE", "sub/tailwind.config.js"]) == [
        "Docker",
        "Tailwind CSS",
    ]
    assert parse_python_dependencies(
        {
            "requirements-dev.txt": 'pytest>=8.0; python_version >= "3.11" # test runner\n',
            "pyproject.toml": "not = [valid toml",
        }
    ) == ["pytest"]
