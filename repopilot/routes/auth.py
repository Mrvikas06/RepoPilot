"""GitHub OAuth login and callback routes."""

import secrets
from collections.abc import Callable
from typing import Annotated, Any
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from repopilot.auth import SESSION_COOKIE_NAME, create_session_token, get_current_user
from repopilot.db import get_db_session
from repopilot.errors import ConfigurationError, UnauthorizedError
from repopilot.models.entities import User

router = APIRouter(prefix="/auth", tags=["auth"])

OAuthUserFetcher = Callable[[str], dict[str, Any]]


def _default_oauth_user_fetcher(code: str, client_id: str, client_secret: str) -> dict[str, Any]:
    with httpx.Client(timeout=15.0) as client:
        tok_resp = client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            json={"client_id": client_id, "client_secret": client_secret, "code": code},
        )
        if tok_resp.status_code >= 400 or "access_token" not in tok_resp.json():
            raise UnauthorizedError("GitHub OAuth code exchange failed")
        access_token = str(tok_resp.json()["access_token"])
        user_resp = client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        if user_resp.status_code >= 400:
            raise UnauthorizedError("Failed to fetch GitHub user profile")
        return dict(user_resp.json())


@router.get("/github/login")
def github_login(request: Request) -> dict[str, str]:
    """Return the GitHub OAuth authorization URL and CSRF state token."""
    settings = request.app.state.settings
    client_id = settings.github_oauth_client_id
    if not client_id:
        raise ConfigurationError("GITHUB_OAUTH_CLIENT_ID is not configured")
    state = secrets.token_urlsafe(16)
    params = urlencode({"client_id": client_id, "scope": "read:user", "state": state})
    return {"authorize_url": f"https://github.com/login/oauth/authorize?{params}", "state": state}


@router.get("/github/callback")
def github_callback(
    code: str,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> dict[str, Any]:
    """Exchange OAuth `code`, upsert `User`, and issue a signed session cookie."""
    settings = request.app.state.settings
    fetcher: OAuthUserFetcher | None = getattr(request.app.state, "oauth_user_fetcher", None)
    if fetcher is not None:
        profile = fetcher(code)
    else:
        if not settings.github_oauth_client_id or not settings.github_oauth_client_secret:
            raise ConfigurationError("GitHub OAuth client credentials are required")
        profile = _default_oauth_user_fetcher(
            code, settings.github_oauth_client_id, settings.github_oauth_client_secret
        )

    github_id = int(profile["id"])
    username = str(profile["login"])
    avatar_url = str(profile.get("avatar_url", ""))

    user = session.scalars(select(User).where(User.github_id == github_id)).first()
    if user is None:
        user = User(github_id=github_id, username=username, avatar_url=avatar_url)
        session.add(user)
    else:
        user.username = username
        user.avatar_url = avatar_url
    session.commit()
    session.refresh(user)

    token = create_session_token(user.id, settings.session_secret)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
    )
    return {
        "user": {"id": user.id, "github_id": user.github_id, "username": user.username},
        "token": token,
    }


@router.get("/me")
def current_user_profile(
    user: Annotated[User, Depends(get_current_user)],
) -> dict[str, Any]:
    """Return the currently authenticated user's profile."""
    return {
        "id": user.id,
        "github_id": user.github_id,
        "username": user.username,
        "avatar_url": user.avatar_url,
    }


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    """Clear the session cookie."""
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"status": "logged_out"}
