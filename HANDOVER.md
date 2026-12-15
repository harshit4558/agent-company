# Handover: where the build is

*Kept up to date during building, so work can resume after a usage-limit pause or in a new session.
Read this first, then `docs/design.md` (the approved design) and `docs/step0-results.md`.*

## Status
- Design: **approved** 2026-12-16. Original cyberpunk cast (no Marvel characters); name Vanguard, command `hq`;
  terminal only; runs on the user's **Pro** login; one agent at a time by default.
- Step 0: **done** (SDK works on Pro; lean prompts 3–5x smaller; usage read from `RateLimitEvent.raw["unifiedWindows"]`).
- Step 1 (engine): **done** 2026-12-16 (see docs/step1-results.md).
- Step 2 (TUI): **done** 2026-12-16: Grid, Board, ident files, decrypt effect, freeze key; 21 tests pass.
- Step 3: **done** 2026-12-16: `hq ask` → Rook plans tickets (test-first), security diffs also go to Wraith, every reviewer must ACCEPT, approvals (`hq approve/reject`, `--allow` exact commands), Approvals + Crew screens, `hq help` cheat sheet. `hq` installed globally via `uv tool install --editable`. 29 tests.
- One command: plain `hq` auto-starts the engine in the background (vanguard/engine.py; `hq start/stop`); engine recovers runs left 'running' by a dead engine.
- Step 4 (memory + chat: Codex librarian, Library screen, channels/DMs, Echo front desk, loop breaker): **next**.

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
- [x] end-to-end check on a sandbox repo

## Next action
Step 4 (design §4–5): Codex consolidates memory/proposals.jsonl into memory/INDEX.md + topics/ + roles/<agent>.md (supersede, provenance); Library screen (m); chat table → Comms screen (c) with @mentions waking a short agent run (Echo by default); loop breaker. Not yet tried for real: `hq ask` with the real Rook (plan run).

## Notes / gotchas
- Code: `vanguard/` (board, db, roster.toml, brief, guard, runner, gauge, switchboard, worktree, cli). Tests: `uv run pytest -q` (18 pass, fake runner, no tokens).
- Checks run with PYTHONDONTWRITEBYTECODE=1 and no pytest cache; caches are never committed.
- Never use the Claude Code default prompt/tools for agents; `setting_sources=[]`.
- `RateLimitInfo.utilization` is empty; use `.raw["unifiedWindows"]["five_hour"]["utilization"]`.
