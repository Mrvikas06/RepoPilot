"""End-to-end HTTP + DB + LangGraph restart-survival test."""

import subprocess
from pathlib import Path

from fastapi.testclient import TestClient
from langgraph.types import Command

from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis, Audit, Edit, Finding, Patch, Plan, Review, Task
from repopilot.app import create_app
from repopilot.auth import create_session_token
from repopilot.config import Settings
from repopilot.db import Base, create_session_factory
from repopilot.graph.checkpointer import SQLAlchemyCheckpointSaver
from repopilot.graph.pipeline import build_approval_graph
from repopilot.models.entities import Repository, User
from repopilot.repo.git_ops import run_git
from repopilot.worker import RunWorker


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


def _fake_client() -> FakeModelClient:
    return FakeModelClient(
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


def test_http_run_resumes_and_commits_after_full_app_restart(tmp_path: Path) -> None:
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    _init_repo(repo_dir)
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'restart.db').as_posix()}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=db_url,
        session_secret="test-secret",
    )

    # Instance 1: create run, execute via worker until approval interrupt
    app1 = create_app(settings)
    Base.metadata.create_all(app1.state.engine)
    cp1 = SQLAlchemyCheckpointSaver(app1.state.engine)
    graph1 = build_approval_graph(
        client=_fake_client(),
        settings=settings,
        checkpointer=cp1,
        command_runner=_pass_runner,
    )
    worker1 = RunWorker(
        app1.state.session_factory,
        lambda rid, payload: graph1.invoke(payload, {"configurable": {"thread_id": rid}}),
    )
    app1.state.worker = worker1

    with create_session_factory(app1.state.engine)() as session:
        user = User(github_id=9, username="vikas")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="vikas/demo")
        session.add(repo)
        session.commit()
        user_id, repo_id = user.id, repo.id

    headers = {"Authorization": f"Bearer {create_session_token(user_id, 'test-secret')}"}
    client1 = TestClient(app1)
    run_id = client1.post(
        "/runs",
        json={"repository_id": repo_id, "workspace": str(repo_dir), "checks": {"tests": "pytest"}},
        headers=headers,
    ).json()["id"]
    assert worker1.process_one() is True
    assert client1.get(f"/runs/{run_id}", headers=headers).json()["status"] == "AWAITING_APPROVAL"
    app1.state.engine.dispose()

    # Instance 2: brand-new app, DB engine, and SQLAlchemyCheckpointSaver
    app2 = create_app(settings)
    cp2 = SQLAlchemyCheckpointSaver(app2.state.engine)
    graph2 = build_approval_graph(
        client=_fake_client(),
        settings=settings,
        checkpointer=cp2,
        command_runner=_pass_runner,
    )
    app2.state.resume_handler = lambda rid, decision: graph2.invoke(
        Command(resume=decision), {"configurable": {"thread_id": rid}}
    )

    client2 = TestClient(app2)
    pkg = client2.get(f"/runs/{run_id}/review", headers=headers).json()
    approved = client2.post(
        f"/runs/{run_id}/approve",
        json={
            "base": pkg["base"],
            "tree": pkg["tree"],
            "plan_hash": pkg["plan_hash"],
            "report_hash": pkg["report_hash"],
            "request_id": "approve-after-restart",
        },
        headers=headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "COMPLETED"
    assert run_git(repo_dir, "rev-list", "--count", "--all") == "2"
    app2.state.engine.dispose()
