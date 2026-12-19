"""End-to-end approval enforcement tests for Day 6."""

import subprocess
from pathlib import Path

import pytest
from langgraph.types import Command

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Edit, Finding, Patch, Plan, Review, Task
from repopilot.approval.gate import ApprovalAuditLog
from repopilot.config import Settings
from repopilot.errors import ApprovalError
from repopilot.graph.pipeline import build_approval_graph
from repopilot.repo.git_ops import run_git


def _init_repo(root: Path) -> None:
    for args in (
        ["init", "-q"],
        ["config", "user.email", "test@repopilot.local"],
        ["config", "user.name", "Test User"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    (root / "m.py").write_text("def add(a, b): return a - b\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)


def _pass_runner(cmd: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")


def _start_paused_run(
    tmp_path: Path, run_id: str = "flow-1"
) -> tuple[object, dict[str, object], dict[str, object], ApprovalAuditLog]:
    _init_repo(tmp_path)
    audit_log = ApprovalAuditLog()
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
    app = build_approval_graph(
        client=fake,
        settings=Settings(_env_file=None),
        command_runner=_pass_runner,
        audit_log=audit_log,
    )
    cfg: dict[str, object] = {"configurable": {"thread_id": run_id}}
    out = app.invoke(
        {"run_id": run_id, "repo": "demo", "ws": str(tmp_path), "checks": {"tests": "pytest"}},
        cfg,
    )
    return app, cfg, out["__interrupt__"][0].value, audit_log


def test_commits_happen_only_after_explicit_approval(tmp_path: Path) -> None:
    app, cfg, pkg, audit_log = _start_paused_run(tmp_path, "pre-1")
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "1"

    out = app.invoke(  # type: ignore[attr-defined]
        Command(resume={**pkg, "action": "approve", "user": "vikas", "request_id": "req-1"}),
        cfg,
    )
    assert out["status"] == "COMPLETED"
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "2"
    assert [e.event_type for e in audit_log.events] == [
        "PACKAGE_CREATED",
        "APPROVED",
        "COMMITTED",
    ]


def test_stale_diff_or_workspace_tampering_blocks_commit(tmp_path: Path) -> None:
    app, cfg, pkg, _audit = _start_paused_run(tmp_path, "stale-1")
    (tmp_path / "tamper.py").write_text("evil = True\n", encoding="utf-8")

    with pytest.raises(ApprovalError, match="Workspace tree"):
        app.invoke(  # type: ignore[attr-defined]
            Command(resume={**pkg, "action": "approve", "user": "vikas"}),
            cfg,
        )
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "1"


def test_expired_approval_is_rejected_and_audited(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, cfg, pkg, audit_log = _start_paused_run(tmp_path, "exp-1")
    expired_at = float(pkg["expires"]) + 5.0  # type: ignore[arg-type]
    monkeypatch.setattr("repopilot.approval.gate.time.time", lambda: expired_at)

    with pytest.raises(ApprovalError, match="expired"):
        app.invoke(  # type: ignore[attr-defined]
            Command(resume={**pkg, "action": "approve", "user": "vikas"}),
            cfg,
        )
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "1"
    assert audit_log.events[-1].event_type == "APPROVAL_BLOCKED"


def test_duplicate_approval_request_id_is_rejected(tmp_path: Path) -> None:
    app, cfg, pkg, audit_log = _start_paused_run(tmp_path, "dup-1")
    out = app.invoke(  # type: ignore[attr-defined]
        Command(resume={**pkg, "action": "approve", "user": "vikas", "request_id": "req-dup"}),
        cfg,
    )
    assert out["status"] == "COMPLETED"
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "2"

    with pytest.raises(ApprovalError, match="Duplicate"):
        audit_log.claim_request("dup-1", "req-dup")


def test_rejection_leaves_repository_uncommitted_and_unbranched(tmp_path: Path) -> None:
    app, cfg, _pkg, audit_log = _start_paused_run(tmp_path, "rej-flow-1")
    out = app.invoke(  # type: ignore[attr-defined]
        Command(resume={"action": "reject", "user": "vikas"}),
        cfg,
    )
    assert out["status"] == "REJECTED"
    assert run_git(tmp_path, "rev-list", "--count", "--all") == "1"
    assert run_git(tmp_path, "branch", "--list", "repopilot/*") == ""
    assert audit_log.events[-1].event_type == "REJECTED"
