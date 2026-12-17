"""Tests for safe file editing and unified diff generation."""

from pathlib import Path

import pytest

from repopilot.agents.schemas import Edit
from repopilot.errors import RepositoryAccessError
from repopilot.repo.editor import apply_edits


def test_apply_edits_writes_safe_file(tmp_path: Path) -> None:
    applied = apply_edits(tmp_path, [Edit(path="src/app.py", content="x = 1\n", delete=False)])
    assert applied == ["src/app.py"]
    assert (tmp_path / "src" / "app.py").read_text(encoding="utf-8") == "x = 1\n"


def test_apply_edits_blocks_unsafe_and_secret_paths(tmp_path: Path) -> None:
    for bad in ("../evil.py", ".git/config", ".env"):
        with pytest.raises(RepositoryAccessError):
            apply_edits(tmp_path, [Edit(path=bad, content="x", delete=False)])


def test_apply_edits_rejects_unseen_existing_file(tmp_path: Path) -> None:
    (tmp_path / "hidden.py").write_text("secret_logic = 1\n", encoding="utf-8")
    with pytest.raises(RepositoryAccessError):
        apply_edits(
            tmp_path,
            [Edit(path="hidden.py", content="overwrite\n", delete=False)],
            shown_files={"visible.py"},
        )
    assert (tmp_path / "hidden.py").read_text(encoding="utf-8") == "secret_logic = 1\n"
