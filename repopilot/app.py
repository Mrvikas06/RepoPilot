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
from repopilot.rate_limit import SlidingWindowRateLimiter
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
    application.state.rate_limiter = SlidingWindowRateLimiter(
        max_requests=resolved.api_rate_limit_requests,
        window_seconds=resolved.api_rate_limit_window_seconds,
    )

    @application.middleware("http")
    async def enforce_rate_limit(request: Request, call_next):  # type: ignore[no-untyped-def]
        if request.url.path == "/health":
            return await call_next(request)
        client_host = request.client.host if request.client else "unknown"
        session_cookie = request.cookies.get("repopilot_session", "")
        key = f"session:{session_cookie[:16]}" if session_cookie else f"ip:{client_host}"
        allowed, remaining, retry_after = application.state.rate_limiter.check(key)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"error": "rate_limit_exceeded", "detail": "API rate limit exceeded"},
                headers={"Retry-After": str(retry_after)},
            )
        response = await call_next(request)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response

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
