"""Repository language, framework, and dependency inspection."""

import json
import re
import tomllib
from collections.abc import Iterable, Mapping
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


def _extract_package_name(requirement: str) -> str | None:
    cleaned = requirement.split("#", 1)[0].split(";", 1)[0].strip()
    if not cleaned or cleaned.startswith(("-", "--")):
        return None
    match = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", cleaned)
    return match.group(1).lower() if match else None


def parse_python_dependencies(files: Mapping[str, str]) -> list[str]:
    """Extract sorted Python package names from requirements files and pyproject.toml."""
    deps: set[str] = set()
    for rel, content in files.items():
        name = PurePosixPath(rel.replace("\\", "/")).name.lower()
        if name.startswith("requirements") and name.endswith(".txt"):
            for line in content.splitlines():
                pkg = _extract_package_name(line)
                if pkg:
                    deps.add(pkg)
        elif name == "pyproject.toml":
            try:
                data = tomllib.loads(content)
            except tomllib.TOMLDecodeError:
                continue
            project = data.get("project")
            if isinstance(project, dict):
                raw_deps = project.get("dependencies", [])
                if isinstance(raw_deps, list):
                    for item in raw_deps:
                        if isinstance(item, str):
                            pkg = _extract_package_name(item)
                            if pkg:
                                deps.add(pkg)
    return sorted(deps)


def parse_node_dependencies(files: Mapping[str, str]) -> list[str]:
    """Extract sorted Node package names from package.json files."""
    deps: set[str] = set()
    for rel, content in files.items():
        name = PurePosixPath(rel.replace("\\", "/")).name.lower()
        if name != "package.json":
            continue
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        for section in ("dependencies", "devDependencies"):
            block = data.get(section)
            if isinstance(block, dict):
                for pkg_name in block:
                    if isinstance(pkg_name, str) and pkg_name.strip():
                        deps.add(pkg_name.strip())
    return sorted(deps)
