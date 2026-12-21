"""Tests for SQLAlchemy ORM persistence models."""

from sqlalchemy.orm import Session

from repopilot.db import Base, create_db_engine, create_session_factory
from repopilot.models.entities import User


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
