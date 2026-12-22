"""Tests for stale workspace directory cleanup."""

import os
import time
from pathlib import Path

from repopilot.repo.cleanup import cleanup_old_workspaces


def test_cleanup_old_workspaces_removes_only_stale_prefixed_dirs(tmp_path: Path) -> None:
    now = time.time()
    stale = tmp_path / "repopilot-old-1"
    fresh = tmp_path / "repopilot-new-2"
    unrelated = tmp_path / "other-project"
    for d in (stale, fresh, unrelated):
        d.mkdir()
        (d / "file.txt").write_text("data", encoding="utf-8")

    os.utime(stale, (now - 7200, now - 7200))
    os.utime(unrelated, (now - 7200, now - 7200))
    os.utime(fresh, (now - 60, now - 60))

    removed = cleanup_old_workspaces(tmp_path, max_age_seconds=3600, now=now)
    assert removed == [stale]
    assert not stale.exists()
    assert fresh.exists()
    assert unrelated.exists()


def test_cleanup_old_workspaces_handles_missing_root(tmp_path: Path) -> None:
    assert cleanup_old_workspaces(tmp_path / "does-not-exist") == []
