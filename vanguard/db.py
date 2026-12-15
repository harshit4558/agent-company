"""SQLite store: the single source of truth for the company (tickets, runs, usage, events)."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from . import paths

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    path        TEXT NOT NULL,
    main_branch TEXT NOT NULL DEFAULT 'main',
    check_cmd   TEXT,
    created_at  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER NOT NULL REFERENCES projects(id),
    kind        TEXT NOT NULL DEFAULT 'build',      -- build | review | qa | plan | research | chat
    title       TEXT NOT NULL,
    goal        TEXT NOT NULL DEFAULT '',
    done_when   TEXT NOT NULL DEFAULT '',
    role        TEXT NOT NULL,                       -- roster role key
    assignee    TEXT,                                -- agent id (set when it runs, or pinned)
    state       TEXT NOT NULL DEFAULT 'ready',
        -- backlog | ready | running | review | needs_approval | blocked | done | failed | cancelled
    priority    INTEGER NOT NULL DEFAULT 0,
    check_cmd   TEXT,
    write_scope TEXT,                                -- NULL = whole repo
    branch      TEXT,
    worktree    TEXT,
    review_of   INTEGER REFERENCES tickets(id),      -- for review tickets: the ticket under review
    attempts    INTEGER NOT NULL DEFAULT 0,
    feedback    TEXT,                                -- why the last attempt was sent back
    needs_review INTEGER NOT NULL DEFAULT 1,
    grants      TEXT,                                -- JSON list of command prefixes the user approved
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS tickets_state ON tickets(state);

CREATE TABLE IF NOT EXISTS deps (
    ticket_id   INTEGER NOT NULL REFERENCES tickets(id),
    depends_on  INTEGER NOT NULL REFERENCES tickets(id),
    PRIMARY KEY (ticket_id, depends_on)
);

CREATE TABLE IF NOT EXISTS runs (
    id            INTEGER PRIMARY KEY,
    ticket_id     INTEGER NOT NULL REFERENCES tickets(id),
    agent_id      TEXT NOT NULL,
    model         TEXT,
    status        TEXT NOT NULL DEFAULT 'running',   -- running | done | error | stopped
    started_at    REAL NOT NULL,
    ended_at      REAL,
    turns         INTEGER,
    input_tokens  INTEGER DEFAULT 0,
    cache_write   INTEGER DEFAULT 0,
    cache_read    INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    cost_estimate REAL DEFAULT 0,
    log_path      TEXT,
    report        TEXT,                              -- JSON
    error         TEXT
);
CREATE INDEX IF NOT EXISTS runs_ticket ON runs(ticket_id);

CREATE TABLE IF NOT EXISTS usage_snapshots (
    id               INTEGER PRIMARY KEY,
    ts               REAL NOT NULL,
    five_hour        REAL,
    five_hour_resets REAL,
    seven_day        REAL,
    seven_day_resets REAL,
    status           TEXT
);

CREATE TABLE IF NOT EXISTS approvals (
    id          INTEGER PRIMARY KEY,
    ticket_id   INTEGER REFERENCES tickets(id),
    asked_by    TEXT NOT NULL,
    what        TEXT NOT NULL,
    state       TEXT NOT NULL DEFAULT 'pending',     -- pending | approved | rejected
    answer      TEXT,
    created_at  REAL NOT NULL,
    decided_at  REAL
);

CREATE TABLE IF NOT EXISTS messages (
    id       INTEGER PRIMARY KEY,
    ts       REAL NOT NULL,
    channel  TEXT NOT NULL,
    sender   TEXT NOT NULL,
    text     TEXT NOT NULL,
    ticket_id INTEGER REFERENCES tickets(id)
);

CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY,
    ts        REAL NOT NULL,
    kind      TEXT NOT NULL,
    actor     TEXT NOT NULL,
    ticket_id INTEGER,
    text      TEXT NOT NULL
);
"""


def connect(path: Path | None = None) -> sqlite3.Connection:
    if path is None:
        paths.ensure()
        path = paths.db_path()
    conn = sqlite3.connect(path, timeout=30, isolation_level=None)  # autocommit; use `with tx(conn)` for groups
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tickets)")}
    if "grants" not in cols:
        conn.execute("ALTER TABLE tickets ADD COLUMN grants TEXT")


class tx:
    """`with tx(conn): ...` runs the block in one transaction."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def __enter__(self):
        self.conn.execute("BEGIN IMMEDIATE")
        return self.conn

    def __exit__(self, exc_type, *_):
        self.conn.execute("ROLLBACK" if exc_type else "COMMIT")
        return False


def event(conn: sqlite3.Connection, kind: str, actor: str, text: str, ticket_id: int | None = None) -> None:
    conn.execute(
        "INSERT INTO events (ts, kind, actor, ticket_id, text) VALUES (?,?,?,?,?)",
        (time.time(), kind, actor, ticket_id, text),
    )
