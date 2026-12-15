# Step 0 results (2026-12-16)

**Verdict: PASS.** The Agent SDK runs on the Pro login, and everything the design needs is available.

| Question | Answer | Evidence |
|---|---|---|
| Does the SDK run on Pro? | Yes. `apiKeySource: none` means it used the claude.ai subscription | probe runs A–E |
| SDK version | `claude-agent-sdk` 0.2.194, Claude Code 2.1.347 | `uv.lock` |
| Can we read the 5-hour usage? | Yes. `RateLimitEvent.rate_limit_info.raw["unifiedWindows"]` gives `five_hour` and `seven_day` utilization (0–1) plus reset times, on every run | probe D/E: five_hour 0.58, seven_day 0.08 |
| Per-run limits available? | `max_turns`, `max_budget_usd`, `task_budget`, `effort`, `model`, `fallback_model`, `output_format` (structured report), `can_use_tool`, hooks | `ClaudeAgentOptions` fields |

## Fixed starting size of a run (tokens sent before any work)

| Setup | Tokens | Notes |
|---|---|---|
| A: Claude Code default prompt + all 24 tools | **~17,700** | What a "normal" Claude Code agent starts with |
| B: our own short prompt, no tools | **592** | |
| C: same as B, again | 592, **all from cache** | Identical prefixes are reused across runs |
| D: short prompt + 6 engineer tools (Read, Edit, Write, Bash, Grep, Glob) | **~5,560** | Realistic engineer |
| E: short prompt + 3 read-only tools (Read, Grep, Glob) | **~3,320** | Realistic reviewer/researcher |

## What this changes in the design
- **Never use the default Claude Code prompt or tool set** for agents. Our own role prompt and minimal tools make
  each request **3–5x smaller** (5.6K vs 17.7K tokens).
- **`setting_sources=[]`** so agents don't load your personal CLAUDE.md, settings or plugins.
- **Karen (the meter)** reads `unifiedWindows` from every run. No guessing needed.
- **Keep role prompts byte-identical** between runs, so they come from cache (run C).
- The `utilization` field on the typed `RateLimitInfo` was empty. The number is in `.raw`. Read it from there.
