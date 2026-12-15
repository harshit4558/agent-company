# ▓▒░ V A N G U A R D ░▒▓

![Vanguard replaying a real run: Rook plans a bug fix into tickets, Pip fixes it in its own git worktree, Prism reviews and it merges, then an agent ident file and the usage ledger](assets/hero.gif)

**An AI company of Claude agents that lives in your terminal.** You give it work in plain words. A crew of
18 original characters plans it, builds it, tests it, reviews it and merges it. You watch it happen on a
neon cyberpunk screen and only step in when they need your OK.

It runs on your own Claude login (Pro works), and it's designed not to waste your usage:
- every agent starts fresh with a short brief instead of a long-running conversation
- agents work one at a time by default
- the company freezes itself before your usage window runs out

## Install (once)

```
git clone https://github.com/harshit4558/agent-company ~/agent-company
uv tool install --editable ~/agent-company
hq help
```

You need [uv](https://docs.astral.sh/uv/), git, and [Claude Code](https://claude.com/claude-code) logged in (`claude`).

## Your first job, step by step

1. **Give the company a project** (any git repo), with the command that runs its tests:
   ```
   hq project add ~/my-app --check "python3 -m pytest -q"
   ```
2. **Open Vanguard:**
   ```
   hq
   ```
   This starts the engine in the background and opens **the Grid**. Press `q` to close the screen. The crew
   keeps working, and running `hq` again reopens it.
3. **Ask for something**, from the screen (`:` then type) or any terminal:
   ```
   hq ask "the discount in cart.total is applied wrong, fix it"
   ```
4. **Watch it work:**
   - **Rook** (director) reads the code and plans tickets.
   - **Bastion** (QA) writes the test first.
   - **Nova** (engineer) builds the fix.
   - **Switchboard** runs your check itself.
   - **Prism** reviews only the diff. **Wraith** also reviews if it touches security.
   - Switchboard merges into your main branch.
5. **Answer when asked.** Anything risky, like installing a package, lands in **Approvals** (`a`), and your
   Mac pops up a notification. Press `y` or `n`, or use `hq approve 3 --allow "pip install requests"`.

## The screens

| Key | Screen | What you see |
|---|---|---|
| `g` | **Grid** | the crew with live status lights, the focused agent's live run, board counts, the Pro window gauge, a feed |
| `b` | **Board** | every ticket and its state |
| `a` | **Approvals** | what needs your OK |
| `r` | **Crew** | the org chart. Enter opens an agent's **ident file**: stats, skill tree, achievements, memory shards, job log |
| `c` | **Comms** | chat. Type to talk to Echo, `@nova` for Nova, or open a DM |
| `m` | **Library** | the company memory that Codex keeps |
| `l` | **Ledger** | where your usage goes: per agent, per model, per day, the heaviest jobs |
| `?` | Help | every key |
| `:` or `ctrl+p` | Commands | jump anywhere, open an agent, or type a request for Rook or the crew |
| `p` | Freeze | stop new runs (running ones finish) |

## The crew

| | Agent | Job | | | Agent | Job |
|---|---|---|---|---|---|---|
| ◉ | Rook | Director: plans requests into tickets | | ◆ | Prism | Reviewer: sees only the diff |
| ▣ | Tally | Ops: briefings and reports | | ★ | Bastion | QA: test first |
| ◇ | Echo | Front desk: answers chat | | ➶ | Wraith | Security reviewer |
| ◎ | Atlas | Chief architect | | ⧖ | Lynx | Researcher (web and docs) |
| ▲ | Nova | Senior engineer | | ▤ | Codex | Librarian: the only one who writes memory |
| ✳ | Pip | Junior engineer | | ✎ | Quill | Writer: docs and plain-English explanations |
| ⬡ | Hale | Research engineer | | ≡ | Switchboard | *code:* dispatcher and merge queue |
| ⚙ | Grit | DevOps | | ◈ | Warden | *code:* stops loops, stalls and overruns |
| ✶ | Cipher | Debugger: takes what others couldn't fix | | ◔ | Gauge | *code:* watches your usage window |

Names, voices and models live in `vanguard/roster.toml`, so you can change them.

## Every command

Run `hq help` for the cheat sheet. In short:

| Command | Does |
|---|---|
| `hq` | start the engine and open the UI |
| `hq stop` / `hq start` | engine off / on (in the background) |
| `hq ask "…"` | Rook plans it into tickets |
| `hq say "…"` · `hq say --to nova "…"` · `hq chat [nova]` | talk to the crew, read replies |
| `hq ticket add\|list\|show` | the board by hand |
| `hq approvals` · `hq approve <id> [--note] [--allow "cmd"]` · `hq reject <id> [--note]` | your calls |
| `hq memory [add "fact" \| tidy]` | the company memory |
| `hq status` · `hq roster` · `hq pause` · `hq resume` | control |
| `hq eval [-n 5]` | the 20-task real test (uses real usage) |

## Safety, in plain words

- **Agents can't:**
  - push to GitHub, merge, switch branches or install packages
  - read `.env`, keys or tokens
  - work outside their own folder

  If a job needs one of these, the agent asks you.
- **Merging happens only when** your check passes (Switchboard runs it itself, not the agent) **and** every
  reviewer accepts.
- **Each writer works in its own git worktree,** so the crew never touches your working copy until a merge.
- **Warden** stops runs that loop, stall or run too long. **Gauge** freezes the company before your usage runs out.
- **No agent can approve anything for you.** Approvals only come from you.

## Inside

`vanguard/`: `board` (tickets, SQLite), `switchboard` (dispatch, checks, reviews, merges), `runner` (Claude
Agent SDK runs), `guard` (what tools may do), `warden`, `gauge`, `memory`, `chat`, `brief`, `roster.toml`,
`tui/` (Textual). Tests: `uv run pytest -q` (fake agents, so no usage).

The design, research and build log are in [docs/design.md](docs/design.md), [reports/](reports/) and [HANDOVER.md](HANDOVER.md).
