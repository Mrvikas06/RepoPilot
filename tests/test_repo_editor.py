"""Tests for safe file editing and unified diff generation."""

import subprocess
from pathlib import Path

import pytest

from repopilot.agents.schemas import Edit
from repopilot.errors import RepositoryAccessError
from repopilot.repo.editor import apply_edits, generate_unified_diff, is_test_file_path
from repopilot.repo.git_ops import get_base_commit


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


def test_generate_unified_diff_outputs_patch(tmp_path: Path) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True)
    (tmp_path / "m.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "init"], check=True)
    base = get_base_commit(tmp_path)

    apply_edits(
        tmp_path,
        [Edit(path="m.py", content="def add(a, b):\n    return a + b\n", delete=False)],
        shown_files={"m.py"},
        allowed_files={"m.py"},
    )
    diff = generate_unified_diff(tmp_path, base)
    assert "--- a/m.py" in diff
    assert "+++ b/m.py" in diff
    assert "-    return a - b" in diff
    assert "+    return a + b" in diff


@pytest.mark.parametrize(
    "unsafe_path",
    [
        r"..\escape.py",
        "C:/Windows/win.ini",
        "sub/.git/hooks/post-commit",
        "config/.env.production",
        "certs/key.pem",
        "keys/id_ed25519",
    ],
)
def test_edit_path_safety_blocks_traversal_git_and_secrets(
    tmp_path: Path, unsafe_path: str
) -> None:
    with pytest.raises(RepositoryAccessError):
        apply_edits(tmp_path, [Edit(path=unsafe_path, content="x", delete=False)])


def test_unseen_file_rejection_covers_deletes_and_existing_tests(tmp_path: Path) -> None:
    (tmp_path / "secret_logic.py").write_text("keep = True\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_existing.py").write_text("def test_x(): pass\n", encoding="utf-8")

    with pytest.raises(RepositoryAccessError):
        apply_edits(
            tmp_path,
            [Edit(path="secret_logic.py", content="", delete=True)],
            shown_files=set(),
        )
    assert (tmp_path / "secret_logic.py").exists()

    with pytest.raises(RepositoryAccessError):
        apply_edits(
            tmp_path,
            [
                Edit(
                    path="tests/test_existing.py",
                    content="def test_x(): assert False\n",
                    delete=False,
                )
            ],
            shown_files={"app.py"},
            allowed_files={"app.py"},
        )


def test_diff_generation_includes_modify_add_and_delete(tmp_path: Path) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True)
    (tmp_path / "m.py").write_text("def add(a, b): return a - b\n", encoding="utf-8")
    (tmp_path / "dead.py").write_text("def _unused(): pass\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "init"], check=True)
    base = get_base_commit(tmp_path)

    apply_edits(
        tmp_path,
        [
            Edit(path="m.py", content="def add(a, b): return a + b\n", delete=False),
            Edit(path="dead.py", content="", delete=True),
            Edit(path="tests/test_m.py", content="def test_add(): pass\n", delete=False),
        ],
        shown_files={"m.py", "dead.py"},
        allowed_files={"m.py", "dead.py"},
    )
    diff = generate_unified_diff(tmp_path, base)
    assert "diff --git a/m.py b/m.py" in diff
    assert "deleted file mode" in diff
    assert "+++ b/tests/test_m.py" in diff
