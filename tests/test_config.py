"""Tests for application settings loading."""

import pytest

from repopilot.config import Settings, get_settings
from repopilot.errors import ConfigurationError


def test_settings_defaults(monkeypatch):
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    monkeypatch.delenv("REPOPILOT_MODEL", raising=False)
    settings = Settings(_env_file=None)
    assert settings.app_name == "RepoPilot AI"
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.api_port == 8000


def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("REPOPILOT_MODEL", "custom-model")
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"
    assert settings.repopilot_model == "custom-model"
    get_settings.cache_clear()


def test_model_for_uses_agent_override_or_default() -> None:
    settings = Settings(
        _env_file=None,
        repopilot_model="gpt-4.1-mini",
        repopilot_auditor_model="gpt-4.1",
    )
    assert settings.model_for("analyst") == "gpt-4.1-mini"
    assert settings.model_for("auditor") == "gpt-4.1"
    assert settings.model_timeout_seconds == 60.0
    assert settings.model_max_retries == 2


def test_github_app_credentials_require_id_and_private_key() -> None:
    missing = Settings(_env_file=None)
    with pytest.raises(ConfigurationError):
        missing.require_github_app_credentials()

    configured = Settings(
        _env_file=None,
        github_app_id="12345",
        github_app_private_key="line1\\nline2",
    )
    app_id, pem = configured.require_github_app_credentials()
    assert app_id == "12345"
    assert pem == "line1\nline2"
