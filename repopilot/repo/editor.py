"""Safe file edit application and unified diff generation."""

from collections.abc import Sequence
from pathlib import Path

from repopilot.agents.schemas import Edit
from repopilot.errors import RepositoryAccessError
from repopilot.repo.safety import ensure_writable_path, is_secret_path


def _normalize_rel(rel: str) -> str:
    return rel.replace("\\", "/").strip()


def apply_edits(ws: str | Path, edits: Sequence[Edit]) -> list[str]:
    """Apply `edits` inside `ws` after validating path safety and secret rules."""
    applied: list[str] = []
    for edit in edits:
        rel = _normalize_rel(edit.path)
        if is_secret_path(rel):
            raise RepositoryAccessError(f"Blocked secret file edit: {rel}")
        target = ensure_writable_path(ws, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(edit.content, encoding="utf-8")
        applied.append(rel)
    return applied
