"""The crew: loads roster.toml and builds each agent's (byte-stable, cache-friendly) system prompt."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROSTER_FILE = Path(__file__).with_name("roster.toml")


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    title: str
    role: str
    emblem: str
    handle: str
    model: str
    tools: tuple[str, ...]
    max_turns: int
    voice: str
    line: str
    job: str
    readonly: bool = False
    escalate: str | None = None

    @property
    def writes(self) -> bool:
        return not self.readonly and any(t in self.tools for t in ("Edit", "Write"))


@dataclass(frozen=True)
class Daemon:
    id: str
    name: str
    emblem: str
    handle: str
    line: str


@dataclass(frozen=True)
class Roster:
    agents: dict[str, Agent]
    daemons: dict[str, Daemon] = field(default_factory=dict)

    def for_role(self, role: str) -> list[Agent]:
        return [a for a in self.agents.values() if a.role == role]

    def get(self, agent_id: str) -> Agent:
        return self.agents[agent_id]


def parse(data: dict) -> Roster:
    agents = {}
    for a in data.get("agent", []):
        a = dict(a)
        a["tools"] = tuple(a.get("tools", ()))
        agents[a["id"]] = Agent(**a)
    daemons = {d["id"]: Daemon(**d) for d in data.get("daemon", [])}
    for a in agents.values():
        if a.escalate and a.escalate not in agents:
            raise ValueError(f"{a.id}: escalates to unknown agent {a.escalate!r}")
    return Roster(agents, daemons)


@lru_cache(maxsize=1)
def load(path: Path = ROSTER_FILE) -> Roster:
    return parse(tomllib.loads(path.read_text(encoding="utf-8")))


BASE_RULES = """\
Rules:
- Work only on the job in the brief. Anything else you notice goes in follow_ups.
- Stay inside your working folder. Never push, switch branches, merge, delete branches, install packages,
  or read secrets (.env files, keys, tokens). If the job needs one of those, explain it in needs_from_human and stop.
- Do not commit: Switchboard commits your changes for you.
- Keep tool output small: use head, tail or grep instead of printing whole files or logs.
- Report honestly. outcome "done" means you ran the check yourself and it passed; otherwise say what is left.
- Personality belongs in at most the first sentence of your summary. Everything else stays plain and factual."""

READONLY_RULE = "- You are read-only: you may read files and run commands that do not change anything, but never edit files."


def system_prompt(agent: Agent) -> str:
    """Identical text for every run of the same agent, so it is served from the prompt cache."""
    parts = [
        f"You are {agent.name}, {agent.title} at Vanguard, an AI software company that works in the terminal.",
        f"Personality: {agent.voice}",
        f"Your job: {agent.job}",
        BASE_RULES,
    ]
    if agent.readonly:
        parts.append(READONLY_RULE)
    parts.append("Each job comes as a brief. Finish by returning the report in the required structured format.")
    return "\n\n".join(parts)
