"""Runs one agent on one brief: a fresh Claude Agent SDK session that ends when the report is in.

`Runner` is the interface; `SDKRunner` talks to Claude; tests use a fake with the same shape."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

import asyncio

from . import guard, report
from .warden import Warden
from .roster import Agent, system_prompt

READONLY_KINDS = ("chat", "plan", "review", "research")


@dataclass
class RunOutcome:
    report: dict | None
    turns: int = 0
    usage: dict = field(default_factory=dict)
    cost_estimate: float = 0.0
    rate_limit_raw: list[dict] = field(default_factory=list)
    model: str | None = None
    error: str | None = None


class Runner(Protocol):
    async def run(self, agent: Agent, brief: str, workdir: Path, log_path: Path, kind: str = "build") -> RunOutcome: ...


def _short(value, n: int = 400) -> str:
    s = value if isinstance(value, str) else json.dumps(value, default=str)
    return s if len(s) <= n else s[:n] + f"… (+{len(s) - n})"


class EventLog:
    """One JSON line per thing that happens in a run; the TUI tails this file."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.f = path.open("a", encoding="utf-8")

    def write(self, kind: str, **data) -> None:
        self.f.write(json.dumps({"ts": time.time(), "kind": kind, **data}, default=str) + "\n")
        self.f.flush()

    def close(self) -> None:
        self.f.close()


class SDKRunner:
    def __init__(self, model_override: str | None = None, warden_factory=Warden):
        self.model_override = model_override
        self.warden_factory = warden_factory

    async def run(self, agent: Agent, brief: str, workdir: Path, log_path: Path, kind: str = "build",
                  grants: tuple[str, ...] = ()) -> RunOutcome:
        from claude_agent_sdk import (
            AssistantMessage,
            ClaudeAgentOptions,
            ClaudeSDKClient,
            PermissionResultAllow,
            PermissionResultDeny,
            RateLimitEvent,
            ResultMessage,
            SystemMessage,
            TextBlock,
            ToolResultBlock,
            ToolUseBlock,
            UserMessage,
        )

        log = EventLog(log_path)
        out = RunOutcome(report=None)
        tools = agent.tools

        async def can_use_tool(tool_name, tool_input, _ctx):
            d = guard.check(tool_name, tool_input, workdir=workdir, readonly=agent.readonly or kind in READONLY_KINDS,
                            allowed_tools=tools,
                            grants=grants)
            log.write("guard", tool=tool_name, allow=d.allow, reason=d.reason)
            if d.allow:
                return PermissionResultAllow()
            return PermissionResultDeny(message=d.reason)

        options = ClaudeAgentOptions(
            system_prompt=system_prompt(agent),
            tools=list(tools),
            model=self.model_override or agent.model,
            max_turns=agent.max_turns,
            cwd=str(workdir),
            setting_sources=[],          # never load the user's CLAUDE.md, settings or plugins
            permission_mode="default",
            can_use_tool=can_use_tool,
            output_format=report.format_for(kind),
        )
        log.write("start", agent=agent.id, model=options.model, workdir=str(workdir))
        warden = self.warden_factory()
        try:
            async with ClaudeSDKClient(options=options) as client:
                await client.query(brief)
                stream = client.receive_response().__aiter__()
                stop_reason = None
                while True:
                    try:
                        msg = await asyncio.wait_for(stream.__anext__(), timeout=warden.stall_seconds)
                    except StopAsyncIteration:
                        break
                    except asyncio.TimeoutError:
                        stop_reason = f"Warden stopped the run: no sign of life for {warden.stall_seconds:.0f}s (stalled)."
                    if stop_reason is None:
                        stop_reason = warden.overrun()
                    if stop_reason is None and isinstance(msg, AssistantMessage):
                        for b in msg.content:
                            if isinstance(b, ToolUseBlock):
                                stop_reason = stop_reason or warden.observe_tool(b.name, b.input)
                    if stop_reason:
                        log.write("warden", reason=stop_reason)
                        out.error = stop_reason
                        try:
                            await client.interrupt()
                        except Exception:
                            pass
                        break
                    if isinstance(msg, SystemMessage) and msg.subtype == "init":
                        out.model = (msg.data or {}).get("model")
                    elif isinstance(msg, RateLimitEvent):
                        raw = msg.rate_limit_info.raw or {}
                        out.rate_limit_raw.append(raw)
                        log.write("rate_limit", raw=raw)
                    elif isinstance(msg, AssistantMessage):
                        for b in msg.content:
                            if isinstance(b, TextBlock) and b.text.strip():
                                log.write("text", text=_short(b.text, 2000))
                            elif isinstance(b, ToolUseBlock):
                                log.write("tool", tool=b.name, input=_short(b.input))
                    elif isinstance(msg, UserMessage) and isinstance(msg.content, list):
                        for b in msg.content:
                            if isinstance(b, ToolResultBlock):
                                log.write("tool_result", error=bool(b.is_error), output=_short(b.content, 600))
                    elif isinstance(msg, ResultMessage):
                        out.turns = msg.num_turns
                        out.usage = msg.usage or {}
                        out.cost_estimate = msg.total_cost_usd or 0.0
                        if msg.is_error:
                            out.error = f"{msg.subtype}: {msg.result or msg.errors}"
                        if msg.structured_output is not None:
                            try:
                                out.report = report.validate_for(kind, msg.structured_output)
                            except report.ReportError as e:
                                out.error = f"bad report: {e}"
                        elif not out.error:
                            out.error = f"no report returned ({msg.subtype})"
        except Exception as e:  # the run failed; the ticket gets sent back, the engine keeps going
            out.error = f"{type(e).__name__}: {e}"
        log.write("end", turns=out.turns, usage=out.usage, error=out.error, report=out.report)
        log.close()
        return out


class FakeRunner:
    """For tests: `script(agent, brief, workdir)` does whatever the fake agent should, and returns a report."""

    def __init__(self, script: Callable[[Agent, str, Path], dict | Exception]):
        self.script = script
        self.calls: list[tuple[str, str]] = []

    async def run(self, agent: Agent, brief: str, workdir: Path, log_path: Path, kind: str = "build",
                  grants: tuple[str, ...] = ()) -> RunOutcome:
        self.calls.append((agent.id, brief))
        self.grants = grants
        log = EventLog(log_path)
        log.write("start", agent=agent.id, model="fake")
        result = self.script(agent, brief, workdir)
        if isinstance(result, Exception):
            log.write("end", error=str(result))
            log.close()
            return RunOutcome(report=None, error=str(result))
        rep = report.validate_for(kind, result)
        usage = {"input_tokens": 10, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 0,
                 "output_tokens": 20}
        log.write("end", report=rep)
        log.close()
        return RunOutcome(report=rep, turns=1, usage=usage, model="fake",
                          rate_limit_raw=[{"status": "allowed",
                                           "unifiedWindows": {"five_hour": {"utilization": 0.1,
                                                                            "resetsAt": time.time() + 3600}}}])
