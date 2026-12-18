"""LangGraph pipeline builders for analysis, planning, and engineering."""

from pathlib import Path
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from repopilot.agents.analyst import run_analyst
from repopilot.agents.auditor import clean_findings, run_auditor
from repopilot.agents.client import ModelClient
from repopilot.agents.engineer import run_engineer
from repopilot.agents.planner import plan_status, run_planner
from repopilot.agents.reviewer import is_review_approved, run_reviewer
from repopilot.agents.schemas import Analysis, Finding, Task
from repopilot.config import Settings
from repopilot.graph.state import RunState
from repopilot.repo.editor import apply_edits, generate_unified_diff
from repopilot.repo.git_ops import ensure_clean_tree, get_base_commit
from repopilot.repo.reader import read_repository_files
from repopilot.verify.gates import run_secret_scan_gate
from repopilot.verify.models import CheckResult, all_checks_passed
from repopilot.verify.runner import CommandRunner, record_baseline_results, run_checks_on_copy


def build_analysis_graph(
    *,
    client: ModelClient,
    settings: Settings,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
) -> Any:
    """Build and compile the `analyze -> plan` LangGraph workflow."""

    def analyze(state: RunState) -> RunState:
        ws = state["ws"]
        ensure_clean_tree(ws)
        base = get_base_commit(ws)
        repo = read_repository_files(ws)
        payload = {"files": repo.files, "not_shown": repo.not_shown}
        analysis = run_analyst(payload, client=client, settings=settings)
        audit = run_auditor(payload, analysis, client=client, settings=settings)
        confirmed = clean_findings(audit.findings)
        return {
            "base": base,
            "files": repo.files,
            "not_shown": repo.not_shown,
            "analysis": analysis.model_dump(),
            "findings": [f.model_dump() for f in confirmed],
            "attempts": 0,
            "status": "ANALYZED",
        }

    def plan(state: RunState) -> RunState:
        analysis = Analysis.model_validate(state["analysis"])
        findings = [Finding.model_validate(item) for item in state.get("findings", [])]
        result = run_planner(analysis, findings, client=client, settings=settings)
        return {
            "tasks": [t.model_dump() for t in result.tasks],
            "status": plan_status(result),
        }

    graph = StateGraph(RunState)
    graph.add_node("analyze", analyze)
    graph.add_node("plan", plan)
    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "plan")
    graph.add_edge("plan", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


def build_engineering_graph(
    *,
    client: ModelClient,
    settings: Settings,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
) -> Any:
    """Build and compile `analyze -> plan -> implement` producing a reviewable diff."""

    def analyze(state: RunState) -> RunState:
        ws = state["ws"]
        ensure_clean_tree(ws)
        base = get_base_commit(ws)
        repo = read_repository_files(ws)
        payload = {"files": repo.files, "not_shown": repo.not_shown}
        analysis = run_analyst(payload, client=client, settings=settings)
        audit = run_auditor(payload, analysis, client=client, settings=settings)
        confirmed = clean_findings(audit.findings)
        return {
            "base": base,
            "files": repo.files,
            "not_shown": repo.not_shown,
            "analysis": analysis.model_dump(),
            "findings": [f.model_dump() for f in confirmed],
            "attempts": 0,
            "status": "ANALYZED",
        }

    def plan(state: RunState) -> RunState:
        analysis = Analysis.model_validate(state["analysis"])
        findings = [Finding.model_validate(item) for item in state.get("findings", [])]
        result = run_planner(analysis, findings, client=client, settings=settings)
        return {
            "tasks": [t.model_dump() for t in result.tasks],
            "status": plan_status(result),
        }

    def implement(state: RunState) -> RunState:
        ws = state["ws"]
        tasks = [Task.model_validate(t) for t in state.get("tasks", [])]
        allowed = sorted({f for t in tasks for f in t.files})
        existing = [f for f in allowed if (Path(ws) / f).exists()]
        repo = read_repository_files(ws, only=existing)
        patch = run_engineer(
            repo.files,
            tasks,
            client=client,
            settings=settings,
            feedback=state.get("feedback", ""),
            results=state.get("results"),
            review=state.get("review"),
        )
        apply_edits(
            ws,
            patch.edits,
            shown_files=repo.files.keys(),
            allowed_files=allowed,
        )
        diff = generate_unified_diff(ws, state["base"])
        return {
            "edits": [e.model_dump() for e in patch.edits],
            "diff": diff,
            "attempts": state.get("attempts", 0) + 1,
            "status": "IMPLEMENTED",
        }

    graph = StateGraph(RunState)
    graph.add_node("analyze", analyze)
    graph.add_node("plan", plan)
    graph.add_node("implement", implement)
    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "plan")
    graph.add_conditional_edges(
        "plan",
        lambda s: "implement" if s.get("tasks") else END,
        ["implement", END],
    )
    graph.add_edge("implement", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


def build_verification_graph(
    *,
    client: ModelClient,
    settings: Settings,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    command_runner: CommandRunner | None = None,
    max_attempts: int = 3,
) -> Any:
    """Build `analyze -> plan -> implement <-> check` with a bounded repair loop."""

    def analyze(state: RunState) -> RunState:
        ws = state["ws"]
        ensure_clean_tree(ws)
        base = get_base_commit(ws)
        repo = read_repository_files(ws)
        payload = {"files": repo.files, "not_shown": repo.not_shown}
        analysis = run_analyst(payload, client=client, settings=settings)
        audit = run_auditor(payload, analysis, client=client, settings=settings)
        confirmed = clean_findings(audit.findings)
        checks = state.get("checks", {})
        baseline = (
            record_baseline_results(
                ws,
                checks,
                image=state.get("image", ""),
                runner=command_runner,
            )
            if checks
            else {}
        )
        return {
            "base": base,
            "files": repo.files,
            "not_shown": repo.not_shown,
            "baseline": {k: v.model_dump() for k, v in baseline.items()},
            "analysis": analysis.model_dump(),
            "findings": [f.model_dump() for f in confirmed],
            "attempts": 0,
            "status": "ANALYZED",
        }

    def plan(state: RunState) -> RunState:
        analysis = Analysis.model_validate(state["analysis"])
        findings = [Finding.model_validate(item) for item in state.get("findings", [])]
        result = run_planner(analysis, findings, client=client, settings=settings)
        return {
            "tasks": [t.model_dump() for t in result.tasks],
            "status": plan_status(result),
        }

    def implement(state: RunState) -> RunState:
        ws = state["ws"]
        tasks = [Task.model_validate(t) for t in state.get("tasks", [])]
        allowed = sorted({f for t in tasks for f in t.files})
        existing = [f for f in allowed if (Path(ws) / f).exists()]
        repo = read_repository_files(ws, only=existing)
        patch = run_engineer(
            repo.files,
            tasks,
            client=client,
            settings=settings,
            feedback=state.get("feedback", ""),
            results=state.get("results"),
            review=state.get("review"),
        )
        apply_edits(
            ws,
            patch.edits,
            shown_files=repo.files.keys(),
            allowed_files=allowed,
        )
        diff = generate_unified_diff(ws, state["base"])
        return {
            "edits": [e.model_dump() for e in patch.edits],
            "diff": diff,
            "attempts": state.get("attempts", 0) + 1,
            "status": "IMPLEMENTED",
        }

    def check(state: RunState) -> RunState:
        ws = state["ws"]
        tasks = [Task.model_validate(t) for t in state.get("tasks", [])]
        checks = state.get("checks", {})
        diff = generate_unified_diff(ws, state["base"])
        raw_results = (
            run_checks_on_copy(
                ws,
                checks,
                image=state.get("image", ""),
                runner=command_runner,
            )
            if checks
            else {}
        )
        secret_gate = run_secret_scan_gate(ws, diff=diff)
        all_results: dict[str, CheckResult] = {**raw_results, "secret_scan": secret_gate}

        baseline_raw = state.get("baseline", {})
        review = run_reviewer(
            tasks,
            diff,
            all_results,
            baseline_raw,  # type: ignore[arg-type]
            client=client,
            settings=settings,
            feedback=state.get("feedback", ""),
        )
        ok = (
            bool(diff.strip())
            and bool(raw_results)
            and all_checks_passed(all_results)
            and is_review_approved(review)
        )
        attempts = state.get("attempts", 0)
        next_status = (
            "AWAITING_APPROVAL"
            if ok
            else "REPAIR"
            if attempts < max_attempts
            else "FAILED"
        )
        return {
            "diff": diff,
            "results": {k: v.model_dump() for k, v in all_results.items()},
            "review": review.model_dump(),
            "status": next_status,
        }

    graph = StateGraph(RunState)
    graph.add_node("analyze", analyze)
    graph.add_node("plan", plan)
    graph.add_node("implement", implement)
    graph.add_node("check", check)
    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "plan")
    graph.add_conditional_edges(
        "plan",
        lambda s: "implement" if s.get("tasks") else END,
        ["implement", END],
    )
    graph.add_edge("implement", "check")
    graph.add_conditional_edges(
        "check",
        lambda s: "implement" if s.get("status") == "REPAIR" else END,
        ["implement", END],
    )
    return graph.compile(checkpointer=checkpointer or InMemorySaver())
