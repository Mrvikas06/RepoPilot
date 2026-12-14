"""python cli.py <clean-clone> "<test command>" <docker-image> [--push]"""
import getpass, sys, uuid
from pathlib import Path
from langgraph.types import Command
from graph import build

ws, test, image = sys.argv[1:4]
app = build(); cfg = {"configurable": {"thread_id": uuid.uuid4().hex[:8]}, "recursion_limit": 100}
out = app.invoke({"run_id": cfg["configurable"]["thread_id"], "repo": Path(ws).resolve().name, "ws": ws,
                  "checks": {"tests": test}, "image": image, "push": "--push" in sys.argv}, cfg)
while "__interrupt__" in out:
    p = out["__interrupt__"][0].value
    print(p["diff"], p["report"], p["commits"], sep="\n\n")
    a = input("approve / changes / reject: ").strip()
    if a == "approve":
        d = {**p, "action": "approve", "user": getpass.getuser()}
    elif a == "changes":
        d = {"action": "request_changes", "feedback": input("feedback: ")}
    else:
        d = {"action": "reject"}
    out = app.invoke(Command(resume=d), cfg)
print(out["status"], out.get("commits", ""))
