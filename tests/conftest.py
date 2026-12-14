"""Shared pytest fixtures for RepoPilot tests."""

import pytest
from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.config import Settings


@pytest.fixture
def test_settings() -> Settings:
    """Return isolated test settings without reading .env files."""
    return Settings(_env_file=None, environment="test")


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    """Return a FastAPI TestClient wired with test settings."""
    return TestClient(create_app(test_settings))
