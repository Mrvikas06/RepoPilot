"""Safe cleanup of stale temporary repository workspaces."""

from __future__ import annotations

import os
import shutil
import stat
import time
from collections.abc import Callable
from pathlib import Path


def _handle_remove_readonly(func: Callable[[str], None], path: str, _exc_info: object) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def cleanup_old_workspaces(
    root: Path,
    *,
    max_age_seconds: float = 86_400.0,
    now: float | None = None,
    prefix: str = "repopilot-",
) -> list[Path]:
    """Remove stale `prefix` directories inside `root` older than `max_age_seconds`."""
    if not root.exists() or not root.is_dir():
        return []

    current = now if now is not None else time.time()
    cutoff = current - max_age_seconds
    removed: list[Path] = []
    resolved_root = root.resolve()

    for entry in root.iterdir():
        if entry.is_symlink() or not entry.is_dir():
            continue
        if prefix and not entry.name.startswith(prefix):
            continue
        if entry.resolve().parent != resolved_root:
            continue
        mtime = entry.stat().st_mtime
        if mtime <= cutoff:
            shutil.rmtree(entry, onerror=_handle_remove_readonly)
            removed.append(entry)

    return removed
