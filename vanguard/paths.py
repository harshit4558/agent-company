"""Where the company keeps its state. Override the root with VANGUARD_HOME (tests do)."""

from __future__ import annotations

import os
from pathlib import Path


def home() -> Path:
    return Path(os.environ.get("VANGUARD_HOME", Path.home() / ".vanguard")).expanduser()


def db_path() -> Path:
    return home() / "company.db"


def runs_dir() -> Path:
    return home() / "runs"


def worktrees_dir() -> Path:
    return home() / "worktrees"


def memory_dir() -> Path:
    return home() / "memory"


def paused_flag() -> Path:
    return home() / "PAUSED"


def engine_lock() -> Path:
    return home() / "engine.lock"


def ensure() -> Path:
    for d in (home(), runs_dir(), worktrees_dir(), memory_dir()):
        d.mkdir(parents=True, exist_ok=True)
    return home()


def engine_log() -> Path:
    return home() / "engine.log"
