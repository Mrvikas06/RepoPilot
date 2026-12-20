"""GitHub REST API client for repositories, pull requests, and check runs."""

import re
from typing import Any

import httpx
from pydantic import BaseModel, Field

from repopilot.config import Settings
from repopilot.errors import RepoPilotError, RepositoryAccessError
from repopilot.github.auth import GitHubTokenManager

_REPO_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def validate_repo_full_name(full_name: str) -> str:
    """Validate that `full_name` is strictly `owner/repo` without path traversal."""
    clean = full_name.strip()
    if not _REPO_NAME_RE.match(clean) or ".." in clean:
        raise RepositoryAccessError(f"Invalid GitHub repository name: {full_name!r}")
    return clean


class GitHubAPIError(RepoPilotError):
    """Raised when a GitHub REST API request fails."""

    code = "github_api_error"
    status_code = 502


class GitHubRateLimitError(GitHubAPIError):
    """Raised when GitHub API rate limits are exhausted."""

    code = "github_rate_limited"
    status_code = 429

    def __init__(self, message: str, *, retry_after_seconds: float | None = None) -> None:
        super().__init__(message, status_code=429)
        self.retry_after_seconds = retry_after_seconds


def _parse_retry_after(headers: httpx.Headers) -> float | None:
    raw = headers.get("Retry-After")
    if raw is not None:
        try:
            return float(raw)
        except ValueError:
            return None
    return None


class GitHubRepository(BaseModel):
    """Summary of an installed GitHub repository."""

    id: int
    full_name: str
    default_branch: str = "main"
    private: bool = False
    permissions: dict[str, bool] = Field(default_factory=dict)


class PullRequestInfo(BaseModel):
    """Metadata for a GitHub Pull Request."""

    number: int
    html_url: str
    state: str
    title: str
    merged: bool = False
    mergeable_state: str | None = None
    head_ref: str = ""
    base_ref: str = ""


class CheckRunSummary(BaseModel):
    """Summary of a remote GitHub Actions / check-run result."""

    id: int
    name: str
    status: str
    conclusion: str | None = None
    html_url: str = ""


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
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            base_url=settings.github_api_base_url,
            timeout=20.0,
        )

    def close(self) -> None:
        """Close the underlying HTTP client if owned by this client."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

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
        if resp.status_code == 429 or (
            resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0"
        ):
            retry_after = _parse_retry_after(resp.headers)
            raise GitHubRateLimitError(
                f"GitHub rate limit exceeded for {method} {path}",
                retry_after_seconds=retry_after,
            )
        if resp.status_code >= 400:
            raise GitHubAPIError(
                f"GitHub API {method} {path} failed ({resp.status_code}): {resp.text}",
                status_code=resp.status_code,
            )
        return resp.json()

    def list_installation_repositories(self, installation_id: int) -> list[GitHubRepository]:
        """Return all repositories accessible to `installation_id` across pages."""
        collected: list[GitHubRepository] = []
        page = 1
        while True:
            data = self._request(
                "GET",
                f"/installation/repositories?per_page=100&page={page}",
                installation_id=installation_id,
            )
            batch = [GitHubRepository.model_validate(item) for item in data.get("repositories", [])]
            collected.extend(batch)
            total_count = int(data.get("total_count", len(collected)))
            if len(batch) < 100 or len(collected) >= total_count:
                break
            page += 1
        return collected

    def check_repository_access(
        self,
        installation_id: int,
        full_name: str,
        *,
        require_push: bool = True,
    ) -> GitHubRepository:
        """Verify `full_name` is installed and has required permissions."""
        validated = validate_repo_full_name(full_name)
        repos = self.list_installation_repositories(installation_id)
        target = next((r for r in repos if r.full_name.lower() == validated.lower()), None)
        if target is None:
            raise RepositoryAccessError(f"Repository {validated} is not accessible to installation")
        if require_push and not target.permissions.get("push", False):
            raise RepositoryAccessError(f"Missing push permission for {validated}")
        return target

    def create_pull_request(
        self,
        installation_id: int,
        full_name: str,
        *,
        title: str,
        body: str,
        head: str,
        base: str,
    ) -> PullRequestInfo:
        """Open a Pull Request on `full_name` from `head` into `base`."""
        validated = validate_repo_full_name(full_name)
        data = self._request(
            "POST",
            f"/repos/{validated}/pulls",
            installation_id=installation_id,
            json_body={"title": title, "body": body, "head": head, "base": base},
        )
        return PullRequestInfo(
            number=int(data["number"]),
            html_url=str(data["html_url"]),
            state=str(data["state"]),
            title=str(data["title"]),
            merged=bool(data.get("merged", False)),
            mergeable_state=data.get("mergeable_state"),
            head_ref=str((data.get("head") or {}).get("ref", head)),
            base_ref=str((data.get("base") or {}).get("ref", base)),
        )

    def get_pull_request_status(
        self,
        installation_id: int,
        full_name: str,
        pr_number: int,
    ) -> PullRequestInfo:
        """Fetch current open/merged/mergeable status for an existing Pull Request."""
        validated = validate_repo_full_name(full_name)
        data = self._request(
            "GET",
            f"/repos/{validated}/pulls/{pr_number}",
            installation_id=installation_id,
        )
        return PullRequestInfo(
            number=int(data["number"]),
            html_url=str(data["html_url"]),
            state=str(data["state"]),
            title=str(data["title"]),
            merged=bool(data.get("merged", False)),
            mergeable_state=data.get("mergeable_state"),
            head_ref=str((data.get("head") or {}).get("ref", "")),
            base_ref=str((data.get("base") or {}).get("ref", "")),
        )

    def list_check_runs(
        self,
        installation_id: int,
        full_name: str,
        ref: str,
    ) -> list[CheckRunSummary]:
        """Return check runs reported for commit or branch `ref`."""
        validated = validate_repo_full_name(full_name)
        data = self._request(
            "GET",
            f"/repos/{validated}/commits/{ref}/check-runs",
            installation_id=installation_id,
        )
        runs = data.get("check_runs", [])
        return [CheckRunSummary.model_validate(item) for item in runs]
