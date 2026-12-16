"""Deterministic static checks that supplement LLM Auditor findings."""

import ast
from collections.abc import Mapping

from repopilot.agents.schemas import Finding


def find_unused_private_functions(files: Mapping[str, str]) -> list[Finding]:
    """Find private Python helper functions (`_name`) unreferenced across `files`."""
    all_text = "\n".join(files.values())
    findings: list[Finding] = []
    counter = 1

    for path, content in sorted(files.items()):
        if not path.endswith(".py"):
            continue
        try:
            tree = ast.parse(content, filename=path)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                if not name.startswith("_") or (name.startswith("__") and name.endswith("__")):
                    continue
                if all_text.count(name) == 1:
                    findings.append(
                        Finding(
                            id=f"DEAD-{counter}",
                            kind="cleanup",
                            path=path,
                            evidence=f"def {name} at line {node.lineno} has no references",
                            confirmed=True,
                        )
                    )
                    counter += 1
    return findings
