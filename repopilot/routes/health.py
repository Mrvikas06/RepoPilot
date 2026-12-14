"""Health check routes."""

from fastapi import APIRouter, Request

from repopilot import __version__
from repopilot.db import check_db_connection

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


@router.get("/health/db")
def database_health_check(request: Request) -> dict[str, str]:
    """Verify database connectivity and return readiness status."""
    check_db_connection(request.app.state.engine)
    return {"status": "ok", "database": "ok"}
