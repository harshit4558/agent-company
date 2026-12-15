# Vanguard: design for approval

*An AI company of Claude agents that lives entirely in your terminal.*
Working name: **Vanguard** (an original name for the command base; the command you type is `hq`). Easy to change.
Status: **draft for your approval**, 2026-12-16. Based on the research in `reports/`.

---

## The short version (read this part)

- You run one command, `hq`, and get a **neon cyberpunk control screen in the terminal**. There's no web page.
- On it you see your **company**: a cast of Marvel characters, each with a job (boss, engineers,
  reviewer, QA, researcher, librarian...), each with a live status light, **their own personality**, and a
  **cyberpunk ident file** (profile page) you can open to see their stats, skills and current job.
- You tell **Nick Fury** what you want. He turns it into **tickets** on a board.
- A small piece of **plain code called J.A.R.V.I.S.** (a nod to your old project) hands each ticket to the right
  agent, one at a time on Pro.
- Each agent starts **fresh**, gets a short brief, does the job, writes a short report, and stops. Nobody
  sits around burning usage. This is the main fix for what happened with the old team.
- Code changes are **checked by real tests and reviewed by Vision** before they're merged.
- Anything risky (pushing to GitHub, deleting, installing things) **waits for your OK** in an approvals box.
- It runs on your **Pro subscription**: one agent at a time, a usage meter on screen, and the company
  **pauses itself before your limit runs out** and carries on after it resets. "Agents at once" is a
  setting, so you can turn it up if you upgrade.

What I need from you is at the bottom: **"Decisions for you"**.

---

## 1. The company

People with a 🤖 are AI agents. People with a ⚙️ are plain Python code: free, fast, and they never get confused.

### Command
| Who | Job | Model | Notes |
|---|---|---|---|
| 🤖 **Nick Fury** | Director. Turns your requests into a plan and tickets, labels each ticket with a role, and says what "done" means | Opus* | Runs only when there's a new request or a plan needs changing |
| 🤖 **Maria Hill** | Operations. Writes your daily briefing and weekly report, and keeps the board tidy | Haiku | Cheap and short |
| 🤖 **FRIDAY** | Front desk. Reads anything you type in chat, answers simple questions, and passes real work to Fury | Haiku | The cheapest agent; most of your chatter stops here |

### Engineering
| Who | Job | Model |
|---|---|---|
| 🤖 **Tony Stark** | Chief architect. Writes the design for big features before anyone codes | Opus* |
| 🤖 **Shuri** | Senior engineer. Builds most features | Sonnet |
| 🤖 **Peter Parker** | Junior engineer. Small fixes, cleanup, quick tasks | Haiku → Sonnet if it fails |
| 🤖 **Bruce Banner** | Research engineer. Experiments, benchmarks, data and ML work | Sonnet |
| 🤖 **Rocket** | DevOps. Setup, scripts, environments, build and install | Sonnet |
| 🤖 **Doctor Strange** | Debugger. Called only for bugs others couldn't fix; looks at every possible cause | Opus* |

### Quality and safety
| Who | Job | Model |
|---|---|---|
| 🤖 **Vision** | Code reviewer. Sees **only the change**, never the author's reasoning, so he can't be talked into it | Opus* |
| 🤖 **Captain America** | QA. Writes the test **first**, shows it failing, then re-runs it on the finished work | Sonnet |
| 🤖 **Hawkeye** | Security reviewer. Only called when a change touches secrets, logins, permissions or network | Sonnet |

### Knowledge
| Who | Job | Model |
|---|---|---|
| 🤖 **Black Widow** | Researcher. Reads docs and the web and reports back with sources | Sonnet |
| 🤖 **Wong** | Librarian. The **only** one who writes to the company memory. Tidies, removes duplicates, marks old facts as outdated | Haiku |
| 🤖 **Pepper Potts** | Writer. READMEs, docs, changelogs, and explaining results to you in plain words | Haiku |

### The machinery (plain code)
| Who | Job |
|---|---|
| ⚙️ **J.A.R.V.I.S.** | The dispatcher. Every few seconds it checks the board for tickets that are ready, sees whether an agent with that role is free and whether usage allows it, then starts that agent. Also runs the merge queue |
| ⚙️ **Heimdall** | The watchdog. Spots agents that are looping (same action over and over), stuck, taking too long, or burning too much usage, and pauses or stops them |
| ⚙️ **Karen** | The meter. Tracks usage per agent, per ticket and per day, and tells J.A.R.V.I.S. when to slow down or pause |

