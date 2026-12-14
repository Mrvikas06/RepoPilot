"""FastAPI application factory."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from repopilot import __version__
from repopilot.config import Settings, get_settings
from repopilot.errors import RepoPilotError
from repopilot.logging import configure_logging
from repopilot.routes import health


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    application = FastAPI(
        title=resolved.app_name,
        version=__version__,
    )
    application.state.settings = resolved

    @application.exception_handler(RepoPilotError)
    async def handle_repopilot_error(_request: Request, exc: RepoPilotError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "detail": exc.message},
        )

    application.include_router(health.router)

    return application


app = create_app()
