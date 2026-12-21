"""Tests for Alembic migration configuration and initial schema upgrade."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from repopilot.db import create_db_engine


def test_alembic_script_directory_loads() -> None:
    cfg = Config("alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    assert script.dir.endswith("migrations")
    assert script.get_heads() == ["0001_initial_schema"]


def test_alembic_upgrade_and_downgrade_initial_schema(tmp_path: Path) -> None:
    db_path = tmp_path / "test_mig.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")
    engine = create_db_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {
            "users",
            "repositories",
            "execution_runs",
            "findings",
            "approval_records",
            "audit_events",
        }.issubset(tables)
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine2 = create_db_engine(db_url)
    try:
        tables_after = set(inspect(engine2).get_table_names())
        assert "users" not in tables_after
    finally:
        engine2.dispose()
