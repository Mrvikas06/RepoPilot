"""FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from repopilot import __version__
from repopilot.config import Settings, get_settings
from repopilot.db import create_db_engine, create_session_factory
from repopilot.errors import RepoPilotError
from repopilot.logging import configure_logging
from repopilot.routes import auth, health, runs


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)
    engine = create_db_engine(resolved.database_url)
    session_factory = create_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(
        title=resolved.app_name,
        version=__version__,
        lifespan=lifespan,
    )
    application.state.settings = resolved
    application.state.engine = engine
    application.state.session_factory = session_factory

    @application.exception_handler(RepoPilotError)
    async def handle_repopilot_error(_request: Request, exc: RepoPilotError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "detail": exc.message},
        )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(runs.router)

    return application


app = create_app()
