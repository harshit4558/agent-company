# Handover: where the build is

*Kept up to date during building, so work can resume after a usage-limit pause or in a new session.
Read this first, then `docs/design.md` (the approved design) and `docs/step0-results.md`.*

## Status
- Design: **approved** 2026-12-16. Original cyberpunk cast (no Marvel characters); name Vanguard, command `hq`;
  terminal only; runs on the user's **Pro** login; one agent at a time by default.
- Step 0: **done** (SDK works on Pro; lean prompts 3–5x smaller; usage read from `RateLimitEvent.raw["unifiedWindows"]`).
- Step 1 (engine): **in progress**. Checklist below.

## Step 1 checklist (done = Nova takes a real ticket to a tested, merged change, no TUI)
- [x] package skeleton `vanguard/`, `hq` CLI entry point
- [x] roster file + role prompts (original cast)
- [x] SQLite schema + board (tickets, deps, states, leases)
- [x] report schema (structured output)
- [x] brief builder
- [x] worktrees per ticket
- [x] agent runner (SDK, lean prompt, tool guard, event log, usage ledger, rate-limit capture)
- [x] Gauge (usage meter) + Switchboard dispatcher
- [x] merge step (check command must pass, then merge into the project's main)
- [x] unit tests with a fake runner (no tokens)
- [ ] end-to-end check on a sandbox repo

## Next action
Run the end-to-end check: sandbox repo with a failing test → `hq project add` → `hq ticket add` → `hq engine --once`. Expect Nova fixes it, Prism reviews, Switchboard merges. Then mark Step 1 done and start Step 2 (TUI).

## Notes / gotchas
- Code: `vanguard/` (board, db, roster.toml, brief, guard, runner, gauge, switchboard, worktree, cli). Tests: `uv run pytest -q` (18 pass, fake runner, no tokens).
- Checks run with PYTHONDONTWRITEBYTECODE=1 and no pytest cache; caches are never committed.
- Never use the Claude Code default prompt/tools for agents; `setting_sources=[]`.
- `RateLimitInfo.utilization` is empty; use `.raw["unifiedWindows"]["five_hour"]["utilization"]`.
