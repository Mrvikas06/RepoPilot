"""Interactive terminal approval command for RepoPilot runs."""

import argparse
import getpass
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from langgraph.types import Command

from repopilot.agents.client import ModelClient, OpenAIModelClient
from repopilot.config import Settings, get_settings
from repopilot.graph.pipeline import build_approval_graph
from repopilot.verify.runner import CommandRunner


def run_terminal_approval(
    ws: str | Path,
    check_command: str,
    *,
    client: ModelClient,
    settings: Settings,
    image: str = "",
    push: bool = False,
    command_runner: CommandRunner | None = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    user: str | None = None,
) -> dict[str, Any]:
    """Run the approval pipeline interactively in the terminal."""
    run_id = uuid.uuid4().hex[:8]
    app = build_approval_graph(
        client=client,
        settings=settings,
        command_runner=command_runner,
    )
    cfg = {"configurable": {"thread_id": run_id}, "recursion_limit": 100}
    out: dict[str, Any] = app.invoke(
        {
            "run_id": run_id,
            "repo": Path(ws).resolve().name,
            "ws": str(ws),
            "checks": {"tests": check_command},
            "image": image,
            "push": push,
        },
        cfg,
    )

    reviewer_user = user or getpass.getuser()
    while "__interrupt__" in out:
        pkg = out["__interrupt__"][0].value
        output_fn(pkg["diff"])
        output_fn(str(pkg["commits"]))
        choice = input_fn("approve / changes / reject: ").strip().lower()
        if choice == "approve":
            decision: dict[str, Any] = {**pkg, "action": "approve", "user": reviewer_user}
        elif choice == "changes":
            decision = {"action": "request_changes", "feedback": input_fn("feedback: ")}
        else:
            decision = {"action": "reject", "user": reviewer_user}
        out = app.invoke(Command(resume=decision), cfg)

    output_fn(f"status={out.get('status')} commits={out.get('commits', [])}")
    return out


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for interactive terminal review and approval."""
    parser = argparse.ArgumentParser(description="Run RepoPilot with terminal approval.")
    parser.add_argument("workspace", help="Path to a clean local Git repository clone.")
    parser.add_argument("check", help="Verification command to run on isolated copies.")
    parser.add_argument("--image", default="", help="Optional Docker sandbox image.")
    parser.add_argument("--push", action="store_true", help="Push approved branch to origin.")
    args = parser.parse_args(argv)

    settings = get_settings()
    client = OpenAIModelClient(settings)
    run_terminal_approval(
        args.workspace,
        args.check,
        client=client,
        settings=settings,
        image=args.image,
        push=args.push,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
