"""Orchestrator: baseline > analyze > plan > implement > verify > review > human approval > commit."""
import time
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
import core, agents

class S(TypedDict, total=False):
    run_id: str; repo: str; ws: str; base: str; checks: dict; image: str; push: bool
    baseline: dict; analysis: dict; findings: list; tasks: list; results: dict; review: dict
    attempts: int; feedback: str; package: dict; decision: dict; commits: list; status: str

def build(llm=agents.run_agent, checkpointer=None):
    ask = lambda name, data: llm(name, data).model_dump()

    def analyze(s):
        base = core.git(s["ws"], "rev-parse", "HEAD")
        if core.git(s["ws"], "status", "--porcelain"):
            raise RuntimeError("workspace must be a clean, disposable clone")
        repo = core.read_files(s["ws"])
        analysis = ask("analyst", repo)
        findings = ask("auditor", {**repo, "analysis": analysis})["findings"]
        return {"base": base, "baseline": core.verify(s["ws"], s["checks"], s.get("image")),
                "analysis": analysis, "findings": [f for f in findings if f["confirmed"]], "attempts": 0}

    def plan(s):
        tasks = ask("planner", {"analysis": s["analysis"], "findings": s["findings"]})["tasks"] if s["findings"] else []
        return {"tasks": tasks, "status": "PLANNED" if tasks else "NOTHING_TO_DO"}

    def implement(s):
        wanted = sorted({f for t in s["tasks"] for f in t["files"]} | set(changed(s)))
        repo = core.read_files(s["ws"], [f for f in wanted if (core.Path(s["ws"]) / f).exists()])
        patch = ask("engineer", {**repo, "tasks": s["tasks"], "feedback": s.get("feedback", ""),
                                 "results": s.get("results"), "review": s.get("review")})
        core.apply(s["ws"], patch["edits"], repo["files"])
        return {"attempts": s["attempts"] + 1}

    def changed(s):
        core.tree(s["ws"])
        return core.git(s["ws"], "diff", "--cached", "--name-only", "--no-renames", s["base"]).splitlines()

    def check(s):
        results = core.verify(s["ws"], s["checks"], s.get("image"))
        core.tree(s["ws"])
        diff = core.git(s["ws"], "diff", "--cached", s["base"])
        review = ask("reviewer", {"tasks": s["tasks"], "feedback": s.get("feedback", ""), "diff": diff,
                                  "results": results, "baseline": s["baseline"]})
        ok = (bool(diff) and bool(results) and all(v == "passed" for v in results.values())
              and review["verdict"].startswith("APPROVED")
              and not any(i["severity"] in ("high", "critical") for i in review["issues"]))
        return {"results": results, "review": review,
                "status": "AWAITING_APPROVAL" if ok else "REPAIR" if s["attempts"] < 3 else "FAILED"}

    def package(s):
        left, commits = set(changed(s)), []
        for t in s["tasks"]:
            files = sorted(left & set(t["files"])); left -= set(files)
            if files:
                words = t["commit_message"].split()[:3]
                commits.append({"message": " ".join(words), "files": files})
        if left:
            commits.append({"message": "Add Regression Tests" if all("test" in f for f in left) else "Update Files",
                            "files": sorted(left)})
        report = {"baseline": s["baseline"], "results": s["results"], "review": s["review"]}
        return {"package": {"run_id": s["run_id"], "repo": s["repo"], "base": s["base"], "tree": core.tree(s["ws"]),
                "commits": commits, "plan_hash": core.digest(commits), "report": report,
                "report_hash": core.digest(report), "expires": time.time() + 86400,
                "diff": core.git(s["ws"], "diff", "--cached", s["base"])}}

    def approval(s):
        d = interrupt(s["package"])  # graph stops here until a human resumes it
        if d["action"] == "approve":
            core.check_approval(d, s["package"])
            return {"decision": d, "status": "APPROVED"}
        if d["action"] == "request_changes":
            return {"feedback": d["feedback"], "attempts": 0, "status": "REPAIR"}
        return {"status": "REJECTED"}

    def deliver(s):
        return {"commits": core.commit(s["ws"], s["package"], s.get("push", False)), "status": "COMPLETED"}

    g = StateGraph(S)
    for f in (analyze, plan, implement, check, package, approval, deliver):
        g.add_node(f.__name__, f)
    g.add_edge(START, "analyze"); g.add_edge("analyze", "plan")
    g.add_conditional_edges("plan", lambda s: "implement" if s["tasks"] else END, ["implement", END])
    g.add_edge("implement", "check")
    g.add_conditional_edges("check", lambda s: {"AWAITING_APPROVAL": "package", "REPAIR": "implement"}.get(s["status"], END),
                            ["package", "implement", END])
    g.add_edge("package", "approval")
    g.add_conditional_edges("approval", lambda s: {"APPROVED": "deliver", "REPAIR": "implement"}.get(s["status"], END),
                            ["deliver", "implement", END])
    g.add_edge("deliver", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())
