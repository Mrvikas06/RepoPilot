"""Tests for custom error types."""

from repopilot.errors import (
    ApprovalError,
    ConfigurationError,
    DatabaseError,
    NotFoundError,
    RepoPilotError,
    RepositoryAccessError,
    ValidationError,
)


def test_error_hierarchy_and_defaults():
    err = ApprovalError("stale tree")
    assert isinstance(err, RepoPilotError)
    assert err.code == "approval_error"
    assert err.status_code == 409
    assert str(err) == "stale tree"


def test_error_overrides():
    err = RepositoryAccessError("blocked", code="path_blocked", status_code=403)
    assert err.code == "path_blocked"
    assert err.status_code == 403


def test_all_error_subclasses_instantiate():
    for cls in (ConfigurationError, ValidationError, NotFoundError, DatabaseError):
        inst = cls("msg")
        assert isinstance(inst, RepoPilotError)
        assert inst.message == "msg"
