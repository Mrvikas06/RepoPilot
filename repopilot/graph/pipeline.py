"""LangGraph pipeline builders for analysis, planning, engineering, and verification."""

from pathlib import Path
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from repopilot.agents.analyst import run_analyst
from repopilot.agents.auditor import clean_findings, run_auditor
from repopilot.agents.client import ModelClient
from repopilot.agents.engineer import run_engineer
from repopilot.agents.planner import plan_status, run_planner
from repopilot.agents.reviewer import is_review_approved, run_reviewer
from repopilot.agents.schemas import Analysis, Finding, Task
from repopilot.approval.commit import deliver_approved_package
from repopilot.approval.gate import ApprovalAuditLog, validate_approval_decision
from repopilot.approval.package import build_review_package, group_files_into_commits
from repopilot.config import Settings
from repopilot.errors import ApprovalError
from repopilot.graph.state import RunState
from repopilot.repo.editor import apply_edits, generate_unified_diff, list_changed_files
from repopilot.repo.git_ops import ensure_clean_tree, get_base_commit
from repopilot.repo.reader import read_repository_files
from repopilot.verify.gates import run_secret_scan_gate
from repopilot.verify.models import CheckResult, all_checks_passed
from repopilot.verify.runner import CommandRunner, record_baseline_results, run_checks_on_copy


def _make_analyze_node(
    *,
    client: ModelClient,
    settings: Settings,
    record_baseline: bool = False,
    command_runner: CommandRunner | None = None,
) -> Any:
    def analyze(state: RunState) -> RunState:
        ws = state["ws"]
        ensure_clean_tree(ws)
        base = get_base_commit(ws)
        repo = read_repository_files(ws)
        payload = {"files": repo.files, "not_shown": repo.not_shown}
        analysis = run_analyst(payload, client=client, settings=settings)
        audit = run_auditor(payload, analysis, client=client, settings=settings)
        confirmed = clean_findings(audit.findings)

        out: RunState = {
            "base": base,
            "files": repo.files,
            "not_shown": repo.not_shown,
            "analysis": analysis.model_dump(),
            "findings": [f.model_dump() for f in confirmed],
            "attempts": 0,
            "status": "ANALYZED",
        }
        if record_baseline:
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
            out["baseline"] = {k: v.model_dump() for k, v in baseline.items()}
        return out

    return analyze


def _make_plan_node(
    *,
    client: ModelClient,
    settings: Settings,
) -> Any:
    def plan(state: RunState) -> RunState:
        analysis = Analysis.model_validate(state["analysis"])
        findings = [Finding.model_validate(item) for item in state.get("findings", [])]
        result = run_planner(analysis, findings, client=client, settings=settings)
        return {
            "tasks": [t.model_dump() for t in result.tasks],
            "status": plan_status(result),
        }

    return plan


def _make_implement_node(
    *,
    client: ModelClient,
    settings: Settings,
) -> Any:
    def implement(state: RunState) -> RunState:
        ws = state["ws"]
        tasks = [Task.model_validate(t) for t in state.get("tasks", [])]
        changed = list_changed_files(ws, state["base"])
        allowed = sorted({f for t in tasks for f in t.files} | set(changed))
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

    return implement


def _make_check_node(
    *,
    client: ModelClient,
    settings: Settings,
    command_runner: CommandRunner | None = None,
    max_attempts: int = 3,
) -> Any:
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
            baseline_raw,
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

    return check


def build_analysis_graph(
    *,
    client: ModelClient,
    settings: Settings,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
) -> Any:
    """Build and compile the `analyze -> plan` LangGraph workflow."""
    graph = StateGraph(RunState)
    graph.add_node("analyze", _make_analyze_node(client=client, settings=settings))
    graph.add_node("plan", _make_plan_node(client=client, settings=settings))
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
    graph = StateGraph(RunState)
    graph.add_node("analyze", _make_analyze_node(client=client, settings=settings))
    graph.add_node("plan", _make_plan_node(client=client, settings=settings))
    graph.add_node("implement", _make_implement_node(client=client, settings=settings))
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
    graph = StateGraph(RunState)
    graph.add_node(
        "analyze",
        _make_analyze_node(
            client=client,
            settings=settings,
            record_baseline=True,
            command_runner=command_runner,
        ),
    )
    graph.add_node("plan", _make_plan_node(client=client, settings=settings))
    graph.add_node("implement", _make_implement_node(client=client, settings=settings))
    graph.add_node(
        "check",
        _make_check_node(
            client=client,
            settings=settings,
            command_runner=command_runner,
            max_attempts=max_attempts,
        ),
    )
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