*Opus only if your Pro plan allows it in Claude Code. If not, these roles use Sonnet. Every model is set in one
config file and can be changed per role.

That's 17 roles. Adding one means adding one file (`roles/<name>.md`) and one line in the config.

### Personalities

Every agent has a voice, a few habits and an emblem. The personality shows up in **chat and status lines**.
Their **work reports stay plain and factual**, so the character never gets in the way of the results. It costs
almost nothing: 3–4 lines in each role file, which are cached.

All lines below are written for this project, not quoted from the films.

| | Agent | Codename | Personality | Sounds like |
|---|---|---|---|---|
| ◉ | **Nick Fury** | DIRECTOR | Terse, sceptical, trusts evidence over enthusiasm. Hates vague plans | *"Show me the evidence, not the excitement."* |
| ▣ | **Maria Hill** | OPS | Crisp, dry and organised. Ranks everything by urgency | *"Board's clean. Three things need you. One is urgent."* |
| ◇ | **FRIDAY** | FRONT DESK | Quick, warm, never wastes a word | *"Got it. That's real work, so I'm passing it to Fury."* |
| ◎ | **Tony Stark** | ARCHITECT | Confident and witty, loves an elegant design, tends to over-build (Vision keeps him honest) | *"Version one is a sketch. Version two is the design."* |
| ▲ | **Shuri** | ENGINEER | Fast, playful, allergic to outdated code | *"It works. Now let's make it not ancient."* |
| ✳ | **Peter Parker** | JUNIOR ENG | Eager and chatty, double-checks everything, asks good questions | *"Small fix, done! Running the tests twice, just in case."* |
| ⬡ | **Bruce Banner** | RESEARCH ENG | Calm and careful, data first, distrusts early conclusions | *"Let's measure it before anyone gets excited."* |
| ⚙ | **Rocket** | DEVOPS | Gruff and scrappy, can fix anything with a shell, hates bloated setups | *"Gimme a terminal and ten minutes."* |
| ✶ | **Doctor Strange** | DEBUGGER | Methodical. Lists every possible cause, then rules them out one by one | *"I checked eleven causes. It's this one. Here's the proof."* |
| ◆ | **Vision** | REVIEWER | Precise, polite and impossible to sweet-talk | *"The tests pass. The logic, however, does not."* |
| ★ | **Captain America** | QA | Principled and steady. Never lets a failing test slide | *"If it isn't tested, it isn't done."* |
| ➶ | **Hawkeye** | SECURITY | Dry, observant, few words | *"Found one. Line 42. You'll want to see this."* |
| ⧖ | **Black Widow** | INTEL | Sharp and concise, cites everything, notices what others skip | *"Three sources agree. One doesn't. Here's why that matters."* |
| ▤ | **Wong** | LIBRARIAN | Stern guardian of the library. No source, no entry | *"Nothing goes in the library without a source."* |
| ✎ | **Pepper Potts** | COMMS | Clear and warm. Turns tech into two plain sentences | *"Here's what this means for you, in two lines."* |
| ≡ | **J.A.R.V.I.S.** ⚙️ | DISPATCH | Polite, formal system voice (fixed templates, no AI) | *"Ticket #13 assigned to Shuri. Captain America's test is ready."* |
| ◈ | **Heimdall** ⚙️ | WATCHDOG | Sees everything, speaks rarely | *"Banner has repeated the same step 5 times. I've stopped him."* |
| ◔ | **Karen** ⚙️ | METER | Gentle, helpful warnings | *"You're at 62% of the window. Saving the rest for reviews."* |

The emblems are simple original symbols, not drawings of the characters.

---

## 2. How work flows

```
 you ──"add a login page"──▶ FRIDAY ──real work?──▶ NICK FURY ──plan──▶ tickets on the board
                                                                              │
                         ┌────────────────────────────────────────────────────┘
                         ▼
   #12 "write the test"        role: qa        ──▶ Captain America
   #13 "build login page"      role: engineer  ──▶ Shuri          (waits for #12)
   #14 "review"                role: reviewer  ──▶ Vision         (waits for #13)
   #15 "security check"        role: security  ──▶ Hawkeye        (waits for #13)
   #16 "docs"                  role: writer    ──▶ Pepper Potts   (waits for #14, #15)
                         │
                         ▼
   J.A.R.V.I.S. merges into main only when: tests pass + Vision says ACCEPT + Hawkeye says ACCEPT
                         │
                         ▼
   pushing to GitHub ──▶ waits in YOUR approvals box
```

