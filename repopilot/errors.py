"""Custom domain exception types for RepoPilot AI."""


class RepoPilotError(Exception):
    """Base exception for RepoPilot errors."""

    code: str = "repopilot_error"
    status_code: int = 500

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code


class ConfigurationError(RepoPilotError):
    """Raised when required configuration is missing or invalid."""

    code = "configuration_error"
    status_code = 500


class RepositoryAccessError(RepoPilotError):
    """Raised when repository access violates safety or git rules."""

    code = "repository_access_error"
    status_code = 400


class ValidationError(RepoPilotError):
    """Raised when input or agent output fails validation."""

    code = "validation_error"
    status_code = 422


class ApprovalError(RepoPilotError):
    """Raised when an approval check fails, expires, or is stale."""

    code = "approval_error"
    status_code = 409


class NotFoundError(RepoPilotError):
    """Raised when a requested resource does not exist."""

    code = "not_found"
    status_code = 404


class UnauthorizedError(RepoPilotError):
    """Raised when authentication is missing or invalid."""

    code = "unauthorized"
    status_code = 401


class ForbiddenError(RepoPilotError):
    """Raised when an authenticated user lacks access to a resource."""

    code = "forbidden"
    status_code = 403


class DatabaseError(RepoPilotError):
    """Raised when a database operation or health check fails."""

    code = "database_error"
    status_code = 503


class RateLimitError(RepoPilotError):
    """Raised when a client exceeds the API rate limit."""

    code = "rate_limit_exceeded"
    status_code = 429


class CostLimitError(RepoPilotError):
    """Raised when a run exceeds its configured token or cost budget."""

    code = "cost_limit_exceeded"
    status_code = 429


class ConflictError(RepoPilotError):
    """Raised when a resource state conflicts with an active operation."""

    code = "conflict"
    status_code = 409