def _make_package_node(audit_log: ApprovalAuditLog | None = None) -> Any:
    def package(state: RunState) -> Any:
        ws = state["ws"]
        tasks = [Task.model_validate(t) for t in state.get("tasks", [])]
        changed = list_changed_files(ws, state["base"])
        commits = group_files_into_commits(tasks, changed)
        report = {
            "baseline": state.get("baseline", {}),
            "results": state.get("results", {}),
            "review": state.get("review", {}),
        }
        pkg = build_review_package(
            ws,
            run_id=state["run_id"],
            repo=state["repo"],
            base=state["base"],
            commits=commits,
            report=report,
        )
        if audit_log is not None:
            audit_log.record(
                "PACKAGE_CREATED",
                run_id=pkg.run_id,
                tree_hash=pkg.tree,
                detail=f"{len(pkg.commits)} commit(s)",
            )
        return {"package": pkg.model_dump(), "status": "AWAITING_APPROVAL"}

    return package


def _make_approval_node(audit_log: ApprovalAuditLog | None = None) -> Any:
    def approval(state: RunState) -> Any:
        decision = interrupt(state["package"])
        action = decision.get("action")
        run_id = str(state.get("run_id", ""))
        user = str(decision.get("user", ""))
        tree_hash = str(state["package"].get("tree", ""))
        req_id = str(decision.get("request_id", ""))

        if audit_log is not None and req_id:
            audit_log.claim_request(run_id, req_id)

        if action == "approve":
            try:
                validate_approval_decision(decision, state["package"])
            except ApprovalError as exc:
                if audit_log is not None:
                    audit_log.record(
                        "APPROVAL_BLOCKED",
                        run_id=run_id,
                        user=user,
                        tree_hash=tree_hash,
                        detail=exc.message,
                    )
                raise
            if audit_log is not None:
                audit_log.record("APPROVED", run_id=run_id, user=user, tree_hash=tree_hash)
            return {"decision": decision, "status": "APPROVED"}
        if action == "request_changes":
            feedback = str(decision.get("feedback", "")).strip()
            if not feedback:
                raise ApprovalError("Change request requires non-empty feedback")
            if audit_log is not None:
                audit_log.record(
                    "CHANGES_REQUESTED",
                    run_id=run_id,
                    user=user,
                    tree_hash=tree_hash,
                    detail=feedback,
                )
            return {"feedback": feedback, "attempts": 0, "status": "REPAIR"}
        if action == "reject":
            if audit_log is not None:
                audit_log.record("REJECTED", run_id=run_id, user=user, tree_hash=tree_hash)
            return {"decision": decision, "status": "REJECTED"}
        raise ApprovalError(f"Unsupported approval action: {action!r}")

    return approval


def _make_deliver_node(audit_log: ApprovalAuditLog | None = None) -> Any:
    def deliver(state: RunState) -> Any:
        commits = deliver_approved_package(
            state["ws"],
            state["package"],
            push=state.get("push", False),
        )
        if audit_log is not None:
            audit_log.record(
                "COMMITTED",
                run_id=str(state.get("run_id", "")),
                user=str(state.get("decision", {}).get("user", "")),
                tree_hash=str(state["package"].get("tree", "")),
                detail=f"{len(commits)} commit(s)",
            )
        return {"commits": commits, "status": "COMPLETED"}

    return deliver


def build_approval_graph(
    *,
    client: ModelClient,
    settings: Settings,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    command_runner: CommandRunner | None = None,
    max_attempts: int = 3,
    audit_log: ApprovalAuditLog | None = None,
) -> Any:
    """Build verification pipeline pausing at `approval` until human resume."""
    graph = StateGraph(RunState)
    graph.add_node(
        "analyze",
        _make_analyze_node(
            client=client,
            settings=settings,
            record_baseline=True,
            command_runner=command_runner,
        ),
    )
    graph.add_node("plan", _make_plan_node(client=client, settings=settings))
    graph.add_node("implement", _make_implement_node(client=client, settings=settings))
    graph.add_node(
        "check",
        _make_check_node(
            client=client,
            settings=settings,
            command_runner=command_runner,
            max_attempts=max_attempts,
        ),
    )
    graph.add_node("package", _make_package_node(audit_log))
    graph.add_node("approval", _make_approval_node(audit_log))
    graph.add_node("deliver", _make_deliver_node(audit_log))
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
        lambda s: {
            "AWAITING_APPROVAL": "package",
            "REPAIR": "implement",
        }.get(s.get("status", ""), END),
        ["package", "implement", END],
    )
    graph.add_edge("package", "approval")
    graph.add_conditional_edges(
        "approval",
        lambda s: {
            "APPROVED": "deliver",
            "REPAIR": "implement",
        }.get(s.get("status", ""), END),
        ["deliver", "implement", END],
    )
    graph.add_edge("deliver", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())