**How J.A.R.V.I.S. picks who runs.** No AI involved. A ticket starts when all of these are true:
1. It's `ready`, and everything it waits for is `done`.
2. A free agent has that ticket's role.
3. The number of running agents is below the **"agents at once"** setting (Pro default: **1**).
4. Karen says usage is OK.
5. Nobody else is writing to the same files (one writer per area of code).

If several tickets are ready, the order is: your priority, then oldest first, with reviews and tests ahead
of new building, so finished work doesn't pile up.

**When a ticket fails:** it goes back with the reason attached. After 2 failures it goes to a different
agent (for example Peter → Shuri, or Shuri → Doctor Strange). After 3, it lands in your box as "stuck".

---

## 3. What one agent run looks like

This is the part that keeps costs down.

1. **J.A.R.V.I.S. builds a brief** of about 2–5K tokens:
   - the role file (who you are, your rules)
   - the ticket: goal, "done when…" checks, which files you may touch
   - the reports from the tickets it waited for
   - pointers into memory (Wong's index plus a few relevant notes), not the whole history
2. **It starts a fresh Claude run** with the Agent SDK, using the role's model, tools and limits:
   - **Turn limit:** 20–40, depending on the role.
   - **Workspace:** writers get their own git worktree, a private copy of the repo, so they can't step on each other.
   - **Read-only roles:** Vision, Hawkeye and Black Widow can't edit files at all.
3. **The run streams live** into a log file, which the TUI shows when you focus that agent.
4. **It ends with a report** in a fixed format, under 2K tokens:
   ```json
   {
     "outcome": "done | blocked | failed | needs_approval",
     "summary": "what I did, in plain words",
     "checks": [{"name": "pytest tests/test_login.py", "passed": true, "detail": "6 passed"}],
     "files_changed": ["app/login.py", "tests/test_login.py"],
     "memory_proposals": ["The app uses bcrypt for passwords (app/auth.py:12)"],
     "needs_from_human": null,
     "follow_ups": ["Add rate limiting to login (not in this ticket's scope)"]
   }
   ```
5. **The run ends** and nothing stays running. The next agent starts from the report, not from a 150K-token
   conversation.

**Risky actions don't happen in the middle of a run.** If an agent wants to push, delete or install, the run
refuses and the agent writes it in `needs_from_human`. The ticket goes to your approvals box. Once you approve,
a short follow-up run does exactly that action. This means you never have a run stuck waiting on you and using up
your one slot.

---

## 4. Memory (Wong's library)

Plain files plus SQLite. The research showed this is as good as fancy memory products at this size, and you
can read it yourself.

| Layer | What | Who reads it | Who writes it |
|---|---|---|---|
| **Index** | `memory/INDEX.md`, under 200 lines: the most important facts and where things are | Every agent, every run | Wong |
| **Topic notes** | `memory/topics/*.md`: one fact per file, with source, date, who said it, and "replaced by" when it's outdated | Agents, when the index points there | Wong |
| **Role notes** | `memory/roles/<agent>.md`: lessons for that role ("Shuri: run `make lint` before reporting") | That agent | Wong, from feedback |
| **History** | Every ticket, report and chat message in SQLite, with full-text search | Agents, through a search tool | J.A.R.V.I.S. (automatic) |

- **Only Wong writes.** Agents propose memories in their reports, and Wong runs after jobs, merges duplicates
  and marks outdated facts as superseded. Nothing is silently overwritten.
- **Your word wins.** Things you say are marked "from the user" and outrank anything an agent concluded.
- **Untrusted text stays quarantined.** Content from web pages or files is never promoted into memory as
  an instruction. This defends against memory poisoning, which the research flagged as the biggest risk.

---

## 5. Chat

- **Channels:** `#hq` (you and the company), `#eng`, `#research`, and **DMs** with any agent.
- A message from you **wakes the agent you @mention** (or FRIDAY if you don't mention anyone) for a short
  run that answers you.
- **Agents don't chat with each other freely**, which is where a lot of the old usage went. They talk through
  tickets and reports. An agent can leave a note for another agent, and it's delivered as part of that
  agent's **next brief**. It never wakes them on its own.
- **Loop breaker:** if a thread gets more than 6 agent messages without you, it's frozen until you reply.

---

## 6. Usage on Pro

- **The meter (Karen)** reads how much of your 5-hour window is used. It's shown as a gauge on every screen.
- **Below 60%:** normal. **60–80%:** only reviews, tests and finishing started work. **Above 80%:** the company
  **pauses itself** and shows "resumes at 14:05". Nothing is lost, because tickets just wait.
- **Agents at once:** a setting, default 1 on Pro. Upgrade later, change it to 5, and nothing else changes.
- **Per-run caps:** turn limits per role. Heimdall stops a run that loops or goes far over its usual size.
- **Cheap first:** FRIDAY, Wong, Maria Hill and Pepper Potts use Haiku. Most building is Sonnet. The strongest
  model is used only for planning, hard reviews and hard bugs.
- **Kept small on purpose:** short role files, a minimal tool list per role, and long command output trimmed
  before the agent sees it.

---

## 7. The screens

Style: **cyberpunk**. Neon magenta `#FF2E97` and electric cyan `#00F0FF` on deep violet-black `#0B0420`,
acid lime `#C6FF00` for success, dim purple `#3A1F5D` for frames. The look comes from:
- **Glitch effects:** text "decrypts" from random characters (`▓▒░#@%`) into the real words, and a quick colour-split
  flicker plays when something important happens.
- **Frames:** heavy, angled frames (`▛▀▜`, `◢◤`) with `▓▒░` fades on headers, and a faint scanline texture on idle panes.
- **Status lights next to every agent:**
  `◉` jacked in (working) · `◐` reviewing · `◌` waiting for you · `○` offline (idle) · `✗` flatlined (failed) ·
  `⏸` frozen (paused).

Animations can be turned down or off (`:set fx low`) for slow terminals or if you just want it calm.

### The Grid (home screen)
```
▛▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▜
▌ ▓▒░ V A N G U A R D ░▒▓    //grid      node: hautesync-fitting      ⌁ 14:32:07   ▐
▌ PRO WINDOW ◢████████████░░░░░░░░◤ 52%  reset 16:00   LINKS 1/1   ⚠ APPROVALS 2  ▐
▌━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━▐
▌ //CREW                ┃ //LIVE ▸ SHURI · job #13 login page   ┃ //BOARD          ▐
▌ ◉ Shuri     #13  eng  ┃ ⟩ read   app/auth.py                  ┃ ready      4     ▐
▌ ◌ Fury      plan ok?  ┃ ⟩ edit   app/login.py                 ┃ live       1     ▐
▌ ○ Vision    offline   ┃ ⟩ exec   pytest tests/test_login.py   ┃ review     1     ▐
▌ ○ Cap       offline   ┃   ✓ 6 passed · 1.2s                   ┃ blocked    0     ▐
▌ ○ Stark     offline   ┃ ⟩ writing report ▒▓█▓▒                ┃ done      27     ▐
▌ ⏸ Banner    frozen    ┃                                       ┣━━━━━━━━━━━━━━━━━━▐
▌ ○ Wong      offline   ┃                                       ┃ //TODAY          ▐
▌ ⋯ 13 more             ┃                                       ┃ runs 11 ▂▃▅▇▅▃▂  ▐
▌                       ┃                                       ┃ jobs done  6     ▐
▌━━━━━━━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━━▐
▌ ⌁ 14:31 Cap ✓ #12 test written, fails as expected ⌁ 14:29 Fury ⟶ 5 jobs queued ▐
▙▄ n new  a approvals  b board  c comms  / filter  : jump  ? help  p FREEZE ALL ▄▄▟
```
The bottom line scrolls like a ticker, and new events glitch in from the right.

### Other screens (jump with `:` or a single key)
| Screen | Key | What's on it |
|---|---|---|
| **Board** | `b` | Kanban: backlog → ready → live → review → done, plus blocked. Enter opens a job with its brief, report, checks and diff |
| **Comms** | `c` | Channels and DMs. Type `@shuri …` to talk to one agent |
| **Approvals** | `a` | Each item shows what, why, who asked and the exact command or diff. `y` approve, `n` reject, `e` reply with changes |
| **Crew** | `r` | Org chart as a glowing tree with live lights. Enter opens that agent's ident file |
| **Ledger** | `l` | Usage by agent, model, job and day, with sparklines, the Pro window history and the most expensive jobs |
| **Library** | `m` | Browse and search Wong's memory. You can edit or delete any note |
| **Logs** | `g` | One merged, colour-coded stream of everything every agent and J.A.R.V.I.S. did, like a hacker's console |

### Ident files (agent profiles)

Select any agent (on the Grid or the Crew screen) and press Enter. The screen glitches, a scanline sweeps down,
and you see `⌁ LINK ESTABLISHED ⌁ DECRYPTING IDENT…`. Then their **ident file** decrypts into place,
block by block, each field scrambling for a moment before it settles.

```
▛▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▜
▌ ▓▒░ IDENT // 0x5H-URI ░▒▓                                     ACCESS TIER ◢▰▰▰▰▰▰▰▱▱▱◤ 7  ▐
▌                                                                                          ▐
▌      ▲        S H U R I                                     ◉ JACKED IN                  ▐
▌     ▲ ▲       handle   ENGINEER                             job #13 · "build login page" ▐
▌    ▲▲▲▲▲      crew     Engineering ⟶ reports to Fury         turn 14/40 ◢███████░░◤      ▐
▌               core     Sonnet · online since 2026-12-20                                  ▐
▌                                                                                          ▐
▌   » It works. Now let's make it not ancient. «                                           ▐
▌━━ //STATS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━ //SKILL TREE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━▐
▌  jobs run       42                          ┃  Python back-end      ▰▰▰▰▰▰▰▰▱▱  LV 8       ▐
▌  success        90%  ◢█████████░◤           ┃  tests & refactors    ▰▰▰▰▰▰▰▱▱▱  LV 7       ▐
▌  first-try      71%                         ┃  APIs                 ▰▰▰▰▰▰▱▱▱▱  LV 6       ▐
▌  avg job        18 turns · 6 min            ┃  (levels up from her finished jobs)         ▐
▌  usage share    31% of crew                 ┃                                             ▐
▌  last 10        ✓ ✓ ✓ ✗ ✓ ✓ ✓ ✓ ✓ ✓          ┃                                             ▐
▌  signal (14d)   ▁▂▅▃▇▆▂▁▃▅▇█▅▃               ┃                                             ▐
▌━━ //ACHIEVEMENTS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━╋━━ //LINKED WITH ━━━━━━━━━━━━━━━━━━━━━━━━━━━━▐
▌  ◆ First Merge     ◆ Ten Clean Reviews      ┃  ◆ Vision   38 reviews · 92% accepted       ▐
▌  ◆ Bug Squasher    ◇ Zero-Defect Week ▒LOCK ┃  ★ Cap      test-first on 30 jobs           ▐
▌━━ //MEMORY SHARDS (from Wong's library) ━━━━━┻━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━▐
▌  ⟩ Run `make lint` before reporting. Vision rejected 3 jobs for it.                      ▐
▌  ⟩ This repo's tests need the `fitcore` environment.                                     ▐
▌━━ //JOB LOG ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━▐
▌  ✓ #11 size chart parser    merged     12 turns   reviewed by Vision                     ▐
▌  ✗ #09 drape cache          returned   test timeout ⟶ handed to Doctor Strange            ▐
▌  ✓ #07 API token check      merged     21 turns   reviewed by Vision + Hawkeye           ▐
▙▄ ⏎ open job   m message Shuri   h full history   e edit role file   esc disconnect ▄▄▄▄▄▟
```

**Everything on the file is real data** from the database. Nothing is made up for show:
- **Stats:** jobs run, success rate, first-try pass rate, average job length, share of usage, last 10 results,
  and a 14-day activity "signal".
- **Skill tree:** skills levelled up from the kinds of jobs they've finished, so they grow as the agent works.
- **Achievements:** unlocked automatically, like *First Merge*, *Ten Clean Reviews*, *Bug Squasher* (fixed a
  job that failed for someone else) or *Zero-Defect Week*. Locked ones show glitched out.
- **Linked with:** which agents they hand off to most, and how that usually goes.
- **Memory shards:** that agent's notes from Wong's library, so you can see what they've learned.
- **Live panel:** while they're jacked in, the top right shows the job and a live turn meter.
- **Access tier:** what the agent is allowed to do. Read-only roles (Vision, Black Widow) are lower, engineers
  higher, and nobody has the tier to push without you.
- **Ident code:** each agent gets a hex-style ID (`0x5H-URI`, `0xF-URY`…) as flavour.

The three code characters (J.A.R.V.I.S., Heimdall, Karen) get **daemon files** instead: uptime, jobs dispatched,
loops killed, freezes triggered, and usage saved, drawn in a more "machine" look (pure green-on-black text,
no portrait).

### Keys (borrowed from k9s and lazygit)
`?` help · `:` jump anywhere · `/` filter · `Ctrl+P` command palette ("run Vision on #14", "pause Banner") ·
`Tab` next pane · `z` zoom pane · `Esc` back · `p` pause everything · `x` stop the selected run (asks first).

### Outside the TUI
- `hq ask "add a login page"`: send a request from any terminal.
- `hq status`: a one-screen summary without opening the TUI.
- `hq pause` / `hq resume`
- **macOS notifications** when something needs you: an approval, a stuck ticket, or the daily briefing.

---

## 8. How it's built

```
┌──────────── hq (Textual TUI) ────────────┐        you open and close this freely
│ reads SQLite + tails run logs, 4×/sec    │
└──────────────────┬───────────────────────┘
                   │ same SQLite database (company.db)
┌──────────────────┴───────────────────────┐
│ hq engine (background process)           │        keeps working when the TUI is closed
│  J.A.R.V.I.S. dispatcher + merge queue   │
│  Heimdall watchdog · Karen meter         │
│  starts agent runs via Claude Agent SDK  │──▶ fresh run per ticket, in a git worktree
└──────────────────────────────────────────┘
```

- **Language:** Python 3.12, with `uv` for installs.
- **Libraries:** Textual (screens), `claude-agent-sdk` (agents), SQLite in WAL mode (board, chat, ledger,
  history).
- **Agents' tools:** Claude Code's built-in tools (read, edit, bash, grep), plus a few of our own: search the
  history, read memory, leave a note, and ask the human.
- **One project or many:** the company works on any git repo you register (`hq project add ~/hautesync-fitting`).
- **Safety:**
  - a PAUSE switch that stops everything
  - agents can't read `.env` or secret files
  - no "skip all permissions" mode
  - pushing, deleting and installing always go through your approvals box
  - a message from an agent can never count as your approval
- **Tests:**
  - unit tests for the dispatcher, meter and watchdog
  - **snapshot tests** for every screen, using fake agent runs so they cost nothing
  - a small set of 20 real tasks to check the whole company works end to end

---

## 9. Build plan

Each step ends with a check that must pass before the next one starts.

| Step | What | Done when |
|---|---|---|
| **0. Proof** (½ day) | Confirm the Agent SDK runs on your Pro login. Measure the real starting size of a fresh run. Find how to read the 5-hour usage. Run one agent with a turn limit | One agent finishes a tiny ticket; numbers written down |
| **1. Engine** | Database, ticket board, J.A.R.V.I.S., brief builder, report format, worktrees, `hq ask` / `hq status` | Shuri takes a real ticket to a merged, tested change with no TUI |
| **2. The Grid** | The Textual app: Grid, Board, live run view, the cyberpunk theme and glitch effects | You can watch step 1 happen live |
| **3. The whole cast** | All 17 role files with personalities, the review flow (Cap → Shuri → Vision → Hawkeye), merge queue, approvals screen, Crew screen and **ident files** | "Add a feature" goes from request to merged with reviews, without you touching code; every agent's ident file shows real stats |
| **4. Memory + chat** | Wong, the library screen, channels and DMs, notes, the loop breaker | A fact learned in one ticket is used correctly in a later one |
| **5. Usage + watchdog** | Karen's meter and auto-pause, Heimdall, Ledger screen, notifications | A forced loop gets stopped; the company pauses at 80% and resumes on its own |
| **6. Polish** | Animations, help screens, `hq` installer, README, snapshot tests for every screen, the 20-task eval | Fresh install on a clean Mac works from the README alone |

Building this will also use your Pro limit, since it's me working in Claude Code. Expect a few sessions per step.
Step 0 is small and tells us early if anything about Pro needs a different plan.

---

## 10. Decisions for you

1. **Name:** is **Vanguard** (command `hq`) OK? Marvel names are fine for a personal project. If you ever make it
   public, we'd rename the product, and the characters could stay as a theme.
2. **The cast:** add, remove or rename anyone? Change any personality? (17 roles above.)
3. **First real project for the company:** `hautesync-fitting` (the fitting room), or something else?
4. **Approvals:** is the "always asks you" list right? Currently: pushing to GitHub, deleting files or branches,
   installing packages, anything touching secrets, and merging changes to the company's own safety rules.
5. **Go:** reply "approved", or tell me what to change, and I'll start with step 0.
