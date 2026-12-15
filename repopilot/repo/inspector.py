"""Repository language, framework, and dependency inspection."""

from collections.abc import Iterable
from pathlib import PurePosixPath

LANGUAGE_EXTENSIONS: dict[str, str] = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".rb": "Ruby",
    ".sql": "SQL",
    ".sh": "Shell",
}

FRAMEWORK_CONFIGS: dict[str, str] = {
    "pyproject.toml": "Python Project",
    "alembic.ini": "Alembic",
    "pytest.ini": "Pytest",
    "package.json": "Node.js",
    "tsconfig.json": "TypeScript",
    "next.config.js": "Next.js",
    "next.config.mjs": "Next.js",
    "next.config.ts": "Next.js",
    "tailwind.config.js": "Tailwind CSS",
    "tailwind.config.ts": "Tailwind CSS",
    "dockerfile": "Docker",
    "docker-compose.yml": "Docker Compose",
    "docker-compose.yaml": "Docker Compose",
}


def detect_languages(paths: Iterable[str]) -> list[str]:
    """Return sorted unique programming languages detected from file paths."""
    found: set[str] = set()
    for rel in paths:
        ext = PurePosixPath(rel.replace("\\", "/")).suffix.lower()
        if ext in LANGUAGE_EXTENSIONS:
            found.add(LANGUAGE_EXTENSIONS[ext])
    return sorted(found)


def detect_frameworks(paths: Iterable[str]) -> list[str]:
    """Return sorted unique framework or tooling names from config filenames."""
    found: set[str] = set()
    for rel in paths:
        name = PurePosixPath(rel.replace("\\", "/")).name.lower()
        if name in FRAMEWORK_CONFIGS:
            found.add(FRAMEWORK_CONFIGS[name])
    return sorted(found)
