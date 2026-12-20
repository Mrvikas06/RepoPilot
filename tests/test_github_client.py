"""Tests for the GitHub REST API client."""

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from repopilot.config import Settings
from repopilot.errors import RepositoryAccessError
from repopilot.github.auth import GitHubTokenManager
from repopilot.github.client import GitHubClient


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
