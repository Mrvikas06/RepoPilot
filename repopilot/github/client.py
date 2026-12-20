"""GitHub REST API client for repositories, pull requests, and check runs."""

from typing import Any

import httpx
from pydantic import BaseModel, Field

from repopilot.config import Settings
from repopilot.errors import RepoPilotError, RepositoryAccessError
from repopilot.github.auth import GitHubTokenManager


class GitHubAPIError(RepoPilotError):
    """Raised when a GitHub REST API request fails."""

    code = "github_api_error"
    status_code = 502


class GitHubRepository(BaseModel):
    """Summary of an installed GitHub repository."""

    id: int
    full_name: str
    default_branch: str = "main"
    private: bool = False
    permissions: dict[str, bool] = Field(default_factory=dict)


class GitHubClient:
    """Typed GitHub REST API client backed by installation access tokens."""

    def __init__(
        self,
        settings: Settings,
        token_manager: GitHubTokenManager,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._settings = settings
        self._tokens = token_manager
        self._client = http_client or httpx.Client(
            base_url=settings.github_api_base_url,
            timeout=20.0,
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        installation_id: int,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        token = self._tokens.get_token(installation_id)
        resp = self._client.request(
            method,
            path,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            json=json_body,
        )
        if resp.status_code >= 400:
            raise GitHubAPIError(
                f"GitHub API {method} {path} failed ({resp.status_code}): {resp.text}",
                status_code=resp.status_code,
            )
        return resp.json()

    def list_installation_repositories(self, installation_id: int) -> list[GitHubRepository]:
        """Return repositories accessible to `installation_id`."""
        data = self._request(
            "GET",
            "/installation/repositories",
            installation_id=installation_id,
        )
        repos = data.get("repositories", [])
        return [GitHubRepository.model_validate(item) for item in repos]

    def check_repository_access(
        self,
        installation_id: int,
        full_name: str,
        *,
        require_push: bool = True,
    ) -> GitHubRepository:
        """Verify `full_name` is installed and has required permissions."""
        repos = self.list_installation_repositories(installation_id)
        target = next((r for r in repos if r.full_name.lower() == full_name.lower()), None)
        if target is None:
            raise RepositoryAccessError(f"Repository {full_name} is not accessible to installation")
        if require_push and not target.permissions.get("push", False):
            raise RepositoryAccessError(f"Missing push permission for {full_name}")
        return target
