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
- Step 4: **done** 2026-12-16: Codex tidies memory (proposals → INDEX/topics/roles, archive; failed tidy backs off 1h), agents get their role lessons in briefs, chat (`hq say`, `hq chat`, Comms screen `c`; Echo answers by default, @name/DM picks an agent, real work → Rook), Library screen `m`, `hq memory [add|tidy]`. Only the user starts chats, so no agent chat loops. 36 tests.
- Step 5: **done** 2026-12-16: Warden (loop = same tool call 4x in last 8, stall 5 min, run over 30 min, daily cap 150 runs) interrupts runs and logs events; macOS notifications (needs you, stuck, merged, replies, frozen; VANGUARD_NOTIFY=0 to mute); Ledger screen `l`. 41 tests.
- Step 6: **done** 2026-12-16 except running the eval: help screen, command palette, render tests, `hq eval` (20 tasks, 3 via Rook), README walkthrough. 45 tests.
- Eval: **20/20 passed** (run 1: 17 ticket tasks; run 2: 3 Rook-planned tasks). See docs/eval-results.md. **All build steps done.**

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
Nothing required. Ideas the user raised: agent faces (hologram pixel portraits from user images in agents/, reacting to status; text-art fallback; mini avatars on Grid/Comms; 'incoming transmission' pop-up for approvals). Image prompts given for Rook, Tally, Echo, Atlas; user may send images.

## Notes / gotchas
- Code: `vanguard/` (board, db, roster.toml, brief, guard, runner, gauge, switchboard, worktree, cli). Tests: `uv run pytest -q` (18 pass, fake runner, no tokens).
- Checks run with PYTHONDONTWRITEBYTECODE=1 and no pytest cache; caches are never committed.
- Never use the Claude Code default prompt/tools for agents; `setting_sources=[]`.
- `RateLimitInfo.utilization` is empty; use `.raw["unifiedWindows"]["five_hour"]["utilization"]`.
