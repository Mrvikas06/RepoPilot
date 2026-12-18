"""Tests for bounded repair loop and verification/review gating."""

import subprocess
from pathlib import Path

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import (
    Analysis,
    Audit,
    Edit,
    Finding,
    Issue,
    Patch,
    Plan,
    Review,
    Task,
)
from repopilot.config import Settings
from repopilot.graph.pipeline import build_verification_graph


def _init_repo(root: Path, files: dict[str, str]) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)


def test_bounded_repair_loop_recovers_on_second_attempt(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})

    engineer_calls = 0

    def engineer_fn(_payload: str) -> Patch:
        nonlocal engineer_calls
        engineer_calls += 1
        code = (
            "def add(a, b): return a * b\n"
            if engineer_calls == 1
            else "def add(a, b): return a + b\n"
        )
        return Patch(edits=[Edit(path="m.py", content=code, delete=False)], notes="fix")

    def reviewer_fn(_payload: str) -> Review:
        if engineer_calls == 1:
            return Review(
                verdict="REJECTED",
                issues=[Issue(severity="high", path="m.py", problem="wrong op", fix="use +")],
            )
        return Review(verdict="APPROVED", issues=[])

    def runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        src = (cwd / "m.py").read_text(encoding="utf-8")
        ok = "a + b" in src
        return subprocess.CompletedProcess(
            cmd, 0 if ok else 1, stdout="ok" if ok else "fail", stderr=""
        )

    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="math", languages=["Python"], important_files=["m.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="m.py", evidence="a - b", confirmed=True)
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Fix add",
                        files=["m.py"],
                        acceptance="add(1, 2) == 3",
                        commit_message="Fix addition bug",
                    )
                ]
            ),
            "engineer": engineer_fn,
            "reviewer": reviewer_fn,
        }
    )

    app = build_verification_graph(
        client=fake,
        settings=Settings(_env_file=None),
        command_runner=runner,
        max_attempts=3,
    )
    out = app.invoke(
        {"run_id": "rep-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        {"configurable": {"thread_id": "rep-1"}},
    )
    assert out["status"] == "AWAITING_APPROVAL"
    assert out["attempts"] == 2


def test_failed_secret_gate_blocks_approval(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "TOKEN = 'placeholder'\n"})

    def pass_runner(
        cmd: list[str], cwd: Path, timeout: float
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    leaked = "TOKEN = 'sk-1234567890abcdefghijklmnop'\n"
    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="app", languages=["Python"], important_files=["m.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="m.py", evidence="placeholder", confirmed=True)
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Update token",
                        files=["m.py"],
                        acceptance="ok",
                        commit_message="Update token config",
                    )
                ]
            ),
            "engineer": Patch(
                edits=[Edit(path="m.py", content=leaked, delete=False)],
                notes="updated",
            ),
            "reviewer": Review(verdict="APPROVED", issues=[]),
        }
    )

    app = build_verification_graph(
        client=fake,
        settings=Settings(_env_file=None),
        command_runner=pass_runner,
        max_attempts=1,
    )
    out = app.invoke(
        {"run_id": "gate-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        {"configurable": {"thread_id": "gate-1"}},
    )
    assert out["status"] == "FAILED"
    assert out["results"]["secret_scan"]["status"] == "failed"


def test_missing_checks_blocks_approval(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})
    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="math", languages=["Python"], important_files=["m.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="m.py", evidence="a - b", confirmed=True)
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Fix add",
                        files=["m.py"],
                        acceptance="add(1,2)==3",
                        commit_message="Fix addition bug",
                    )
                ]
            ),
            "engineer": Patch(
                edits=[Edit(path="m.py", content="def add(a, b): return a + b\n", delete=False)],
                notes="fixed",
            ),
            "reviewer": Review(verdict="APPROVED", issues=[]),
        }
    )
    app = build_verification_graph(
        client=fake,
        settings=Settings(_env_file=None),
        max_attempts=1,
    )
    out = app.invoke(
        {"run_id": "missing-1", "repo": "demo", "ws": str(tmp_path), "checks": {}},
        {"configurable": {"thread_id": "missing-1"}},
    )
    assert out["status"] == "FAILED"


def test_repair_attempt_limit_stops_after_max_attempts(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})

    def always_fail(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="still failing")

    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="math", languages=["Python"], important_files=["m.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="m.py", evidence="a - b", confirmed=True)
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Fix add",
                        files=["m.py"],
                        acceptance="add(1,2)==3",
                        commit_message="Fix addition bug",
                    )
                ]
            ),
            "engineer": Patch(
                edits=[Edit(path="m.py", content="def add(a, b): return a * b\n", delete=False)],
                notes="broken attempt",
            ),
            "reviewer": Review(verdict="APPROVED", issues=[]),
        }
    )

    app = build_verification_graph(
        client=fake,
        settings=Settings(_env_file=None),
        command_runner=always_fail,
        max_attempts=3,
    )
    out = app.invoke(
        {"run_id": "limit-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        {"configurable": {"thread_id": "limit-1"}},
    )
    assert out["status"] == "FAILED"
    assert out["attempts"] == 3


def test_repair_loop_can_update_newly_created_test_file(tmp_path: Path) -> None:
    _init_repo(tmp_path, {"m.py": "def add(a, b): return a - b\n"})
    attempts = 0

    def engineer_fn(_payload: str) -> Patch:
        nonlocal attempts
        attempts += 1
        test_body = (
            "def test_add(): assert False\n"
            if attempts == 1
            else "def test_add(): assert True\n"
        )
        return Patch(
            edits=[
                Edit(path="m.py", content="def add(a, b): return a + b\n", delete=False),
                Edit(path="tests/test_m.py", content=test_body, delete=False),
            ],
            notes="fix and test",
        )

    def runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
        test_src = (cwd / "tests" / "test_m.py").read_text(encoding="utf-8")
        ok = "assert True" in test_src
        return subprocess.CompletedProcess(cmd, 0 if ok else 1, stdout="", stderr="")

    fake = FakeModelClient(
        {
            "analyst": Analysis(summary="math", languages=["Python"], important_files=["m.py"]),
            "auditor": Audit(
                findings=[
                    Finding(id="1", kind="bug", path="m.py", evidence="a - b", confirmed=True)
                ]
            ),
            "planner": Plan(
                tasks=[
                    Task(
                        id="T1",
                        instruction="Fix add",
                        files=["m.py"],
                        acceptance="add(1,2)==3",
                        commit_message="Fix addition bug",
                    )
                ]
            ),
            "engineer": engineer_fn,
            "reviewer": Review(verdict="APPROVED", issues=[]),
        }
    )

    app = build_verification_graph(
        client=fake,
        settings=Settings(_env_file=None),
        command_runner=runner,
        max_attempts=3,
    )
    out = app.invoke(
        {"run_id": "retest-1", "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        {"configurable": {"thread_id": "retest-1"}},
    )
    assert out["status"] == "AWAITING_APPROVAL"
    assert out["attempts"] == 2
