"""Tests for the Analyst agent node."""

from repopilot.agents.analyst import run_analyst
from repopilot.agents.client import FakeModelClient
from repopilot.agents.schemas import Analysis
from repopilot.config import Settings


def test_run_analyst_invokes_client_with_wrapped_payload() -> None:
    expected = Analysis(
        summary="FastAPI backend",
        languages=["Python"],
        frameworks=["FastAPI"],
        important_files=["repopilot/app.py"],
    )
    fake = FakeModelClient({"analyst": expected})
    settings = Settings(_env_file=None, repopilot_model="gpt-4.1-mini")

    result = run_analyst({"files": {"repopilot/app.py": "..."}}, client=fake, settings=settings)
    assert result == expected
    assert len(fake.calls) == 1
    assert fake.calls[0].user_input.startswith("<repo>\n")
