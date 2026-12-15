"""Step 0 probe: does the Agent SDK run on the Pro login, and what does a fresh run cost?

Runs a trivial prompt three ways and prints token usage, rate-limit info and timing.
Usage: uv run python spikes/step0_probe.py
"""

import asyncio
import json
import time

from claude_agent_sdk import (
    ClaudeAgentOptions,
    RateLimitEvent,
    ResultMessage,
    SystemMessage,
    query,
)

PROMPT = "Reply with exactly the word OK and nothing else."


async def probe(label: str, options: ClaudeAgentOptions) -> dict:
    started = time.monotonic()
    out: dict = {"label": label, "rate_limits": []}
    async for msg in query(prompt=PROMPT, options=options):
        if isinstance(msg, SystemMessage) and msg.subtype == "init":
            data = msg.data or {}
            out["model"] = data.get("model")
            out["tools_loaded"] = len(data.get("tools") or [])
            out["api_key_source"] = data.get("apiKeySource")
        elif isinstance(msg, RateLimitEvent):
            info = msg.rate_limit_info
            out["rate_limits"].append(
                {
                    "type": info.rate_limit_type,
                    "status": info.status,
                    "utilization": info.utilization,
                    "resets_at": info.resets_at,
                }
            )
        elif isinstance(msg, ResultMessage):
            out.update(
                result=msg.result,
                is_error=msg.is_error,
                turns=msg.num_turns,
                usage=msg.usage,
                cost_estimate_usd=msg.total_cost_usd,
            )
    out["seconds"] = round(time.monotonic() - started, 1)
    return out


async def main() -> None:
    base = dict(model="haiku", max_turns=1, setting_sources=[], permission_mode="dontAsk")
    runs = [
        # A: what a run costs with Claude Code's full default prompt and all built-in tools
        ("A full default prompt + all tools", ClaudeAgentOptions(**base, system_prompt={"type": "preset", "preset": "claude_code"})),
        # B: a lean run: our own short prompt, no tools at all
        ("B lean prompt, no tools", ClaudeAgentOptions(**base, system_prompt="You are a test agent.", tools=[])),
        # C: B again straight away, to see whether the prefix comes back from cache
        ("C lean again (cache check)", ClaudeAgentOptions(**base, system_prompt="You are a test agent.", tools=[])),
    ]
    results = []
    for label, opts in runs:
        r = await probe(label, opts)
        results.append(r)
        print(json.dumps(r, indent=2, default=str))
    with open("spikes/step0_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)


if __name__ == "__main__":
    asyncio.run(main())
