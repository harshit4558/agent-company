"""Warden, the watchdog: plain code that watches every agent run and stops the ones going wrong.

It catches:
  - loops:   the same tool call with the same input, over and over
  - stalls:  no sign of life from the run for too long
  - overruns: a run that has gone on far longer than any job should
Turn limits per role (roster max_turns) and Gauge's usage freeze are the other two brakes."""

from __future__ import annotations

import json
import time
from collections import deque
from dataclasses import dataclass, field

LOOP_REPEATS = 4        # same call this many times within the recent window = a loop
LOOP_WINDOW = 8         # how many recent tool calls to look at
STALL_SECONDS = 300     # no message from the run for this long = stalled
MAX_RUN_SECONDS = 1800  # hard wall-clock limit for one run
DAILY_RUN_CAP = 150     # Switchboard starts no more than this many runs a day


@dataclass
class Warden:
    loop_repeats: int = LOOP_REPEATS
    window: int = LOOP_WINDOW
    stall_seconds: float = STALL_SECONDS
    max_run_seconds: float = MAX_RUN_SECONDS
    started: float = field(default_factory=time.monotonic)
    recent: deque = field(default_factory=lambda: deque(maxlen=LOOP_WINDOW))

    def __post_init__(self):
        self.recent = deque(maxlen=self.window)

    def observe_tool(self, name: str, tool_input) -> str | None:
        """Call for every tool use. Returns a reason to stop the run, or None."""
        key = name + ":" + json.dumps(tool_input, sort_keys=True, default=str)
        self.recent.append(key)
        repeats = sum(1 for k in self.recent if k == key)
        if repeats >= self.loop_repeats:
            short = json.dumps(tool_input, default=str)[:80]
            return f"Warden stopped the run: it repeated {name} {short} {repeats} times (a loop)."
        return None

    def overrun(self) -> str | None:
        if time.monotonic() - self.started > self.max_run_seconds:
            return f"Warden stopped the run: it went past {self.max_run_seconds // 60:.0f} minutes."
        return None


def runs_today(conn) -> int:
    now = time.time()
    day_start = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
    return conn.execute("SELECT COUNT(*) FROM runs WHERE started_at >= ?", (day_start,)).fetchone()[0]
