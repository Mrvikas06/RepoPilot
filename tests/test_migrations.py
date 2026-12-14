"""Tests for Alembic migration configuration."""

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_alembic_script_directory_loads():
    cfg = Config("alembic.ini")
    script = ScriptDirectory.from_config(cfg)
    assert script.dir.endswith("migrations")
    assert script.get_heads() == []
