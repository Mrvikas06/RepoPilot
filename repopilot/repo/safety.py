"""Path safety, Git folder protection, and secret file filtering."""

from pathlib import Path, PurePosixPath

from repopilot.errors import RepositoryAccessError

SECRET_PATTERNS: tuple[str, ...] = (
    ".env",
    ".pem",
    ".key",
    "id_rsa",
    "id_ed25519",
    "credentials",
    ".npmrc",
    ".pypirc",
    ".netrc",
)


def is_secret_path(rel: str) -> bool:
    """Return True if a file path matches a secret filename pattern."""
    name = PurePosixPath(rel.replace("\\", "/")).name.lower()
    return any(pattern in name for pattern in SECRET_PATTERNS)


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


def is_git_internal_path(ws: str | Path, rel: str) -> bool:
    """Return True if `rel` targets `.git` or any nested `.git` directory."""
    root = Path(ws).resolve()
    candidate = resolve_safe_path(root, rel)
    parts = candidate.relative_to(root).parts
    return ".git" in parts


def ensure_writable_path(ws: str | Path, rel: str) -> Path:
    """Resolve a writable path inside `ws`, blocking any `.git` directory writes."""
    candidate = resolve_safe_path(ws, rel)
    if is_git_internal_path(ws, rel):
        raise RepositoryAccessError(f"Blocked .git write: {rel}")
    return candidate
