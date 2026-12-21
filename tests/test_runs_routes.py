"""Tests for execution run HTTP routes."""

import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.auth import create_session_token
from repopilot.config import Settings
from repopilot.db import Base, create_session_factory
from repopilot.models.entities import ExecutionRun, Repository, User


def _setup_app(tmp_path: Path) -> tuple[TestClient, int, int]:
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'runs.db').as_posix()}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=db_url,
        session_secret="test-secret",
    )
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    with create_session_factory(app.state.engine)() as session:
        user = User(github_id=10, username="alice")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="alice/demo")
        session.add(repo)
        session.commit()
        user_id, repo_id = user.id, repo.id
    return TestClient(app), user_id, repo_id


def test_create_list_and_get_run_routes(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/runs",
        json={"repository_id": repo_id, "checks": {"tests": "pytest"}},
        headers=headers,
    )
    assert created.status_code == 201
    run_id = created.json()["id"]
    assert created.json()["status"] == "QUEUED"

    listed = client.get("/runs", headers=headers)
    assert listed.status_code == 200
    assert [r["id"] for r in listed.json()] == [run_id]

    detail = client.get(f"/runs/{run_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["findings"] == []


def test_stream_run_events_returns_sse_stream(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}

    run_id = client.post(
        "/runs",
        json={"repository_id": repo_id},
        headers=headers,
    ).json()["id"]

    resp = client.get(f"/runs/{run_id}/events", headers=headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    assert "event: RUN_CREATED" in resp.text
    assert "event: STATUS" in resp.text


def test_get_run_review_returns_persisted_package_or_409(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}

    run_id = client.post("/runs", json={"repository_id": repo_id}, headers=headers).json()["id"]
    assert client.get(f"/runs/{run_id}/review", headers=headers).status_code == 409

    with create_session_factory(client.app.state.engine)() as session:  # type: ignore[union-attr]
        run = session.get(ExecutionRun, run_id)
        assert run is not None
        run.status = "AWAITING_APPROVAL"
        run.package_json = json.dumps({"run_id": run_id, "tree": "b" * 40, "diff": "+fixed"})
        session.commit()

    review_resp = client.get(f"/runs/{run_id}/review", headers=headers)
    assert review_resp.status_code == 200
    assert review_resp.json()["diff"] == "+fixed"


def test_approve_run_validates_hashes_and_updates_status(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}
    run_id = client.post("/runs", json={"repository_id": repo_id}, headers=headers).json()["id"]

    pkg = {
        "run_id": run_id,
        "repo": "alice/demo",
        "base": "a" * 40,
        "tree": "b" * 40,
        "plan_hash": "p" * 64,
        "report_hash": "r" * 64,
        "expires": time.time() + 600,
        "diff": "+fixed",
    }
    with create_session_factory(client.app.state.engine)() as session:  # type: ignore[union-attr]
        run = session.get(ExecutionRun, run_id)
        assert run is not None
        run.status = "AWAITING_APPROVAL"
        run.package_json = json.dumps(pkg)
        session.commit()

    bad = client.post(
        f"/runs/{run_id}/approve",
        json={"base": "a" * 40, "tree": "wrong", "plan_hash": "p" * 64, "report_hash": "r" * 64},
        headers=headers,
    )
    assert bad.status_code == 409

    ok = client.post(
        f"/runs/{run_id}/approve",
        json={
            "base": "a" * 40,
            "tree": "b" * 40,
            "plan_hash": "p" * 64,
            "report_hash": "r" * 64,
            "request_id": "req-ok-1",
        },
        headers=headers,
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "APPROVED"


def test_request_changes_requires_feedback_and_sets_repair_status(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}
    run_id = client.post("/runs", json={"repository_id": repo_id}, headers=headers).json()["id"]

    empty = client.post(
        f"/runs/{run_id}/request-changes",
        json={"feedback": "   "},
        headers=headers,
    )
    assert empty.status_code == 422

    ok = client.post(
        f"/runs/{run_id}/request-changes",
        json={"feedback": "Add edge-case test", "request_id": "chg-1"},
        headers=headers,
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "REPAIR"


def test_reject_run_sets_rejected_status_and_audits(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}
    run_id = client.post("/runs", json={"repository_id": repo_id}, headers=headers).json()["id"]

    resp = client.post(
        f"/runs/{run_id}/reject",
        json={"reason": "Not needed", "request_id": "rej-1"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "REJECTED"

    events_resp = client.get(f"/runs/{run_id}/events", headers=headers)
    assert "event: REJECTED" in events_resp.text


def test_approve_run_is_idempotent_on_replayed_request_id(tmp_path: Path) -> None:
    client, user_id, repo_id = _setup_app(tmp_path)
    resume_calls = 0

    def fake_resume(_run_id: str, _decision: dict[str, object]) -> dict[str, str]:
        nonlocal resume_calls
        resume_calls += 1
        return {"status": "COMPLETED"}

    client.app.state.resume_handler = fake_resume  # type: ignore[union-attr]
    token = create_session_token(user_id, "test-secret")
    headers = {"Authorization": f"Bearer {token}"}
    run_id = client.post("/runs", json={"repository_id": repo_id}, headers=headers).json()["id"]

    pkg = {
        "run_id": run_id,
        "repo": "alice/demo",
        "base": "a" * 40,
        "tree": "b" * 40,
        "plan_hash": "p" * 64,
        "report_hash": "r" * 64,
        "expires": time.time() + 600,
        "diff": "+fixed",
    }
    with create_session_factory(client.app.state.engine)() as session:  # type: ignore[union-attr]
        run = session.get(ExecutionRun, run_id)
        assert run is not None
        run.status = "AWAITING_APPROVAL"
        run.package_json = json.dumps(pkg)
        session.commit()

    body = {
        "base": "a" * 40,
        "tree": "b" * 40,
        "plan_hash": "p" * 64,
        "report_hash": "r" * 64,
        "request_id": "idem-1",
    }
    first = client.post(f"/runs/{run_id}/approve", json=body, headers=headers)
    second = client.post(f"/runs/{run_id}/approve", json=body, headers=headers)

    assert first.status_code == 200
    assert first.json()["status"] == "COMPLETED"
    assert second.status_code == 200
    assert second.json()["idempotent_replay"] is True
    assert resume_calls == 1
