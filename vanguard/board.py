"""The ticket board: projects, tickets, dependencies and state changes."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from .db import event, tx

STATES = ("backlog", "ready", "running", "review", "needs_approval", "blocked", "done", "failed", "cancelled")
FINISHED = ("done", "failed", "cancelled")


@dataclass
class Ticket:
    id: int
    project_id: int
    kind: str
    title: str
    goal: str
    done_when: str
    role: str
    assignee: str | None
    state: str
    priority: int
    check_cmd: str | None
    write_scope: list[str] | None
    branch: str | None
    worktree: str | None
    review_of: int | None
    attempts: int
    feedback: str | None
    needs_review: bool
    created_at: float
    updated_at: float

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Ticket":
        d = dict(row)
        d["write_scope"] = json.loads(d["write_scope"]) if d["write_scope"] else None
        d["needs_review"] = bool(d["needs_review"])
        return cls(**d)


@dataclass
class Project:
    id: int
    name: str
    path: str
    main_branch: str
    check_cmd: str | None
    created_at: float


# ---------- projects ----------

def add_project(conn, path: str | Path, name: str | None = None, check_cmd: str | None = None,
                main_branch: str | None = None) -> Project:
    p = Path(path).expanduser().resolve()
    if not (p / ".git").exists():
        raise ValueError(f"{p} is not a git repository")
    if main_branch is None:
        main_branch = subprocess.run(
            ["git", "-C", str(p), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    name = name or p.name
    conn.execute(
        "INSERT INTO projects (name, path, main_branch, check_cmd, created_at) VALUES (?,?,?,?,?)",
        (name, str(p), main_branch, check_cmd, time.time()),
    )
    event(conn, "project", "you", f"project {name} added ({p})")
    return get_project(conn, name)


def get_project(conn, key: int | str) -> Project:
    col = "id" if isinstance(key, int) else "name"
    row = conn.execute(f"SELECT * FROM projects WHERE {col}=?", (key,)).fetchone()
    if row is None:
        raise KeyError(f"no project {key!r}")
    return Project(**dict(row))


def list_projects(conn) -> list[Project]:
    return [Project(**dict(r)) for r in conn.execute("SELECT * FROM projects ORDER BY id")]


# ---------- tickets ----------

def add_ticket(conn, project: Project | int, title: str, role: str, *, goal: str = "", done_when: str = "",
               kind: str = "build", check_cmd: str | None = None, priority: int = 0,
               write_scope: list[str] | None = None, after: list[int] | None = None,
               review_of: int | None = None, assignee: str | None = None, needs_review: bool = True,
               state: str = "ready", actor: str = "you") -> Ticket:
    project_id = project if isinstance(project, int) else project.id
    now = time.time()
    with tx(conn):
        cur = conn.execute(
            """INSERT INTO tickets (project_id, kind, title, goal, done_when, role, assignee, state, priority,
                   check_cmd, write_scope, review_of, needs_review, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (project_id, kind, title, goal, done_when, role, assignee, state, priority, check_cmd,
             json.dumps(write_scope) if write_scope else None, review_of, int(needs_review), now, now),
        )
        tid = cur.lastrowid
        for dep in after or []:
            conn.execute("INSERT INTO deps (ticket_id, depends_on) VALUES (?,?)", (tid, dep))
        event(conn, "ticket", actor, f"#{tid} created: {title} [{role}]", tid)
    return get_ticket(conn, tid)


def get_ticket(conn, tid: int) -> Ticket:
    row = conn.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
    if row is None:
        raise KeyError(f"no ticket #{tid}")
    return Ticket.from_row(row)


def list_tickets(conn, states: tuple[str, ...] | None = None) -> list[Ticket]:
    if states:
        q = f"SELECT * FROM tickets WHERE state IN ({','.join('?' * len(states))}) ORDER BY id"
        rows = conn.execute(q, states)
    else:
        rows = conn.execute("SELECT * FROM tickets ORDER BY id")
    return [Ticket.from_row(r) for r in rows]


def deps_of(conn, tid: int) -> list[int]:
    return [r[0] for r in conn.execute("SELECT depends_on FROM deps WHERE ticket_id=? ORDER BY depends_on", (tid,))]


def deps_done(conn, tid: int) -> bool:
    row = conn.execute(
        """SELECT COUNT(*) FROM deps d JOIN tickets t ON t.id = d.depends_on
           WHERE d.ticket_id=? AND t.state != 'done'""",
        (tid,),
    ).fetchone()
    return row[0] == 0


def update(conn, tid: int, **fields) -> None:
    if "write_scope" in fields and fields["write_scope"] is not None:
        fields["write_scope"] = json.dumps(fields["write_scope"])
    if "needs_review" in fields:
        fields["needs_review"] = int(fields["needs_review"])
    if "state" in fields and fields["state"] not in STATES:
        raise ValueError(f"bad state {fields['state']!r}")
    fields["updated_at"] = time.time()
    cols = ", ".join(f"{k}=?" for k in fields)
    conn.execute(f"UPDATE tickets SET {cols} WHERE id=?", (*fields.values(), tid))


def set_state(conn, tid: int, state: str, actor: str = "switchboard", note: str | None = None) -> None:
    update(conn, tid, state=state)
    event(conn, "state", actor, f"#{tid} → {state}" + (f": {note}" if note else ""), tid)


def last_report(conn, tid: int) -> dict | None:
    row = conn.execute(
        "SELECT report FROM runs WHERE ticket_id=? AND report IS NOT NULL ORDER BY id DESC LIMIT 1", (tid,)
    ).fetchone()
    return json.loads(row[0]) if row else None
