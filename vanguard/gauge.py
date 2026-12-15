"""Gauge, the meter: reads the Pro usage window and tells Switchboard how freely it may run agents."""

from __future__ import annotations

import time
from dataclasses import dataclass

SLOW_AT = 0.60    # above this: only reviews, QA and retries of started work
FREEZE_AT = 0.80  # above this: start nothing new until the window resets


@dataclass
class Reading:
    five_hour: float | None
    five_hour_resets: float | None
    seven_day: float | None
    seven_day_resets: float | None
    status: str | None
    ts: float


@dataclass
class Verdict:
    level: str  # "go" | "slow" | "freeze"
    reason: str
    until: float | None = None


def record(conn, raw: dict) -> None:
    """Store a reading from a RateLimitEvent's raw payload."""
    win = raw.get("unifiedWindows") or {}
    five, seven = win.get("five_hour") or {}, win.get("seven_day") or {}
    conn.execute(
        """INSERT INTO usage_snapshots (ts, five_hour, five_hour_resets, seven_day, seven_day_resets, status)
           VALUES (?,?,?,?,?,?)""",
        (time.time(), five.get("utilization"), five.get("resetsAt") or raw.get("resetsAt"),
         seven.get("utilization"), seven.get("resetsAt"), raw.get("status")),
    )


def latest(conn) -> Reading | None:
    row = conn.execute("SELECT * FROM usage_snapshots ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return None
    d = dict(row)
    d.pop("id")
    return Reading(**d)


def verdict(conn, now: float | None = None, slow_at: float = SLOW_AT, freeze_at: float = FREEZE_AT) -> Verdict:
    now = now or time.time()
    r = latest(conn)
    if r is None:
        return Verdict("go", "no usage reading yet")
    if r.five_hour_resets and now >= r.five_hour_resets:
        return Verdict("go", "the 5-hour window has reset since the last reading")
    if r.status == "rejected":
        return Verdict("freeze", "usage limit reached", r.five_hour_resets)
    if r.seven_day is not None and r.seven_day >= 0.95:
        return Verdict("freeze", f"weekly window at {r.seven_day:.0%}", r.seven_day_resets)
    u = r.five_hour
    if u is None:
        return Verdict("go", "window size unknown")
    if u >= freeze_at:
        return Verdict("freeze", f"5-hour window at {u:.0%}", r.five_hour_resets)
    if u >= slow_at:
        return Verdict("slow", f"5-hour window at {u:.0%}: finishing work only")
    return Verdict("go", f"5-hour window at {u:.0%}")
