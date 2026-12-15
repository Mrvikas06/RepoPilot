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


def detect_languages(paths: Iterable[str]) -> list[str]:
    """Return sorted unique programming languages detected from file paths."""
    found: set[str] = set()
    for rel in paths:
        ext = PurePosixPath(rel.replace("\\", "/")).suffix.lower()
        if ext in LANGUAGE_EXTENSIONS:
            found.add(LANGUAGE_EXTENSIONS[ext])
    return sorted(found)
