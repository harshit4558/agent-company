<div align="center">

<img src="assets/readme/banner.svg" alt="VANGUARD: an AI company of Claude agents that lives in your terminal" width="100%">

<br>

<img src="https://img.shields.io/badge/python-3.12+-FF2E97?style=for-the-badge&labelColor=0B0420&logo=python&logoColor=FF2E97" alt="Python 3.12+">
<img src="https://img.shields.io/badge/Claude-Agent_SDK-00F0FF?style=for-the-badge&labelColor=0B0420" alt="Claude Agent SDK">
<img src="https://img.shields.io/badge/UI-Textual_TUI-C6FF00?style=for-the-badge&labelColor=0B0420" alt="Textual TUI">
<br>
<img src="https://img.shields.io/badge/tests-46_passing-C6FF00?style=for-the-badge&labelColor=0B0420" alt="46 tests passing">
<img src="https://img.shields.io/badge/real_eval-20%2F20-FF2E97?style=for-the-badge&labelColor=0B0420" alt="Real eval 20/20">
<img src="https://img.shields.io/badge/runs_on-Claude_Pro-00F0FF?style=for-the-badge&labelColor=0B0420" alt="Runs on Claude Pro">

<br><br>

**[◢ Install](#-install) · [◢ First job](#-your-first-job) · [◢ How it works](#-how-it-works) · [◢ The crew](#-the-crew) · [◢ Screens](#-the-screens) · [◢ Results](#-results) · [◢ Safety](#-safety)**

<br>

<img src="assets/hero.gif" alt="Vanguard replaying a real run: Rook plans a bug fix into tickets, Pip fixes it in its own git worktree, Prism reviews and it merges, then an agent ident file and the usage ledger" width="100%">

<sub>▲ real screens, replaying a real run: Rook plans · Pip builds · Prism reviews · merged</sub>

</div>

<br>

You give it work in plain words. A crew of **18 original characters** plans it, builds it, tests it, reviews it
and merges it. You watch it happen on a neon cyberpunk screen and only step in when they need your OK.

> [!TIP]
> **Built to be cheap on your usage.** It runs on your own Claude login (Pro works):
> - every agent starts **fresh with a short brief** instead of a long-running conversation
> - agents work **one at a time** by default
> - the company **freezes itself** before your usage window runs out

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ Install

```bash
git clone https://github.com/harshit4558/agent-company ~/agent-company
uv tool install --editable ~/agent-company
hq help
```

You need [uv](https://docs.astral.sh/uv/), git, and [Claude Code](https://claude.com/claude-code) logged in (`claude`).

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ Your first job

**① Give the company a project** (any git repo), with the command that runs its tests:
```bash
hq project add ~/my-app --check "python3 -m pytest -q"
```

**② Open Vanguard.** This starts the engine in the background and opens **the Grid**. Press `q` to close the
screen; the crew keeps working, and `hq` reopens it.
```bash
hq
```

**③ Ask for something**, from the screen (`:` then type) or any terminal:
```bash
hq ask "the discount in cart.total is applied wrong, fix it"
```

**④ Watch it work**, then **⑤ answer when asked.** Anything risky, like installing a package, lands in
**Approvals** (`a`) and your Mac pops up a notification. Press `y` or `n`, or run
`hq approve 3 --allow "pip install requests"`.

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ How it works

```mermaid
flowchart LR
    you(["🧑 you<br/>hq ask"]):::you --> rook["◉ Rook<br/>plans tickets"]:::cmd
    rook --> bastion["★ Bastion<br/>writes the test first"]:::qa
    bastion --> eng["▲ Nova / ✳ Pip<br/>build in a git worktree"]:::eng
    eng --> check{{"≡ Switchboard<br/>runs your check"}}:::sys
    check -- fails --> eng
    check -- passes --> prism["◆ Prism<br/>reviews the diff"]:::qa
    prism -. security-relevant .-> wraith["➶ Wraith<br/>security review"]:::qa
    prism -- changes needed --> eng
    prism -- accept --> merge(["✓ merged into main"]):::done
    wraith -- accept --> merge
    classDef you fill:#0B0420,stroke:#FFB000,color:#FFB000
    classDef cmd fill:#0B0420,stroke:#FF2E97,color:#FF2E97
    classDef eng fill:#0B0420,stroke:#00F0FF,color:#00F0FF
    classDef qa fill:#0B0420,stroke:#C6FF00,color:#C6FF00
    classDef sys fill:#160833,stroke:#9D8FC4,color:#EDE6FF
    classDef done fill:#C6FF00,stroke:#C6FF00,color:#0B0420
```

- **Plain code runs the company, not an agent.** **Switchboard** hands out tickets, runs the checks, routes
  reviews and merges. Agents only do the thinking work, in short fresh runs.
- **When something fails, it climbs a ladder.** A job that fails twice goes to a stronger agent, like Nova
  to Cipher. After three tries it comes to you.
- **The crew learns.** Agents suggest lessons as they work, **Codex** files them into the company library,
  and each agent gets its own lessons in its next brief.

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ The crew

| Division | | Agent | Job |
|---|---|---|---|
| 🟪 **Command** | ◉ | **Rook** | Director: plans requests into tickets |
| | ▣ | **Tally** | Ops: briefings and reports |
| | ◇ | **Echo** | Front desk: answers chat |
| 🟦 **Engineering** | ◎ | **Atlas** | Chief architect |
| | ▲ | **Nova** | Senior engineer |
| | ✳ | **Pip** | Junior engineer |
| | ⬡ | **Hale** | Research engineer |
| | ⚙ | **Grit** | DevOps |
| | ✶ | **Cipher** | Debugger: takes what others couldn't fix |
| 🟩 **Quality** | ◆ | **Prism** | Reviewer: sees only the diff |
| | ★ | **Bastion** | QA: test first |
| | ➶ | **Wraith** | Security reviewer |
| 🟨 **Knowledge** | ⧖ | **Lynx** | Researcher (web and docs) |
| | ▤ | **Codex** | Librarian: the only one who writes memory |
| | ✎ | **Quill** | Writer: docs and plain-English explanations |
| ⬛ **Machinery** | ≡ | **Switchboard** | *code:* dispatcher and merge queue |
| | ◈ | **Warden** | *code:* stops loops, stalls and overruns |
| | ◔ | **Gauge** | *code:* watches your usage window |

Every agent has a personality and an **ident file** with stats, a skill tree, achievements and memory shards.
Names, voices and models live in [`vanguard/roster.toml`](vanguard/roster.toml), so you can change them.

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ The screens

| Key | Screen | What you see |
|:---:|---|---|
| `g` | **Grid** | the crew with live status lights, the focused agent's live run, board counts, the Pro window gauge, a feed |
| `b` | **Board** | every ticket and its state |
| `a` | **Approvals** | what needs your OK |
| `r` | **Crew** | the org chart. Enter opens an agent's **ident file** |
| `c` | **Comms** | chat. Type to talk to Echo, `@nova` for Nova, or open a DM |
| `m` | **Library** | the company memory that Codex keeps |
| `l` | **Ledger** | where your usage goes: per agent, per model, per day, the heaviest jobs |
| `?` | Help | every key |
| `:` | Commands | jump anywhere, open an agent, or type a request for Rook or the crew |
| `p` | Freeze | stop new runs (running ones finish) |

<details>
<summary><b>⌨ Every command</b> (or run <code>hq help</code>)</summary>
<br>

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

</details>

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ Results

A real end-to-end test: 20 small projects, each with a planted bug and a test that proves it. The crew had to
get every test passing on main through the full pipeline. Details in [docs/eval-results.md](docs/eval-results.md).

<div align="center">

| | |
|---|---|
| ✅ **Tasks passed** | **20 / 20**, with no retries, escalations or human help |
| 🧠 **Planned by Rook from plain English** | 3 / 3, test-first where it mattered |
| ⏱ **Time per task** | 21–72 s |
| 🔋 **Usage per small task** | about **1% of a Claude Pro 5-hour window** |
| ✂️ **Fixed prompt per agent run** | **~3–5.6K tokens**, down from ~17.7K for a default Claude Code agent |

</div>

> [!NOTE]
> Vanguard started as **JARVIS**, an always-on team of 12 Claude Code sessions that burned through usage
> because every agent kept a long, ever-growing conversation open. Vanguard is the redesign: short on-demand
> runs, lean prompts and plain-code coordination.

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ Safety

> [!IMPORTANT]
> **Agents can't** push to GitHub, merge, switch branches, install packages, read `.env` files, keys or tokens,
> or work outside their own folder. Every tool call passes through a guard. If a job needs one of these,
> the agent asks you.

- 🔒 **Merging happens only when** your check passes (Switchboard runs it itself, not the agent) **and** every reviewer accepts.
- 🌿 **Each writer works in its own git worktree,** so the crew never touches your working copy until a merge.
- 🛑 **Warden** stops runs that loop, stall or run too long. **Gauge** freezes the company before your usage runs out.
- 🙋 **No agent can approve anything for you.** Approvals only come from you.

<img src="assets/readme/divider.svg" width="100%" alt="">

## ◢ Inside

```
vanguard/
├── switchboard.py   dispatch, checks, reviews, merges  (plain code)
├── runner.py        Claude Agent SDK runs + live event log
├── guard.py         what each tool call may do
├── warden.py        loop / stall / overrun watchdog
├── gauge.py         Pro usage window → go / slow / freeze
├── board.py         tickets on SQLite
├── brief.py         the short brief each agent starts with
├── memory.py        Codex's library      chat.py   Comms
├── roster.toml      the crew: names, voices, models, tools
└── tui/             the Textual UI (cyberpunk theme)
```

Tests: `uv run pytest -q` (they use fake agents, so no usage). The design, research and build log are in
[docs/design.md](docs/design.md), [reports/](reports/) and [HANDOVER.md](HANDOVER.md).

<div align="center">
<br>
<sub>▓▒░ built with Claude · Python · Textual ░▒▓</sub>
</div>
