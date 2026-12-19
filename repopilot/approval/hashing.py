"""Deterministic content hashing for Git trees, commit plans, and reports."""

import hashlib
import json
from pathlib import Path
from typing import Any

from repopilot.repo.git_ops import run_git


def hash_git_tree(ws: str | Path) -> str:
    """Stage working-tree changes and return the Git tree object hash without committing."""
    run_git(ws, "add", "-A")
    return run_git(ws, "write-tree")


def canonical_digest(obj: Any) -> str:
    """Return a deterministic SHA-256 hex digest of a JSON-serializable object."""
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
