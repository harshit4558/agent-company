"""Read-only views of the company for the TUI. Plain functions over SQLite, so they are easy to test."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from .. import board, gauge, paths
from ..roster import Agent, Roster

GLYPH = {"working": "◉", "reviewing": "◐", "waiting": "◌", "idle": "○", "failed": "✗", "frozen": "⏸"}
STATUS_WORD = {"working": "jacked in", "reviewing": "reviewing", "waiting": "needs you", "idle": "offline",
               "failed": "flatlined", "frozen": "frozen"}


@dataclass
class CrewRow:
    agent: Agent
    status: str           # key of GLYPH
    ticket_id: int | None
    doing: str


@dataclass
class AgentStats:
    jobs: int = 0
    succeeded: int = 0
    first_try: int = 0
    first_try_of: int = 0
    avg_turns: float = 0.0
    tokens: int = 0
    share: float = 0.0
    last10: list[bool] = field(default_factory=list)
    activity14: list[int] = field(default_factory=list)
    achievements: list[tuple[str, bool]] = field(default_factory=list)
    skills: list[tuple[str, int]] = field(default_factory=list)
    linked: list[tuple[str, int]] = field(default_factory=list)
    recent: list[dict] = field(default_factory=list)
    current: dict | None = None


def crew(conn, roster: Roster) -> list[CrewRow]:
    frozen = paths.paused_flag().exists()
    running = {r["agent_id"]: r for r in conn.execute(
        "SELECT r.agent_id, r.ticket_id, t.title, t.kind FROM runs r JOIN tickets t ON t.id = r.ticket_id "
        "WHERE r.status='running' ORDER BY r.id")}
    waiting = {r["asked_by"] for r in conn.execute("SELECT asked_by FROM approvals WHERE state='pending'")}
    last_error = {r["agent_id"] for r in conn.execute(
        "SELECT agent_id FROM runs WHERE id IN (SELECT MAX(id) FROM runs GROUP BY agent_id) AND status='error'")}
    rows = []
    for a in roster.agents.values():
        if a.id in running:
            r = running[a.id]
            status = "reviewing" if r["kind"] == "review" else "working"
            rows.append(CrewRow(a, status, r["ticket_id"], f"#{r['ticket_id']} {r['title']}"))
        elif a.id in waiting:
            rows.append(CrewRow(a, "waiting", None, "needs your OK"))
        elif frozen:
            rows.append(CrewRow(a, "frozen", None, "frozen"))
        elif a.id in last_error:
            rows.append(CrewRow(a, "failed", None, "last run failed"))
        else:
            rows.append(CrewRow(a, "idle", None, "offline"))
    order = {"working": 0, "reviewing": 1, "waiting": 2, "failed": 3, "frozen": 4, "idle": 5}
    return sorted(rows, key=lambda r: (order[r.status], list(roster.agents).index(r.agent.id)))


def board_counts(conn) -> dict[str, int]:
    counts = {s: 0 for s in board.STATES}
    for row in conn.execute("SELECT state, COUNT(*) n FROM tickets GROUP BY state"):
        counts[row["state"]] = row["n"]
    return counts


def usage(conn) -> gauge.Reading | None:
    return gauge.latest(conn)


def pending_approvals(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM approvals WHERE state='pending'").fetchone()[0]


def events(conn, after_id: int = 0, limit: int = 50) -> list[dict]:
    rows = conn.execute("SELECT * FROM events WHERE id > ? ORDER BY id DESC LIMIT ?", (after_id, limit)).fetchall()
    return [dict(r) for r in reversed(rows)]


def runs_today(conn) -> tuple[int, int, list[int]]:
    """(runs today, tickets done today, runs per hour for the last 12 hours)."""
    now = time.time()
    day_start = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
    n_runs = conn.execute("SELECT COUNT(*) FROM runs WHERE started_at >= ?", (day_start,)).fetchone()[0]
    n_done = conn.execute("SELECT COUNT(*) FROM tickets WHERE state='done' AND updated_at >= ?",
                          (day_start,)).fetchone()[0]
    hours = [0] * 12
    for (ts,) in conn.execute("SELECT started_at FROM runs WHERE started_at >= ?", (now - 12 * 3600,)):
        hours[min(11, int((ts - (now - 12 * 3600)) // 3600))] += 1
    return n_runs, n_done, hours


def current_log(conn, agent_id: str | None = None) -> Path | None:
    """Log file of the agent's running run, else its latest run, else the latest run of anyone."""
    q = "SELECT log_path FROM runs {} ORDER BY (status='running') DESC, id DESC LIMIT 1"
    row = conn.execute(q.format("WHERE agent_id=?"), (agent_id,)).fetchone() if agent_id else None
    row = row or conn.execute(q.format("")).fetchone()
    return Path(row["log_path"]) if row and row["log_path"] else None


