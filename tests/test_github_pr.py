"""Tests for Pull Request description formatting."""

import subprocess
from pathlib import Path

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from repopilot.approval.package import CommitGroup, ReviewPackage
from repopilot.config import Settings
from repopilot.github.auth import GitHubTokenManager
from repopilot.github.client import GitHubClient
from repopilot.github.pr import format_pull_request_description, publish_approved_pull_request


def test_format_pull_request_description_includes_commits_checks_and_hashes() -> None:
    pkg = ReviewPackage(
        run_id="run-7",
        repo="Mrvikas06/RepoPilot",
        base="a" * 40,
        tree="b" * 40,
        commits=[CommitGroup(message="Fix addition bug", files=["m.py", "tests/test_m.py"])],
        plan_hash="p" * 64,
        report={
            "results": {"tests": {"status": "passed"}, "secret_scan": {"status": "passed"}},
            "review": {"verdict": "APPROVED", "issues": []},
        },
        report_hash="r" * 64,
        expires=2_000.0,
        diff="--- a/m.py\n+++ b/m.py\n",
    )
    body = format_pull_request_description(pkg, summary="Fix sign error in add().")
    assert "## Summary" in body
    assert "Fix sign error in add()." in body
    assert "**Fix addition bug**" in body
    assert "`tests`: passed" in body
    assert "Verdict: `APPROVED`" in body
    assert f"Approved Tree: `{'b' * 40}`" in body


def test_publish_approved_pull_request_pushes_branch_and_opens_pr(tmp_path: Path) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")

    pkg = ReviewPackage(
        run_id="run-7",
        repo="Mrvikas06/RepoPilot",
        base="a" * 40,
        tree="b" * 40,
        commits=[CommitGroup(message="Fix addition bug", files=["m.py"])],
        plan_hash="p" * 64,
        report={"results": {"tests": {"status": "passed"}}, "review": {"verdict": "APPROVED"}},
        report_hash="r" * 64,
        expires=2_000.0,
        diff="--- a/m.py\n+++ b/m.py\n",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/access_tokens"):
            return httpx.Response(
                201, json={"token": "ghs_1", "expires_at": "2030-01-01T00:00:00Z"}
            )
        if request.url.path == "/installation/repositories":
            return httpx.Response(
                200,
                json={
                    "total_count": 1,
                    "repositories": [
                        {
                            "id": 1,
                            "full_name": "Mrvikas06/RepoPilot",
                            "default_branch": "main",
                            "permissions": {"pull": True, "push": True},
                        }
                    ],
                },
            )
        return httpx.Response(
            201,
            json={
                "number": 12,
                "html_url": "https://github.com/Mrvikas06/RepoPilot/pull/12",
                "state": "open",
                "title": "Fix addition bug",
                "head": {"ref": "repopilot/run-7"},
                "base": {"ref": "main"},
            },
        )

    http = httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler))
    settings = Settings(_env_file=None, github_app_id="1", github_app_private_key=priv_pem)
    tokens = GitHubTokenManager(settings, http_client=http, now_fn=lambda: 1_700_000_000.0)
    gh = GitHubClient(settings, tokens, http_client=http)

    git_calls: list[list[str]] = []

    def git_runner(
        cmd: list[str], _env: dict[str, str], _timeout: float
    ) -> subprocess.CompletedProcess[str]:
        git_calls.append(cmd)
        if "ls-remote" in cmd:
            return subprocess.CompletedProcess(
                cmd, 0, stdout=f"{'a' * 40}\trefs/heads/main\n", stderr=""
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    pr = publish_approved_pull_request(
        tmp_path,
        pkg,
        installation_id=42,
        full_name="Mrvikas06/RepoPilot",
        gh_client=gh,
        token="ghs_1",
        git_runner=git_runner,
    )
    assert pr.number == 12
    assert any("push" in cmd and "repopilot/run-7" in cmd for cmd in git_calls)
