# RepoPilot AI Setup Guide

## Local Python environment

Create a virtual environment and install pinned development dependencies:

    python -m venv .venv
    # Linux / macOS:
    source .venv/bin/activate
    # Windows PowerShell:
    .venv\Scripts\Activate.ps1

    pip install -r requirements-dev.txt

Copy the example environment file and fill in your values:

    cp .env.example .env

## Running the API and PostgreSQL with Docker Compose

Start PostgreSQL and the FastAPI service:

    docker compose up --build

Check liveness and database readiness:

    curl http://localhost:8000/health
    curl http://localhost:8000/health/db

## Running the API locally

With PostgreSQL running and `DATABASE_URL` set in `.env`:

    uvicorn repopilot.app:app --reload

## Database migrations

Apply migrations once migration revisions are added:

    alembic upgrade head

## Linting, type checking, and tests

    ruff check repopilot tests
    mypy repopilot
    pytest

Note: `test_flow.py` invokes `sh -c "python3 ..."`, which requires a POSIX `sh` and `python3` on `PATH` (for example in Linux, macOS, WSL, or Docker).
