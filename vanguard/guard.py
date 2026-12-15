"""The tool guard: decides, for every tool call an agent makes, whether it may run.

This is a seatbelt against mistakes, not a sandbox: it reads tool inputs and command lines,
so a script an agent writes and then runs is not inspected line by line."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path

ASK_INSTEAD = "If the job really needs this, put it in needs_from_human and finish your report."

SECRET_PATTERNS = [
    re.compile(p, re.I)
    for p in (r"(^|/)\.env(\.|$)", r"\.pem$", r"\.key$", r"(^|/)id_(rsa|ed25519|ecdsa)", r"credentials",
              r"(^|/)\.ssh(/|$)", r"(^|/)\.aws(/|$)", r"(^|/)\.netrc$", r"secrets?\.(json|ya?ml|toml)$",
              r"(^|/)\.config/gh(/|$)", r"(^|/)\.claude(\.json|/)")
]

# Commands that need a human (or Switchboard), with the reason shown to the agent.
BASH_DENY: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bgit\s+push\b"), "pushing is the user's call"),
    (re.compile(r"\bgit\s+(merge|rebase|checkout|switch|reset\s+--hard|branch\s+-[dD]|worktree|remote|config)\b"),
     "Switchboard manages branches and merges"),
    (re.compile(r"\bgit\s+commit\b"), "Switchboard commits for you"),
    (re.compile(r"\b(pip|pip3|uv\s+(add|pip|tool)|npm\s+(i|install|add)|pnpm\s+add|yarn\s+add|brew|apt(-get)?|"
                r"cargo\s+install|go\s+install|gem\s+install|pipx)\b"), "installing packages needs the user's OK"),
    (re.compile(r"\bsudo\b"), "no sudo"),
    (re.compile(r"\brm\s+(-[a-zA-Z]*[rf][a-zA-Z]*\s+)+(/|~|\$HOME|\.\.)"), "deleting outside the work folder"),
    (re.compile(r"\b(curl|wget)\b[^|]*\|\s*(sh|bash|zsh|python)"), "piping downloads into a shell"),
    (re.compile(r"\bgh\s+(pr|repo|release|api)\b"), "GitHub actions need the user's OK"),
    (re.compile(r"(^|[;&|]\s*)cd\s+(/|~|\.\.)"), "stay inside your work folder"),
    (re.compile(r"\b(printenv|env)\b\s*($|[|;&])"), "printing the environment can leak secrets"),
]

# For read-only agents: Bash may only run commands that start with one of these.
READONLY_BASH_PREFIXES = (
    "git diff", "git log", "git show", "git status", "git blame", "git grep", "ls", "cat", "head", "tail", "wc",
    "grep", "rg", "find", "pytest", "python -m pytest", "python3 -m pytest", "uv run pytest",
    "uv run python -m pytest", "uv run python3 -m pytest", "make test", "make check", "npm test",
    "cargo test", "go test", "sed -n", "awk", "sort", "uniq", "diff", "file", "stat", "tree", "echo",
)


@dataclass
class Decision:
    allow: bool
    reason: str = ""


def _inside(path: str, root: Path) -> bool:
    try:
        p = Path(path)
        if not p.is_absolute():
            p = root / p
        p = p.resolve()
        return p == root or root in p.parents
    except (OSError, ValueError):
        return False


def _secret(path: str) -> bool:
    return any(pat.search(path) for pat in SECRET_PATTERNS)


def check(tool: str, args: dict, *, workdir: Path, readonly: bool, allowed_tools: tuple[str, ...],
          grants: tuple[str, ...] = ()) -> Decision:
    """`grants` are exact command prefixes the user approved for this ticket (`hq approve --allow ...`)."""
    root = workdir.resolve()
    if tool not in allowed_tools:
        return Decision(False, f"{tool} is not one of your tools.")

    if tool in ("Read", "Edit", "Write", "NotebookEdit"):
        path = args.get("file_path") or args.get("notebook_path") or ""
        if _secret(path):
            return Decision(False, f"{path} looks like a secret. {ASK_INSTEAD}")
        if tool != "Read" and readonly:
            return Decision(False, "You are read-only.")
        if tool != "Read" and not _inside(path, root):
            return Decision(False, f"{path} is outside your work folder {root}.")
        if tool == "Read" and not _inside(path, root):
            return Decision(False, f"Read only inside your work folder {root}.")
        return Decision(True)

    if tool in ("Grep", "Glob"):
        path = args.get("path") or str(root)
        if not _inside(path, root):
            return Decision(False, f"Search only inside your work folder {root}.")
        return Decision(True)

    if tool == "Bash":
        cmd = (args.get("command") or "").strip()
        if grants and any(cmd == g or cmd.startswith(g + " ") for g in grants) and not re.search(r"[;&|`$]", cmd):
            return Decision(True, "approved by the user")
        for pat, why in BASH_DENY:
            if pat.search(cmd):
                return Decision(False, f"Blocked: {why}. {ASK_INSTEAD}")
        if any(_secret(tok) for tok in _tokens(cmd)):
            return Decision(False, f"That command touches a secret file. {ASK_INSTEAD}")
        if readonly:
            parts = re.split(r"\s*(?:&&|\|\||;|\|)\s*", cmd)
            for part in parts:
                if part and not part.startswith(READONLY_BASH_PREFIXES):
                    return Decision(False, f"Read-only agents may not run: {part[:80]!r}")
            if re.search(r"(^|[^2&])>\s*[^&]|>>|\btee\b", cmd):
                return Decision(False, "Read-only agents may not write files (no > or tee).")
        return Decision(True)

    # Web tools etc.: allowed when listed for the role.
    return Decision(True)


def _tokens(cmd: str) -> list[str]:
    try:
        return shlex.split(cmd)
    except ValueError:
        return cmd.split()
