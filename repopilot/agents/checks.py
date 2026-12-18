"""Deterministic static checks that supplement LLM Auditor findings."""

import ast
import re
from collections.abc import Iterator, Mapping

from repopilot.agents.schemas import Finding


def _iter_python_asts(files: Mapping[str, str]) -> Iterator[tuple[str, ast.Module]]:
    """Yield `(path, ast_tree)` for valid Python files, skipping syntax errors."""
    for path, content in sorted(files.items()):
        if not path.endswith(".py"):
            continue
        try:
            yield path, ast.parse(content, filename=path)
        except SyntaxError:
            continue


def find_unused_private_functions(files: Mapping[str, str]) -> list[Finding]:
    """Find private Python helper functions (`_name`) unreferenced across `files`."""
    all_text = "\n".join(files.values())
    findings: list[Finding] = []
    counter = 1

    for path, tree in _iter_python_asts(files):
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            name = node.name
            if not name.startswith("_") or (name.startswith("__") and name.endswith("__")):
                continue
            occurrences = len(re.findall(rf"\b{re.escape(name)}\b", all_text))
            if occurrences == 1:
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


def _is_shell_true_call(node: ast.Call) -> bool:
    if isinstance(node.func, ast.Attribute) and node.func.attr in {
        "run",
        "Popen",
        "call",
        "check_call",
        "check_output",
    }:
        for kw in node.keywords:
            if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                return True
    return False


def find_security_issues(files: Mapping[str, str]) -> list[Finding]:
    """Detect high-risk Python calls (`eval`, `exec`, `shell=True`) as security findings."""
    findings: list[Finding] = []
    counter = 1

    for path, tree in _iter_python_asts(files):
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            evidence: str | None = None
            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                evidence = f"unsafe {node.func.id}() call at line {node.lineno}"
            elif _is_shell_true_call(node):
                evidence = f"subprocess call with shell=True at line {node.lineno}"
            if evidence is not None:
                findings.append(
                    Finding(
                        id=f"SEC-{counter}",
                        kind="security",
                        path=path,
                        evidence=evidence,
                        confirmed=True,
                    )
                )
                counter += 1
    return findings
