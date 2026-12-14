"""Deterministic services: files, verification, approval, git. No LLM here."""
import hashlib, json, os, shutil, subprocess, tempfile, time
from pathlib import Path

SECRET = (".env", ".pem", ".key", "id_rsa", "credentials")
MAX_CHARS = 200_000  # ponytail: whole-repo prompt cap; add tree-sitter retrieval for big repos

def git(ws, *args):
    cmd = ["git", "-c", "core.hooksPath=/dev/null", "-C", str(ws), *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()

def safe(ws, rel):
    root = Path(ws).resolve(); p = (root / rel).resolve()
    if not p.is_relative_to(root) or ".git" in p.relative_to(root).parts or any(s in p.name for s in SECRET):
        raise PermissionError(f"blocked path: {rel}")
    return p

def read_files(ws, only=None):
    out, used, skipped = {}, 0, []
    for rel in (only if only is not None else git(ws, "ls-files").splitlines()):
        try:
            text = safe(ws, rel).read_text()
        except (PermissionError, OSError, UnicodeDecodeError):
            skipped.append(rel); continue
        if used + len(text) > MAX_CHARS:
            skipped.append(rel); continue
        out[rel] = text; used += len(text)
    return {"files": out, "not_shown": skipped}

def apply(ws, edits, shown):
    for e in edits:
        p = safe(ws, e["path"])
        if p.exists() and e["path"] not in shown:
            raise PermissionError(f"engineer never saw {e['path']}")
        if e["delete"]:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(e["content"])

def verify(ws, checks, image):
    """checks: {name: command}, set by the user, never by the repo or an agent."""
    results = {}
    for name, command in checks.items():
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "w"
            shutil.copytree(ws, copy, symlinks=True, ignore=shutil.ignore_patterns(".git", ".env*"))
            if image:
                cmd = ["docker", "run", "--rm", "--network=none", "--memory=1g", "--cpus=1", "--pids-limit=256",
                       "--cap-drop=ALL", "--security-opt=no-new-privileges", f"--user={os.getuid()}:{os.getgid()}",
                       "-v", f"{copy}:/w", "-w", "/w", image, "sh", "-c", command]
            else:  # trusted fixtures only
                cmd = ["sh", "-c", command]
            try:
                code = subprocess.run(cmd, cwd=copy, capture_output=True, timeout=600).returncode
                results[name] = "passed" if code == 0 else "inconclusive" if code in (125, 126, 127) else "failed"
            except (subprocess.TimeoutExpired, FileNotFoundError):
                results[name] = "inconclusive"  # ponytail: a timed-out container may linger; kill by name in prod
    return results

def tree(ws):
    git(ws, "add", "-A")
    return git(ws, "write-tree")  # content hash of the change set, without committing

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

def check_approval(decision, package):
    for k in ("run_id", "repo", "base", "tree", "plan_hash", "report_hash"):
        if decision.get(k) != package[k]:
            raise PermissionError(f"stale or mismatched approval: {k}")
    if not decision.get("user") or time.time() > package["expires"]:
        raise PermissionError("approval unauthenticated or expired")

def commit(ws, package, push=False):
    if tree(ws) != package["tree"] or git(ws, "rev-parse", "HEAD") != package["base"]:
        raise PermissionError("workspace changed after review")
    branch = f"repopilot/{package['run_id']}"
    git(ws, "switch", "-c", branch); git(ws, "reset", "-q")
    for c in package["commits"]:
        git(ws, "add", "-A", "--", *c["files"]); git(ws, "commit", "-qm", c["message"])
    if git(ws, "rev-parse", "HEAD^{tree}") != package["tree"]:
        raise RuntimeError("committed tree differs from approved tree; not pushing")
    if push:
        git(ws, "push", "origin", branch)  # auth comes from the host's git credential helper
    return git(ws, "log", "--format=%H %s", f"{package['base']}..HEAD").splitlines()
