"""Health check routes."""

from fastapi import APIRouter, Request

from repopilot import __version__

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(request: Request) -> dict[str, str]:
    """Return service liveness status."""
    settings = request.app.state.settings
    return {
        "status": "ok",
        "environment": settings.environment,
        "version": __version__,
    }
