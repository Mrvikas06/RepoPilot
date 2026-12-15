"""Tests for safe repository file reading."""

import subprocess
from pathlib import Path

from repopilot.repo.reader import is_binary_bytes, read_repository_files


def _commit_files(root: Path, files: dict[str, bytes]) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)


def test_is_binary_bytes_detects_null_and_invalid_utf8() -> None:
    assert is_binary_bytes(b"print('ok')\n") is False
    assert is_binary_bytes(b"\x89PNG\r\n\x1a\n\x00") is True
    assert is_binary_bytes(b"\xff\xfe\xfd") is True


def test_read_repository_files_skips_binary_files(tmp_path: Path) -> None:
    _commit_files(
        tmp_path,
        {
            "app.py": b"def ok():\n    return True\n",
            "logo.png": b"\x89PNG\r\n\x1a\n\x00\x01",
        },
    )
    result = read_repository_files(tmp_path)
    assert list(result.files) == ["app.py"]
    assert "logo.png" in result.not_shown


def test_read_repository_files_caps_total_and_file_size(tmp_path: Path) -> None:
    _commit_files(
        tmp_path,
        {
            "a.py": b"x" * 10,
            "b.py": b"y" * 15,
            "huge.py": b"z" * 50,
        },
    )
    result = read_repository_files(tmp_path, max_chars=20, max_file_bytes=30)
    assert list(result.files) == ["a.py"]
    assert set(result.not_shown) == {"b.py", "huge.py"}


def test_read_repository_files_reports_skip_reasons(tmp_path: Path) -> None:
    _commit_files(
        tmp_path,
        {
            ".env": b"SECRET=1\n",
            "app.py": b"print('ok')\n",
            "bin.dat": b"\x00\x01",
            "big.txt": b"x" * 100,
        },
    )
    result = read_repository_files(tmp_path, max_file_bytes=50)
    reasons = {item.path: item.reason for item in result.skipped}
    assert reasons == {
        ".env": "secret",
        "bin.dat": "binary",
        "big.txt": "file_too_large",
    }


def test_read_repository_files_never_exposes_secret_contents(tmp_path: Path) -> None:
    _commit_files(
        tmp_path,
        {
            ".env": b"API_KEY=supersecret",
            ".env.local": b"DB_PASS=secret",
            ".npmrc": b"//registry.npmjs.org/:_authToken=secret",
            "keys/private.key": b"PRIVATE KEY",
            "certs/ca.pem": b"CERTIFICATE",
            "credentials.json": b'{"token": "secret"}',
            "src/main.py": b"print('safe')\n",
        },
    )
    result = read_repository_files(tmp_path)
    assert result.files == {"src/main.py": "print('safe')\n"}
    assert all(item.reason == "secret" for item in result.skipped)
    assert len(result.skipped) == 6
