"""Tests for application settings loading."""

from repopilot.config import Settings, get_settings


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
