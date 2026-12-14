import subprocess, pytest
from langgraph.types import Command
import agents as A, core
from graph import build

def fake(name, data):
    return {"analyst": A.Analysis(summary="x", languages=["py"], frameworks=[], important_files=[]),
            "auditor": A.Audit(findings=[A.Finding(id="1", kind="bug", path="m.py", evidence="a-b", confirmed=True)]),
            "planner": A.Plan(tasks=[A.Task(id="1", instruction="fix", files=["m.py"], acceptance="adds", commit_message="Fix Addition")]),
            "engineer": A.Patch(edits=[A.Edit(path="m.py", content="def add(a,b): return a+b\n", delete=False)], notes=""),
            "reviewer": A.Review(verdict="APPROVED", issues=[])}[name]

def start(tmp_path):
    for c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", "-C", str(tmp_path), *c], check=True)
    (tmp_path / "m.py").write_text("def add(a,b): return a-b\n")
    core.git(tmp_path, "add", "-A"); core.git(tmp_path, "commit", "-qm", "init")
    app, cfg = build(fake), {"configurable": {"thread_id": "t"}}
    out = app.invoke({"run_id": "t", "repo": "r", "ws": str(tmp_path), "image": "",
                      "checks": {"t": "python3 -c 'import m; assert m.add(1,2)==3'"}}, cfg)
    return app, cfg, out["__interrupt__"][0].value

def count(p): return core.git(p, "rev-list", "--count", "--all")

def test_commits_only_after_approval(tmp_path):
    app, cfg, p = start(tmp_path)
    assert count(tmp_path) == "1"
    out = app.invoke(Command(resume={**p, "action": "approve", "user": "u"}), cfg)
    assert out["status"] == "COMPLETED" and count(tmp_path) == "2"

def test_edit_after_review_blocks_commit(tmp_path):
    app, cfg, p = start(tmp_path)
    (tmp_path / "evil.py").write_text("x")
    with pytest.raises(PermissionError):
        app.invoke(Command(resume={**p, "action": "approve", "user": "u"}), cfg)
    assert count(tmp_path) == "1"

def test_reject_and_bad_paths(tmp_path):
    app, cfg, _ = start(tmp_path)
    assert app.invoke(Command(resume={"action": "reject"}), cfg)["status"] == "REJECTED"
    for bad in ("../x", ".git/config", ".env"):
        with pytest.raises(PermissionError):
            core.safe(tmp_path, bad)
