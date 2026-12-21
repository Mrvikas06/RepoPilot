"""Tests for SQLAlchemy ORM persistence models."""

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from repopilot.db import Base, create_db_engine, create_session_factory
from repopilot.models.entities import (
    ApprovalRecord,
    AuditEventRecord,
    ExecutionRun,
    FindingRecord,
    Repository,
    User,
)


def _memory_session() -> Session:
    engine = create_db_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    return create_session_factory(engine)()


def test_user_model_persists_github_identity() -> None:
    with _memory_session() as session:
        user = User(github_id=101, username="mrvikas06", avatar_url="https://example.com/a.png")
        session.add(user)
        session.commit()
        session.refresh(user)

        assert user.id is not None
        assert user.username == "mrvikas06"
        assert user.created_at is not None


def test_repository_model_links_to_owner() -> None:
    with _memory_session() as session:
        user = User(github_id=102, username="owner1")
        session.add(user)
        session.flush()

        repo = Repository(
            owner_id=user.id,
            installation_id=55,
            full_name="owner1/demo",
            default_branch="main",
        )
        session.add(repo)
        session.commit()
        session.refresh(repo)

        assert repo.owner_id == user.id
        assert repo.full_name == "owner1/demo"


def test_execution_run_model_defaults_and_relationships() -> None:
    with _memory_session() as session:
        user = User(github_id=103, username="runner1")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="runner1/app")
        session.add(repo)
        session.flush()

        run = ExecutionRun(user_id=user.id, repository_id=repo.id)
        session.add(run)
        session.commit()
        session.refresh(run)

        assert len(run.id) == 32
        assert run.status == "QUEUED"
        assert run.user.username == "runner1"
        assert run.repository.full_name == "runner1/app"


def test_finding_record_persists_with_run() -> None:
    with _memory_session() as session:
        user = User(github_id=104, username="fuser")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="fuser/repo")
        session.add(repo)
        session.flush()
        run = ExecutionRun(user_id=user.id, repository_id=repo.id)
        session.add(run)
        session.flush()

        finding = FindingRecord(
            run_id=run.id,
            finding_key="BUG-1",
            kind="bug",
            path="m.py",
            evidence="a - b",
            confirmed=True,
        )
        session.add(finding)
        session.commit()
        assert finding.id is not None
        assert finding.confirmed is True


def test_approval_record_enforces_unique_run_request_id() -> None:
    with _memory_session() as session:
        user = User(github_id=105, username="auser")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="auser/repo")
        session.add(repo)
        session.flush()
        run = ExecutionRun(user_id=user.id, repository_id=repo.id)
        session.add(run)
        session.flush()

        rec1 = ApprovalRecord(
            run_id=run.id,
            user_id=user.id,
            action="approve",
            request_id="req-1",
            tree_hash="a" * 40,
        )
        session.add(rec1)
        session.commit()

        rec2 = ApprovalRecord(
            run_id=run.id,
            user_id=user.id,
            action="approve",
            request_id="req-1",
            tree_hash="a" * 40,
        )
        session.add(rec2)
        with pytest.raises(IntegrityError):
            session.commit()


def test_audit_event_record_persists_events() -> None:
    with _memory_session() as session:
        user = User(github_id=106, username="auditor1")
        session.add(user)
        session.flush()
        repo = Repository(owner_id=user.id, installation_id=1, full_name="auditor1/repo")
        session.add(repo)
        session.flush()
        run = ExecutionRun(user_id=user.id, repository_id=repo.id)
        session.add(run)
        session.flush()

        ev = AuditEventRecord(
            run_id=run.id,
            user_id=user.id,
            event_type="APPROVED",
            tree_hash="b" * 40,
            detail="Approved via API",
        )
        session.add(ev)
        session.commit()
        assert ev.id is not None
        assert ev.event_type == "APPROVED"
