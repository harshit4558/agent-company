"""Comms: you talk to the crew in channels and DMs. A message from you wakes the agent you @mention
(or Echo, the front desk) for a short read-only run that answers you.

Only the user starts conversations, so agents can never ping-pong with each other (no chat loops)."""

from __future__ import annotations

import re
import time

from . import board
from .db import event

DEFAULT_CHANNEL = "#hq"
HISTORY = 12  # messages of context given to the replying agent


def post(conn, channel: str, sender: str, text: str, ticket_id: int | None = None) -> int:
    cur = conn.execute("INSERT INTO messages (ts, channel, sender, text, ticket_id) VALUES (?,?,?,?,?)",
                       (time.time(), channel, sender, text[:8000], ticket_id))
    return cur.lastrowid


def recent(conn, channel: str, limit: int = 50, after_id: int = 0) -> list[dict]:
    rows = conn.execute("SELECT * FROM messages WHERE channel=? AND id>? ORDER BY id DESC LIMIT ?",
                        (channel, after_id, limit)).fetchall()
    return [dict(r) for r in reversed(rows)]


def channels(conn, roster) -> list[str]:
    return [DEFAULT_CHANNEL] + [f"@{a.id}" for a in roster.agents.values()]


def who_answers(text: str, channel: str, roster) -> str:
    if channel.startswith("@") and channel[1:] in roster.agents:
        return channel[1:]
    by_name = {a.name.lower(): a.id for a in roster.agents.values()}
    for m in re.findall(r"@([A-Za-z]+)", text):
        key = m.lower()
        if key in roster.agents:
            return key
        if key in by_name:
            return by_name[key]
    return "echo"


def user_says(conn, roster, text: str, channel: str = DEFAULT_CHANNEL, project=None) -> board.Ticket:
    text = text.strip()
    if not text:
        raise ValueError("empty message")
    projects = board.list_projects(conn)
    project = project or (projects[0] if projects else None)
    if project is None:
        raise ValueError("Add a project first (hq project add <folder>): agents answer in a project's context.")
    agent_id = who_answers(text, channel, roster)
    agent = roster.get(agent_id)
    msg_id = post(conn, channel, "user", text)
    t = board.add_ticket(conn, project, f"Chat: {text[:50]}", agent.role, kind="chat", goal=text,
                         assignee=agent.id, needs_review=False, priority=10, actor="you")
    conn.execute("UPDATE messages SET ticket_id=? WHERE id=?", (t.id, msg_id))
    return t


def channel_of(conn, ticket_id: int) -> str:
    row = conn.execute("SELECT channel FROM messages WHERE ticket_id=? ORDER BY id LIMIT 1", (ticket_id,)).fetchone()
    return row["channel"] if row else DEFAULT_CHANNEL


def reply(conn, ticket_id: int, agent_id: str, text: str) -> None:
    ch = channel_of(conn, ticket_id)
    post(conn, ch, agent_id, text, ticket_id)
    event(conn, "chat", agent_id, f"replied in {ch}: {text.splitlines()[0][:100] if text else ''}", ticket_id)


CHAT_RULES = """\
How to answer:
- Reply to the user in your own voice: short, plain words, 1-6 sentences. Your reply goes in `summary`.
- You are read-only here: you may look at the code to answer, but change nothing.
- If the message asks for real work (building, fixing, changing something), don't do it. Say it's going
  to Rook for planning, and put a one-line description of the work in follow_ups.
- Set outcome "done", verdict "N/A"."""
