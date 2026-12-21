"""Tests for SQLAlchemy ORM persistence models."""

from sqlalchemy.orm import Session

from repopilot.db import Base, create_db_engine, create_session_factory
from repopilot.models.entities import Repository, User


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
