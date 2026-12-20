"""Tests for the GitHub REST API client."""

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from repopilot.config import Settings
from repopilot.errors import RepositoryAccessError
from repopilot.github.auth import GitHubTokenManager
from repopilot.github.client import GitHubClient, GitHubRateLimitError


def _priv_pem() -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")


def _make_client(handler) -> GitHubClient:  # type: ignore[no-untyped-def]
    transport = httpx.MockTransport(handler)
    http = httpx.Client(base_url="https://api.github.com", transport=transport)
    settings = Settings(_env_file=None, github_app_id="100", github_app_private_key=_priv_pem())
    tokens = GitHubTokenManager(settings, http_client=http, now_fn=lambda: 1_700_000_000.0)
    return GitHubClient(settings, tokens, http_client=http)


def test_list_installation_repositories_parses_repos() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        assert request.url.path == "/installation/repositories"
        return httpx.Response(
            200,
            json={
                "repositories": [
                    {
                        "id": 1,
                        "full_name": "Mrvikas06/RepoPilot",
                        "default_branch": "main",
                        "private": False,
                        "permissions": {"pull": True, "push": True},
                    }
                ]
            },
        )

    gh = _make_client(handler)
    repos = gh.list_installation_repositories(42)
    assert len(repos) == 1
    assert repos[0].full_name == "Mrvikas06/RepoPilot"
    assert repos[0].permissions["push"] is True


def test_check_repository_access_blocks_missing_or_readonly_repo() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        return httpx.Response(
            200,
            json={
                "repositories": [
                    {
                        "id": 1,
                        "full_name": "Mrvikas06/ReadOnly",
                        "permissions": {"pull": True, "push": False},
                    }
                ]
            },
        )

    gh = _make_client(handler)
    with pytest.raises(RepositoryAccessError, match="push permission"):
        gh.check_repository_access(42, "Mrvikas06/ReadOnly", require_push=True)
    with pytest.raises(RepositoryAccessError, match="not accessible"):
        gh.check_repository_access(42, "Mrvikas06/Missing")


def test_create_pull_request_posts_payload_and_returns_info() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        assert request.method == "POST"
        assert request.url.path == "/repos/Mrvikas06/RepoPilot/pulls"
        return httpx.Response(
            201,
            json={
                "number": 7,
                "html_url": "https://github.com/Mrvikas06/RepoPilot/pull/7",
                "state": "open",
                "title": "Fix addition bug",
                "head": {"ref": "repopilot/run-1"},
                "base": {"ref": "main"},
            },
        )

    gh = _make_client(handler)
    pr = gh.create_pull_request(
        42,
        "Mrvikas06/RepoPilot",
        title="Fix addition bug",
        body="Summary",
        head="repopilot/run-1",
        base="main",
    )
    assert pr.number == 7
    assert pr.html_url.endswith("/pull/7")
    assert pr.head_ref == "repopilot/run-1"


def test_get_pull_request_status_reads_merged_and_state() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        assert request.method == "GET"
        assert request.url.path == "/repos/Mrvikas06/RepoPilot/pulls/7"
        return httpx.Response(
            200,
            json={
                "number": 7,
                "html_url": "https://github.com/Mrvikas06/RepoPilot/pull/7",
                "state": "closed",
                "title": "Fix addition bug",
                "merged": True,
                "mergeable_state": "clean",
                "head": {"ref": "repopilot/run-1"},
                "base": {"ref": "main"},
            },
        )

    gh = _make_client(handler)
    status = gh.get_pull_request_status(42, "Mrvikas06/RepoPilot", 7)
    assert status.state == "closed"
    assert status.merged is True
    assert status.mergeable_state == "clean"


def test_list_check_runs_returns_remote_ci_outcomes() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        assert request.url.path == "/repos/Mrvikas06/RepoPilot/commits/repopilot/run-1/check-runs"
        return httpx.Response(
            200,
            json={
                "check_runs": [
                    {
                        "id": 99,
                        "name": "CI / test",
                        "status": "completed",
                        "conclusion": "success",
                        "html_url": "https://github.com/Mrvikas06/RepoPilot/runs/99",
                    }
                ]
            },
        )

    gh = _make_client(handler)
    runs = gh.list_check_runs(42, "Mrvikas06/RepoPilot", "repopilot/run-1")
    assert len(runs) == 1
    assert runs[0].name == "CI / test"
    assert runs[0].conclusion == "success"


def test_github_client_raises_rate_limit_error_with_retry_after() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        return httpx.Response(
            429,
            headers={"Retry-After": "45", "X-RateLimit-Remaining": "0"},
            json={"message": "API rate limit exceeded"},
        )

    gh = _make_client(handler)
    with pytest.raises(GitHubRateLimitError) as exc_info:
        gh.list_installation_repositories(42)
    assert exc_info.value.status_code == 429
    assert exc_info.value.retry_after_seconds == 45.0


def test_list_installation_repositories_paginates_all_pages() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        page = request.url.params.get("page", "1")
        if page == "1":
            repos = [{"id": i, "full_name": f"org/repo-{i}"} for i in range(100)]
            return httpx.Response(200, json={"total_count": 101, "repositories": repos})
        return httpx.Response(
            200, json={"total_count": 101, "repositories": [{"id": 100, "full_name": "org/last"}]}
        )

    gh = _make_client(handler)
    repos = gh.list_installation_repositories(42)
    assert len(repos) == 101
    assert repos[-1].full_name == "org/last"


@pytest.mark.parametrize("bad_name", ["invalid", "../evil", "a/b/c", "owner/repo with space"])
def test_github_client_rejects_malformed_repo_full_name(bad_name: str) -> None:
    gh = _make_client(lambda _req: httpx.Response(200, json={}))
    with pytest.raises(RepositoryAccessError, match="Invalid GitHub repository name"):
        gh.get_pull_request_status(42, bad_name, 1)
