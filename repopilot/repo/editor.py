"""Safe file edit application and unified diff generation."""

from collections.abc import Collection, Sequence
from pathlib import Path, PurePosixPath

from repopilot.agents.schemas import Edit
from repopilot.errors import RepositoryAccessError
from repopilot.repo.git_ops import run_git
from repopilot.repo.safety import ensure_writable_path, is_secret_path


def _normalize_rel(rel: str) -> str:
    return rel.replace("\\", "/").strip()


def is_test_file_path(rel: str) -> bool:
    """Return True if `rel` follows standard Python or TypeScript/JS test file naming."""
    posix = PurePosixPath(_normalize_rel(rel))
    name = posix.name.lower()
    parts = [part.lower() for part in posix.parts]
    if "tests" in parts or "__tests__" in parts:
        return True
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or ".test." in name
        or ".spec." in name
    )


def apply_edits(
    ws: str | Path,
    edits: Sequence[Edit],
    *,
    shown_files: Collection[str] | None = None,
    allowed_files: Collection[str] | None = None,
) -> list[str]:
    """Apply `edits` inside `ws`, enforcing seen-file and task-scope boundaries."""
    shown = {_normalize_rel(p) for p in shown_files} if shown_files is not None else None
    allowed = {_normalize_rel(p) for p in allowed_files} if allowed_files is not None else None
    applied: list[str] = []
    for edit in edits:
        rel = _normalize_rel(edit.path)
        if is_secret_path(rel):
            raise RepositoryAccessError(f"Blocked secret file edit: {rel}")
        target = ensure_writable_path(ws, rel)
        if target.exists() and shown is not None and rel not in shown:
            raise RepositoryAccessError(f"Engineer never saw existing file: {rel}")
        if allowed is not None and rel not in allowed:
            if target.exists() or not is_test_file_path(rel):
                raise RepositoryAccessError(f"Edit outside planned task files: {rel}")
        if edit.delete:
            if not target.exists():
                raise RepositoryAccessError(f"Cannot delete missing file: {rel}")
            target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(edit.content, encoding="utf-8")
        applied.append(rel)
    return applied


def generate_unified_diff(ws: str | Path, base_commit: str) -> str:
    """Stage working-tree changes and return a unified diff against `base_commit`."""
    run_git(ws, "add", "-A")
    return run_git(ws, "diff", "--cached", "--no-renames", base_commit)


def list_changed_files(ws: str | Path, base_commit: str) -> list[str]:
    """Return paths changed relative to `base_commit` after staging."""
    run_git(ws, "add", "-A")
    raw = run_git(ws, "diff", "--cached", "--name-only", "--no-renames", base_commit)
    return [line for line in raw.splitlines() if line.strip()]
