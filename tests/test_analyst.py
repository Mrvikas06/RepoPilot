"""Tests for the Analyst agent node."""

from types import SimpleNamespace

import pytest

from repopilot.agents.analyst import run_analyst
from repopilot.agents.client import FakeModelClient, OpenAIModelClient
from repopilot.agents.schemas import Analysis
from repopilot.config import Settings
from repopilot.errors import ValidationError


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


def test_analyst_uses_override_model_and_parses_sdk_output() -> None:
    expected = Analysis(
        summary="CLI tool",
        languages=["Python"],
        frameworks=[],
        important_files=["cli.py"],
    )
    responses = SimpleNamespace(
        parse=lambda **_kw: SimpleNamespace(output_parsed=expected, usage=None)
    )
    settings = Settings(
        _env_file=None,
        openai_api_key="test-key",
        repopilot_model="gpt-4.1-mini",
        repopilot_analyst_model="gpt-4.1",
    )
    client = OpenAIModelClient(settings, sdk_client=SimpleNamespace(responses=responses))

    parsed = run_analyst({"files": {"cli.py": "..."}}, client=client, settings=settings)
    assert parsed == expected

    bad_responses = SimpleNamespace(
        parse=lambda **_kw: SimpleNamespace(output_parsed={"summary": "not a model"})
    )
    bad_client = OpenAIModelClient(settings, sdk_client=SimpleNamespace(responses=bad_responses))
    with pytest.raises(ValidationError):
        run_analyst({"files": {}}, client=bad_client, settings=settings)