def read_log(path: Path, offset: int = 0) -> tuple[list[dict], int]:
    """New JSON lines from a run log since byte `offset`."""
    if not path or not path.exists():
        return [], offset
    with path.open("rb") as f:
        f.seek(offset)
        data = f.read()
    end = data.rfind(b"\n") + 1  # only whole lines
    out = []
    for line in data[:end].splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out, offset + end


ACHIEVEMENTS = [
    ("First Merge", lambda s: s["merged"] >= 1),
    ("Ten Jobs", lambda s: s["jobs"] >= 10),
    ("Ten Clean Reviews", lambda s: s["accepts"] >= 10),
    ("Bug Squasher", lambda s: s["rescues"] >= 1),
    ("Flawless Five", lambda s: s["streak"] >= 5),
]


def agent_stats(conn, roster: Roster, agent_id: str) -> AgentStats:
    st = AgentStats()
    runs = [dict(r) for r in conn.execute(
        "SELECT r.*, t.title, t.kind, t.state AS tstate, t.role FROM runs r JOIN tickets t ON t.id=r.ticket_id "
        "WHERE r.agent_id=? ORDER BY r.id", (agent_id,))]
    finished = [r for r in runs if r["status"] != "running"]
    ok = [r for r in finished if r["report"] and json.loads(r["report"])["outcome"] == "done"]
    st.jobs = len(finished)
    st.succeeded = len(ok)
    total_tokens = conn.execute(
        "SELECT COALESCE(SUM(input_tokens+cache_write+cache_read+output_tokens),0) FROM runs").fetchone()[0]
    st.tokens = sum((r["input_tokens"] or 0) + (r["cache_write"] or 0) + (r["cache_read"] or 0)
                    + (r["output_tokens"] or 0) for r in finished)
    st.share = st.tokens / total_tokens if total_tokens else 0.0
    st.avg_turns = sum(r["turns"] or 0 for r in finished) / len(finished) if finished else 0.0
    st.last10 = [r in ok for r in finished[-10:]]
    now = time.time()
    st.activity14 = [0] * 14
    for r in finished:
        d = int((now - r["started_at"]) // 86400)
        if 0 <= d < 14:
            st.activity14[13 - d] += 1
    # first-try: tickets this agent worked on whose first run by anyone was this agent and succeeded
    tickets = {r["ticket_id"] for r in finished}
    for tid in tickets:
        first = conn.execute("SELECT agent_id, report FROM runs WHERE ticket_id=? ORDER BY id LIMIT 1", (tid,)).fetchone()
        if first and first["agent_id"] == agent_id:
            st.first_try_of += 1
            if first["report"] and json.loads(first["report"])["outcome"] == "done":
                st.first_try += 1
    streak = 0
    for good in reversed(st.last10):
        if not good:
            break
        streak += 1
    merged = sum(1 for r in ok if r["kind"] in ("build", "qa") and r["tstate"] == "done")
    accepts = sum(1 for r in ok if r["kind"] == "review" and json.loads(r["report"])["verdict"] == "ACCEPT")
    rescues = sum(1 for r in ok if conn.execute(
        "SELECT COUNT(*) FROM runs WHERE ticket_id=? AND agent_id!=? AND id<?",
        (r["ticket_id"], agent_id, r["id"])).fetchone()[0] and r["kind"] != "review")
    facts = {"merged": merged, "jobs": st.jobs, "accepts": accepts, "rescues": rescues, "streak": streak}
    st.achievements = [(name, rule(facts)) for name, rule in ACHIEVEMENTS]
    # skills: level = number of finished jobs of each kind (capped at 10)
    kinds: dict[str, int] = {}
    for r in ok:
        label = {"build": "building", "review": "reviewing", "qa": "testing"}.get(r["kind"], r["kind"])
        kinds[label] = kinds.get(label, 0) + 1
    st.skills = sorted(((k, min(10, v)) for k, v in kinds.items()), key=lambda x: -x[1])
    # linked: who else worked on the same tickets (or their reviews)
    links: dict[str, int] = {}
    for tid in tickets:
        related = conn.execute(
            "SELECT DISTINCT agent_id FROM runs WHERE (ticket_id=? OR ticket_id IN "
            "(SELECT id FROM tickets WHERE review_of=?) OR ticket_id=(SELECT review_of FROM tickets WHERE id=?)) "
            "AND agent_id != ?", (tid, tid, tid, agent_id)).fetchall()
        for (other,) in related:
            links[other] = links.get(other, 0) + 1
    st.linked = sorted(links.items(), key=lambda x: -x[1])[:3]
    st.recent = [{"ticket": r["ticket_id"], "title": r["title"], "ok": r in ok, "turns": r["turns"] or 0,
                  "state": r["tstate"]} for r in finished[-5:]][::-1]
    cur = [r for r in runs if r["status"] == "running"]
    if cur:
        a = roster.agents.get(agent_id)
        st.current = {"ticket": cur[-1]["ticket_id"], "title": cur[-1]["title"],
                      "max_turns": a.max_turns if a else 0}
    return st


def lessons(agent_id: str, limit: int = 3) -> list[str]:
    f = paths.memory_dir() / "roles" / f"{agent_id}.md"
    if not f.exists():
        return []
    return [line.lstrip("-• ").strip() for line in f.read_text(encoding="utf-8").splitlines()
            if line.strip().startswith(("-", "•"))][:limit]


# ---------- ledger ----------

TOKENS_SQL = "COALESCE(SUM(input_tokens + cache_write + cache_read + output_tokens), 0)"


def ledger_by(conn, column: str) -> list[dict]:
    assert column in ("agent_id", "model")
    rows = conn.execute(
        f"""SELECT {column} AS key, COUNT(*) AS runs, {TOKENS_SQL} AS tokens,
                   COALESCE(SUM(output_tokens),0) AS out, COALESCE(SUM(cache_read),0) AS cached,
                   COALESCE(AVG(turns),0) AS turns, COALESCE(SUM(cost_estimate),0) AS cost,
                   SUM(status='error') AS errors
            FROM runs WHERE status != 'running' GROUP BY {column} ORDER BY tokens DESC""").fetchall()
    return [dict(r) for r in rows]


def ledger_days(conn, days: int = 14) -> list[int]:
    now = time.time()
    out = [0] * days
    for ts, tok in conn.execute(f"SELECT started_at, input_tokens + cache_write + cache_read + output_tokens "
                                f"FROM runs WHERE started_at >= ?", (now - days * 86400,)):
        d = int((now - ts) // 86400)
        if 0 <= d < days:
            out[days - 1 - d] += tok or 0
    return out


def window_history(conn, limit: int = 60) -> list[float]:
    rows = conn.execute("SELECT five_hour FROM usage_snapshots WHERE five_hour IS NOT NULL "
                        "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [r[0] for r in reversed(rows)]


def top_tickets(conn, n: int = 6) -> list[dict]:
    rows = conn.execute(
        f"""SELECT t.id, t.title, t.state, COUNT(r.id) AS runs, {TOKENS_SQL} AS tokens
            FROM runs r JOIN tickets t ON t.id = r.ticket_id GROUP BY t.id ORDER BY tokens DESC LIMIT ?""",
        (n,)).fetchall()
    return [dict(r) for r in rows]
