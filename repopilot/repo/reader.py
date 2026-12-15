"""Safe repository file reading with secret, binary, and size controls."""

from dataclasses import dataclass, field
from pathlib import Path

from repopilot.errors import RepositoryAccessError
from repopilot.repo.git_ops import list_tracked_files
from repopilot.repo.safety import is_git_internal_path, is_secret_path, resolve_safe_path

DEFAULT_MAX_CHARS = 200_000
DEFAULT_MAX_FILE_BYTES = 100_000


@dataclass(frozen=True)
class RepoReadResult:
    """Result of reading tracked repository files safely."""

    files: dict[str, str] = field(default_factory=dict)
    not_shown: list[str] = field(default_factory=list)


def is_binary_bytes(data: bytes) -> bool:
    """Return True if raw file bytes appear binary or non-UTF-8."""
    if b"\x00" in data:
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def read_repository_files(
    ws: str | Path,
    only: list[str] | None = None,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> RepoReadResult:
    """Read tracked text files in `ws`, skipping secrets, `.git`, binaries, and oversized files."""
    candidates = only if only is not None else list_tracked_files(ws)
    files: dict[str, str] = {}
    not_shown: list[str] = []
    used_chars = 0

    for rel in candidates:
        if is_secret_path(rel):
            not_shown.append(rel)
            continue
        try:
            if is_git_internal_path(ws, rel):
                not_shown.append(rel)
                continue
            path = resolve_safe_path(ws, rel)
            if path.stat().st_size > max_file_bytes:
                not_shown.append(rel)
                continue
            raw = path.read_bytes()
        except (RepositoryAccessError, OSError):
            not_shown.append(rel)
            continue

        if is_binary_bytes(raw):
            not_shown.append(rel)
            continue

        text = raw.decode("utf-8")
        if used_chars + len(text) > max_chars:
            not_shown.append(rel)
            continue

        files[rel] = text
        used_chars += len(text)

    return RepoReadResult(files=files, not_shown=not_shown)
