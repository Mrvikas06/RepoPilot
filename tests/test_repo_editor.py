"""Tests for safe file editing and unified diff generation."""

from pathlib import Path

import pytest

from repopilot.agents.schemas import Edit
from repopilot.errors import RepositoryAccessError
from repopilot.repo.editor import apply_edits, is_test_file_path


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


def test_is_test_file_path_recognizes_test_conventions(tmp_path: Path) -> None:
    assert is_test_file_path("tests/test_math.py") is True
    assert is_test_file_path("test_regression.py") is True
    assert is_test_file_path("web/Button.test.tsx") is True
    assert is_test_file_path("src/app.py") is False

    applied = apply_edits(
        tmp_path,
        [
            Edit(
                path="tests/test_regression.py",
                content="def test_ok(): assert True\n",
                delete=False,
            )
        ],
        shown_files={"src/app.py"},
    )
    assert applied == ["tests/test_regression.py"]
    assert (tmp_path / "tests" / "test_regression.py").exists()


def test_apply_edits_rejects_unrelated_file_but_allows_new_test_file(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("a = 1\n", encoding="utf-8")
    (tmp_path / "other.py").write_text("b = 2\n", encoding="utf-8")

    with pytest.raises(RepositoryAccessError):
        apply_edits(
            tmp_path,
            [Edit(path="other.py", content="b = 99\n", delete=False)],
            shown_files={"m.py", "other.py"},
            allowed_files={"m.py"},
        )

    with pytest.raises(RepositoryAccessError):
        apply_edits(
            tmp_path,
            [Edit(path="new_module.py", content="x = 1\n", delete=False)],
            shown_files={"m.py"},
            allowed_files={"m.py"},
        )

    applied = apply_edits(
        tmp_path,
        [Edit(path="tests/test_m.py", content="def test_m(): pass\n", delete=False)],
        shown_files={"m.py"},
        allowed_files={"m.py"},
    )
    assert applied == ["tests/test_m.py"]


def test_apply_edits_supports_safe_deletion_and_blocks_missing(tmp_path: Path) -> None:
    target = tmp_path / "dead.py"
    target.write_text("unused = 1\n", encoding="utf-8")

    applied = apply_edits(
        tmp_path,
        [Edit(path="dead.py", content="", delete=True)],
        shown_files={"dead.py"},
        allowed_files={"dead.py"},
    )
    assert applied == ["dead.py"]
    assert not target.exists()

    with pytest.raises(RepositoryAccessError):
        apply_edits(tmp_path, [Edit(path="missing.py", content="", delete=True)])
