"""Git plumbing: one worktree + branch per ticket; Switchboard commits, diffs and merges."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from . import paths


class GitError(RuntimeError):
    pass


def git(cwd: str | Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    if check and p.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed in {cwd}: {p.stderr.strip() or p.stdout.strip()}")
    return p


def slug(text: str, n: int = 32) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:n].rstrip("-") or "ticket"


def branch_name(ticket_id: int, title: str) -> str:
    return f"vanguard/{ticket_id}-{slug(title)}"


def create(repo: str | Path, ticket_id: int, title: str, base: str) -> tuple[str, Path]:
    """Create (or reuse) the ticket's worktree on its own branch cut from `base`."""
    branch = branch_name(ticket_id, title)
    wt = paths.worktrees_dir() / f"{Path(repo).name}-{ticket_id}"
    if wt.exists():
        return branch, wt
    wt.parent.mkdir(parents=True, exist_ok=True)
    exists = git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0
    if exists:
        git(repo, "worktree", "add", str(wt), branch)
    else:
        git(repo, "worktree", "add", "-b", branch, str(wt), base)
    return branch, wt


def remove(repo: str | Path, wt: str | Path) -> None:
    git(repo, "worktree", "remove", "--force", str(wt), check=False)


JUNK = ("__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".DS_Store", "*.pyc", "node_modules",
        ".venv")


def commit_all(wt: str | Path, message: str, author: str = "Vanguard <vanguard@localhost>") -> bool:
    """Commit everything in the worktree except caches and junk. Returns False if there was nothing to commit."""
    git(wt, "add", "-A", "--", ".", *(f":(exclude,glob)**/{j}" for j in JUNK), *(f":(exclude,glob)**/{j}/**" for j in JUNK))
    if git(wt, "diff", "--cached", "--quiet", check=False).returncode == 0:
        return False
    git(wt, "-c", "user.name=Vanguard", "-c", "user.email=vanguard@localhost",
        "commit", "-q", "--author", author, "-m", message)
    return True


def changed_files(wt: str | Path, base: str) -> list[str]:
    out = git(wt, "diff", "--name-only", f"{base}...HEAD").stdout
    return [line for line in out.splitlines() if line]


def diff(wt: str | Path, base: str, max_chars: int = 60_000) -> str:
    d = git(wt, "diff", "--stat", "--patch", f"{base}...HEAD").stdout
    if len(d) > max_chars:
        d = d[:max_chars] + f"\n... [diff truncated: {len(d) - max_chars} more characters; read the files directly]\n"
    return d


def run_check(wt: str | Path, cmd: str, timeout: int = 900) -> tuple[bool, str]:
    """Switchboard runs the ticket's check itself: the objective gate."""
    try:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTEST_ADDOPTS": (os.environ.get("PYTEST_ADDOPTS", "") + " -p no:cacheprovider").strip()}
        p = subprocess.run(cmd, shell=True, cwd=str(wt), capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return False, f"check timed out after {timeout}s"
    out = (p.stdout + p.stderr).strip()
    tail = "\n".join(out.splitlines()[-30:])
    return p.returncode == 0, tail


def merge(repo: str | Path, wt: str | Path, branch: str, main: str, message: str) -> None:
    """Bring the branch up to date with main inside its worktree, then fast-forward main to it.

    Only fast-forwards: main never gets a commit that was not first checked in the worktree.
    If main is checked out in the user's repo folder, git updates that folder too (and refuses
    if the user has conflicting uncommitted changes, which is the safe outcome)."""
    git(wt, "-c", "user.name=Vanguard", "-c", "user.email=vanguard@localhost",
        "merge", "--no-edit", "-q", main, "-m", f"Merge {main} into {branch}")
    head = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if head == main:
        git(repo, "merge", "--ff-only", "-q", branch)
    elif is_ancestor(repo, main, branch):
        git(repo, "branch", "-f", main, branch)
    else:
        raise GitError(f"{main} moved; cannot fast-forward")


def is_ancestor(repo: str | Path, a: str, b: str) -> bool:
    return git(repo, "merge-base", "--is-ancestor", a, b, check=False).returncode == 0
