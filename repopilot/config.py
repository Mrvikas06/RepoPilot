"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

from repopilot.errors import ConfigurationError


class Settings(BaseSettings):
    """Runtime configuration for the RepoPilot API and worker."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RepoPilot AI"
    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://repopilot:repopilot@localhost:5432/repopilot"
    openai_api_key: str | None = None
    repopilot_model: str = "gpt-4.1-mini"
    repopilot_analyst_model: str | None = None
    repopilot_auditor_model: str | None = None
    repopilot_planner_model: str | None = None
    repopilot_engineer_model: str | None = None
    repopilot_reviewer_model: str | None = None
    model_timeout_seconds: float = 60.0
    model_max_retries: int = 2
    github_app_id: str | None = None
    github_app_private_key: str | None = None
    github_webhook_secret: str | None = None
    github_api_base_url: str = "https://api.github.com"
    github_oauth_client_id: str | None = None
    github_oauth_client_secret: str | None = None
    session_secret: str = "dev-insecure-session-secret-change-me"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_rate_limit_requests: int = 120
    api_rate_limit_window_seconds: int = 60
    run_max_tokens: int = 200_000
    run_max_cost_usd: float = 5.0
    cost_per_1k_input_tokens: float = 0.001
    cost_per_1k_output_tokens: float = 0.004
    sandbox_runtime: str | None = None

    def model_for(self, agent_name: str) -> str:
        """Return the configured model name for `agent_name`, falling back to default."""
        override = getattr(self, f"repopilot_{agent_name.lower()}_model", None)
        return str(override) if override else self.repopilot_model

    def require_github_app_credentials(self) -> tuple[str, str]:
        """Return `(app_id, private_key_pem)` or raise ConfigurationError if unset."""
        if not self.github_app_id or not self.github_app_private_key:
            raise ConfigurationError("GITHUB_APP_ID and GITHUB_APP_PRIVATE_KEY are required")
        return self.github_app_id, self.github_app_private_key.replace("\\n", "\n")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
