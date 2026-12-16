"""Structured Pydantic output schemas for RepoPilot LLM agents."""

from typing import Literal

from pydantic import BaseModel, Field

FindingKind = Literal["bug", "security", "performance", "cleanup", "docs"]
IssueSeverity = Literal["low", "medium", "high", "critical"]
ReviewVerdict = Literal["APPROVED", "APPROVED_WITH_WARNINGS", "REJECTED", "NEEDS_HUMAN_REVIEW"]


class Analysis(BaseModel):
    """Repository overview produced by the Analyst agent."""

    summary: str
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    important_files: list[str] = Field(default_factory=list)


class Finding(BaseModel):
    """Single defect, security issue, or cleanup candidate found by the Auditor."""

    id: str
    kind: FindingKind
    path: str
    evidence: str
    confirmed: bool


class Audit(BaseModel):
    """Collection of findings returned by the Auditor agent."""

    findings: list[Finding] = Field(default_factory=list)


class Task(BaseModel):
    """Atomic engineering task planned from confirmed findings."""

    id: str
    instruction: str
    files: list[str] = Field(default_factory=list)
    acceptance: str
    commit_message: str


class Plan(BaseModel):
    """Ordered list of tasks produced by the Planner agent."""

    tasks: list[Task] = Field(default_factory=list)


class Edit(BaseModel):
    """Single file creation, replacement, or deletion."""

    path: str
    content: str = ""
    delete: bool = False


class Patch(BaseModel):
    """Set of edits produced by the Engineer agent."""

    edits: list[Edit] = Field(default_factory=list)
    notes: str = ""


class Issue(BaseModel):
    """Review issue raised by the Reviewer agent."""

    severity: IssueSeverity
    path: str
    problem: str
    fix: str


class Review(BaseModel):
    """Independent review verdict and issues."""

    verdict: ReviewVerdict
    issues: list[Issue] = Field(default_factory=list)
