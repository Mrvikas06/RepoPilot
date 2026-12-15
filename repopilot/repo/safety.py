"""Path safety, Git folder protection, and secret file filtering."""

from pathlib import Path, PurePosixPath

from repopilot.errors import RepositoryAccessError


def resolve_safe_path(ws: str | Path, rel: str) -> Path:
    """Resolve `rel` inside `ws`, blocking traversal and outside-root escapes."""
    if not rel or "\x00" in rel:
        raise RepositoryAccessError(f"Blocked invalid path: {rel!r}")
    normalized = rel.replace("\\", "/")
    if PurePosixPath(normalized).is_absolute() or (len(normalized) >= 2 and normalized[1] == ":"):
        raise RepositoryAccessError(f"Blocked absolute path: {rel}")

    root = Path(ws).resolve()
    candidate = (root / normalized).resolve()
    if not candidate.is_relative_to(root):
        raise RepositoryAccessError(f"Blocked path traversal: {rel}")
    return candidate
