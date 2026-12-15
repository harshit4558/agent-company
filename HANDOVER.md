# Handover: where the build is

*Kept up to date during building, so work can resume after a usage-limit pause or in a new session.
Read this first, then `docs/design.md` (the approved design) and `docs/step0-results.md`.*

## Status
- Design: **approved** 2026-12-16. Original cyberpunk cast (no Marvel characters); name Vanguard, command `hq`;
  terminal only; runs on the user's **Pro** login; one agent at a time by default.
- Step 0: **done** (SDK works on Pro; lean prompts 3–5x smaller; usage read from `RateLimitEvent.raw["unifiedWindows"]`).
- Step 1 (engine): **in progress**. Checklist below.

## Step 1 checklist (done = Nova takes a real ticket to a tested, merged change, no TUI)
- [ ] package skeleton `vanguard/`, `hq` CLI entry point
- [ ] roster file + role prompts (original cast)
- [ ] SQLite schema + board (tickets, deps, states, leases)
- [ ] report schema (structured output)
- [ ] brief builder
- [ ] worktrees per ticket
- [ ] agent runner (SDK, lean prompt, tool guard, event log, usage ledger, rate-limit capture)
- [ ] Gauge (usage meter) + Switchboard dispatcher
- [ ] merge step (check command must pass, then merge into the project's main)
- [ ] unit tests with a fake runner (no tokens)
- [ ] end-to-end check on a sandbox repo

## Next action
Continue the first unchecked item. Commit and push after each item.

## Notes / gotchas
- Never use the Claude Code default prompt/tools for agents; `setting_sources=[]`.
- `RateLimitInfo.utilization` is empty; use `.raw["unifiedWindows"]["five_hour"]["utilization"]`.
