"""Benchmark scoring script for RepoPilot defect repositories."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from repopilot.verify.runner import copy_workspace_for_checks


def run_benchmark_check(repo_dir: Path, check_command: str, timeout: float = 30.0) -> dict[str, Any]:
    """Run `check_command` on an isolated copy of `repo_dir` and return status."""
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="repopilot-bench-") as tmp:
        copy_dir = copy_workspace_for_checks(repo_dir, Path(tmp) / "work")
        parts = check_command.split()
        cmd = [sys.executable, "-m", "pytest", *parts[1:]] if parts[0] == "pytest" else parts
        proc = subprocess.run(
            cmd,
            cwd=copy_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    elapsed = round(time.monotonic() - started, 3)
    return {
        "status": "passed" if proc.returncode == 0 else "failed",
        "exit_code": proc.returncode,
        "duration_seconds": elapsed,
    }


def score_benchmarks(manifest_path: Path, root_dir: Path | None = None) -> dict[str, Any]:
    """Evaluate all defect benchmark repositories listed in `manifest_path`."""
    base_dir = root_dir or manifest_path.parent.parent.parent
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = []

    for entry in manifest.get("benchmarks", []):
        repo_path = base_dir / entry["path"]
        outcome = run_benchmark_check(repo_path, entry["check_command"])
        results.append(
            {
                "id": entry["id"],
                "category": entry["category"],
                "path": entry["path"],
                **outcome,
            }
        )

    failing = sum(1 for r in results if r["status"] == "failed")
    passing = sum(1 for r in results if r["status"] == "passed")
    return {
        "total": len(results),
        "failing_baseline": failing,
        "passing_baseline": passing,
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score RepoPilot defect benchmarks")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("benchmarks/repos/manifest.json"),
    )
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    summary = score_benchmarks(args.manifest.resolve(), Path.cwd())
    encoded = json.dumps(summary, indent=2)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8")
    else:
        print(encoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
