"""OpenAI model client wrapper for structured agent responses."""

from typing import Any, Protocol, TypeVar

from pydantic import BaseModel

from repopilot.config import Settings
from repopilot.errors import ConfigurationError, RepoPilotError, ValidationError

TModel = TypeVar("TModel", bound=BaseModel)


class ModelClient(Protocol):
    """Protocol implemented by live and fake structured-output model clients."""

    def parse(
        self,
        *,
        agent_name: str,
        model: str,
        instructions: str,
        user_input: str,
        schema: type[TModel],
    ) -> TModel:
        """Invoke the model and return a validated Pydantic instance."""
        ...


class ModelCallError(RepoPilotError):
    """Raised when an upstream model call fails or times out."""

    code = "model_call_error"
    status_code = 502


class ModelTimeoutError(ModelCallError):
    """Raised when an upstream model request exceeds its timeout."""

    code = "model_timeout"
    status_code = 504


def _is_timeout_error(exc: Exception) -> bool:
    return isinstance(exc, TimeoutError) or exc.__class__.__name__ == "APITimeoutError"


class OpenAIModelClient:
    """Wrapper around the OpenAI Python SDK `responses.parse` API."""

    def __init__(self, settings: Settings, sdk_client: Any | None = None) -> None:
        if sdk_client is None and not settings.openai_api_key:
            raise ConfigurationError("OPENAI_API_KEY is required for live model calls")
        self._settings = settings
        if sdk_client is not None:
            self._client = sdk_client
        else:
            from openai import OpenAI

            self._client = OpenAI(api_key=settings.openai_api_key)

    def parse(
        self,
        *,
        agent_name: str,
        model: str,
        instructions: str,
        user_input: str,
        schema: type[TModel],
    ) -> TModel:
        """Call OpenAI `responses.parse` and validate the structured response."""
        try:
            response = self._client.responses.parse(
                model=model,
                instructions=instructions,
                text_format=schema,
                input=user_input,
                timeout=self._settings.model_timeout_seconds,
            )
        except Exception as exc:
            if _is_timeout_error(exc):
                raise ModelTimeoutError(
                    f"{agent_name} model call timed out after "
                    f"{self._settings.model_timeout_seconds}s"
                ) from exc
            raise ModelCallError(f"{agent_name} model call failed: {exc}") from exc

        parsed = getattr(response, "output_parsed", None)
        if parsed is None:
            raise ValidationError(f"{agent_name} returned no structured output")
        if not isinstance(parsed, schema):
            raise ValidationError(f"{agent_name} returned unexpected schema type")
        return parsed
