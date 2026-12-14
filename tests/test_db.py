"""Tests for database engine and session helpers."""

import pytest

from repopilot.db import check_db_connection, create_db_engine, create_session_factory
from repopilot.errors import DatabaseError


def test_check_db_connection_succeeds_on_valid_engine():
    engine = create_db_engine("sqlite+pysqlite:///:memory:")
    try:
        check_db_connection(engine)
        session_factory = create_session_factory(engine)
        with session_factory() as session:
            assert session.bind is engine
    finally:
        engine.dispose()


def test_check_db_connection_raises_database_error_on_failure():
    engine = create_db_engine("postgresql+psycopg://invalid:invalid@127.0.0.1:1/missing")
    try:
        with pytest.raises(DatabaseError):
            check_db_connection(engine)
    finally:
        engine.dispose()
