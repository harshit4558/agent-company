# Claude Code–specific multi-agent orchestrators and Claude Agent SDK multi-agent features (as of Dec 2026)

Research date: 2026-12-16. About 16 tool calls. Primary sources are the official code.claude.com docs, the Gas Town GitHub README, and the Codex docs. Community tools are covered mostly through comparison blogs, which are often written by competing vendors, so read those parts with care.

## 1. Claude Code built-ins and Claude Agent SDK (Python): orchestration capabilities

### Takeaway
Anthropic's own stack covers most of what a terminal "AI company" needs:
- Programmatic subagents (`AgentDefinition`) with per-agent tools, model, effort, maxTurns and permissionMode.
- Hard caps on spawn depth, concurrency and USD spend.
- Session resume and fork, hooks, and whole-tree cost reporting.

Agent teams (peer-to-peer teammates with a mailbox and a shared task list) are still **experimental** and **do not run under the SDK / `-p` headless mode**. An SDK-built company therefore has to build its own inter-agent messaging and task board, or use subagents plus `SendMessage`.

### Cited Findings

**Subagents (SDK)**
- There are three ways to define subagents:
  - the programmatic `agents` param in `query()` options;
  - markdown files in `.claude/agents/`;
  - the built-in `general-purpose` agent.
  Programmatic definitions override filesystem ones with the same name. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- `AgentDefinition` fields: `description`, `prompt`, `tools`, `disallowedTools` (accepts `mcp__server__*` patterns), `model` (alias, `inherit`, or full ID), `skills` (preload, at most 32), `memory` (`user|project|local`), `mcpServers`, `initialPrompt`, `maxTurns`, `background`, `effort`, `permissionMode`.
  - `autoCompactWindow` and `omitClaudeMd` are TypeScript-only; the Python `AgentDefinition` lacks them.
  - Python keeps camelCase for multi-word fields.
  - Source: [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Context isolation: a non-fork subagent starts fresh. The only thing passed from the parent is the Agent tool's prompt string. It does not get the parent's history or system prompt. It does get project CLAUDE.md (via settingSources) and its tool definitions. Only the subagent's final message returns to the parent. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Subagents run in the background by default (`status: "async_launched"`; the report arrives in a later turn). Claude blocks only when its next action needs the result. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Forks (`subagent_type: "fork"`, Claude Code v2.1.302+) copy the parent conversation instead of starting fresh. They can be denied with `disallowed_tools=["Agent(fork)"]`. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Subagents that have `SendMessage` get a list of the other named agents in the session, so they can message each other. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Resuming a subagent:
  1. capture `session_id`;
  2. parse `agentId:` from the Agent tool result;
  3. call `query(resume=session_id)` with a prompt naming the agent ID.
  Subagent transcripts are stored separately. A subagent that hits `maxTurns` is marked partial and can be resumed. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Detecting subagent messages: look for a `tool_use` block named `"Agent"` (named `"Task"` in older versions and in the `system:init` tool list). Messages from inside a subagent carry `parent_tool_use_id`. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)

**Caps on depth, concurrency and spend**
- Depth: `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (default 3). — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Concurrency: `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` (default at least 20; at the limit the spawn returns "Concurrent subagent limit reached"). — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Spend: `max_budget_usd` (no default). It counts subagent spend. At the cap, new spawns fail with "Budget limit reached" and background subagents are stopped. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- These need Python SDK v0.2.127+ (bundling Claude Code v2.1.219+). — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- The Python SDK *merges* `env` into the inherited environment; the TypeScript SDK *replaces* it. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Opus 5 delegates to subagents more readily than earlier models. With the `claude_code` preset prompt, Claude Code adds a "don't call Agent unless asked" line; a custom system prompt does not get that line. The docs say to set the hard limits as well. — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- For dozens to hundreds of agents there is a `Workflow` tool that moves orchestration into a script the runtime executes. It is **TypeScript SDK only** (v0.3.149+). — [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)

**Agent loop, limits, results and cost reporting**
- `max_turns` and `max_budget_usd` end the run with `ResultMessage` subtype `error_max_turns` or `error_max_budget_usd`. Other subtypes: `success`, `error_during_execution`, `error_max_structured_output_retries`. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- The budget is checked after each response arrives, so spend can overshoot by one response plus whatever running subagents spend before they stop. Leave headroom. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Every result carries `total_cost_usd`, `usage`, `num_turns` and `session_id`. `usage` covers only the main loop; use `model_usage` for whole-tree accounting. In Python these fields are Optional. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- A single-shot `query()` raises after yielding an error result. A streaming-input session (`ClaudeSDKClient`) stays alive. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- `effort` levels are low, medium, high, xhigh and max. It can be set per session or per subagent. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)

**Permissions and parallel tools**
- Permission modes:
  - `default` (uses the `canUseTool` callback);
  - `acceptEdits`;
  - `plan`;
  - `dontAsk` (deny anything not pre-approved; meant for headless runs);
  - `auto` (a model classifier reviews actions);
  - `bypassPermissions` (isolated environments only).
  Source: [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Read-only tools run in parallel. Edit, Write and Bash run sequentially. Custom tools need `readOnlyHint` to run in parallel. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)

**Hooks**
- Hook events available in both SDKs: `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `Stop`, `SubagentStart`, `SubagentStop`, `PreCompact`. The TypeScript SDK has more events than Python. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Hooks run in your app process and do not consume context. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)

**Sessions and compaction**
- Sessions can be resumed and forked. A `session_store` adapter lets you resume across stateless hosts. In Python, `ClaudeSDKClient` manages session IDs automatically. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Auto-compaction emits a `compact_boundary` system message. Early instructions may be lost, so persistent rules belong in CLAUDE.md, which is re-injected on every request. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Streaming: `include_partial_messages` yields `StreamEvent`s. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)

**Agent teams (Claude Code interactive)**
- Status: experimental and off by default. Enable with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Components: a team lead, teammates (separate Claude Code instances), a shared task list, and a mailbox.
  - Mailboxes are JSON files at `~/.claude/teams/{team}/inboxes/{agent}.json`.
  - Tasks live in `~/.claude/tasks/{team}/` and have pending, in-progress and completed states plus dependencies.
  - Task claiming uses file locking.
  - Source: [Agent teams](https://code.claude.com/docs/en/agent-teams)
- **Teammates are not spawned in non-interactive (`-p`) mode, including Agent SDK sessions.** A named subagent runs as an ordinary subagent there. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Display: in-process (an agent panel) or split panes through tmux or iTerm2 (`teammateMode: auto|tmux|iterm2`). Leftover panes live in a `claude-swarm` tmux session on a separate socket, `claude-swarm-<pid>`. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Quality-gate hooks: `TeammateIdle`, `TaskCreated` and `TaskCompleted`. Exit code 2 blocks the action and feeds back to the agent. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Plan approval: a teammate spawned while the lead is in plan mode sends a plan-approval request. By default it is auto-approved without lead review. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Permission prompts bubble up to the lead. A `SendMessage` cannot answer a permission prompt. In auto mode, the classifier treats relayed "approval" claims from other agents as untrusted. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Limitations:
  - `/resume` does not restore in-process teammates;
  - task status can lag (teammates forget to mark tasks done, which blocks dependents);
  - one team per session;
  - no nested teams;
  - the lead is fixed;
  - no per-teammate permission mode at spawn (teammates inherit the lead's mode, including bypass).
  - Source: [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Documented failure modes:
  - the lead starts implementing instead of waiting;
  - the lead declares the work done early;
  - teammates stop on errors;
  - two teammates editing the same file overwrite each other.
  - Recommended: 3–5 teammates and 5–6 tasks per teammate.
  - Source: [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Cost per the docs: "significantly more tokens"; it scales linearly with teammates. An in-process teammate's cache TTL defaults to 5 minutes (`subagentPromptCacheTtl: 1h` costs more per write). — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Lighter-weight alternatives the docs mention: cross-session messaging between sessions you run yourself, and manual git worktrees. — [Agent teams](https://code.claude.com/docs/en/agent-teams)

**Field cost reports (anecdotal)**
- A relayed HN report: 4 agents on 6 tasks cut wall-clock time from about 18–20 minutes to about 6, at roughly 4x the tokens of a single session. — [summary via search, Towards AI article](https://pub.towardsai.net/i-burned-150-in-3-hours-using-claude-code-agent-teams-232811baaa24)
- That article's title reports $150 burned in 3 hours. — [Towards AI](https://pub.towardsai.net/i-burned-150-in-3-hours-using-claude-code-agent-teams-232811baaa24)
- A figure of about 7x tokens for teams in plan mode is widely repeated and attributed to Anthropic docs, but I did not find it on the current agent-teams page. — [MindStudio](https://www.mindstudio.ai/blog/claude-agent-teams-worth-it/)

### Inferences
- An SDK-launched company cannot rely on agent teams, because they require an interactive session. The design should be: one orchestrator process that calls `query()` or `ClaudeSDKClient` per role, with mailboxes and a task board implemented in your own code (files or SQLite). This mirrors Anthropic's file-based inbox and file-locked task design.
- Set `max_budget_usd` per role session, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`, and a low concurrency limit. Aggregate `model_usage`, not `usage`.
- Persistent role instructions belong in CLAUDE.md or the system prompt, not the first user turn, because compaction can drop them.

### Gaps
- Exact Python hook parity list, the details of `ClaudeSDKClient` interrupts, and the "background agents" UX in the CLI (Ctrl+B and similar) were not fetched in detail.
- Skills and plugins were not researched beyond the `skills` preload field.

## 2. Community tools: architecture, UX, status

### Takeaway
The ecosystem splits into four kinds of tool:
- **Session multiplexers**: claude-squad, ccmanager, Conductor, Crystal, Vibe Kanban, Sculptor. One agent per git worktree (or per container), and a human reviews each diff.
- **Agent-to-agent orchestrators**: Gas Town, claude-flow/Ruflo.
- **Built-in subagents**: Codex and Claude Code subagents.

By late 2026, several desktop tools have been deprecated or abandoned (Crystal, Vibe Kanban). Gas Town is the most developed "AI company" metaphor.

### Cited Findings

**Gas Town (Steve Yegge)**
- Released 1 January 2026 on top of his Beads tool. Gas Town 1.0 and Beads 1.0.0 were released on 3 April 2026. The backend later moved to Dolt. A cloud-hosted "Gas Town by Kilo" followed in May 2026. — These details come from search-result summaries, so they are secondhand. [Yegge Medium v1.0 post](https://steve-yegge.medium.com/gas-town-from-clown-show-to-v1-0-c239d9a407ec) (returned 403, not read directly); [The New Stack](https://thenewstack.io/steve-yegges-ai-agent-orchestration-project-gas-town-comes-to-the-cloud-and-brings-the-wasteland-with-it/) (returned 403); [DoltHub blog](https://www.dolthub.com/blog/2026-01-15-a-day-in-gas-town/)
- Roles:
  - **Mayor**: the primary coordinator with full workspace context, and the user's entry point.
  - **Polecats**: workers with "persistent identity and ephemeral sessions".
  - **Witness**: per-rig lifecycle manager that detects stuck agents and triggers recovery.
  - **Deacon**: cross-rig supervisor on patrol cycles.
  - **Dogs**: maintenance workers.
  - **Refinery**: per-rig merge queue.
  - **Crew**: the human's workspace.
  - **Town / Rigs**: the workspace and repo wrappers.
  - Source: [gastown README](https://github.com/steveyegge/gastown)
- Work tracking:
  - **Beads** are git-backed issues with IDs like `gt-abc12`.
  - **Convoys** bundle beads for assignment; `mountain` convoys get stall detection.
  - **Formulas** are TOML workflow definitions instantiated as **molecules** with tracked steps ("wisps"), with checkpoint recovery.
  - Source: [gastown README](https://github.com/steveyegge/gastown)
- **Hooks** are git worktrees that hold each agent's work state, so work survives agent restarts (the "Propulsion Principle"). — [gastown README](https://github.com/steveyegge/gastown)
- Merging:
  - A polecat runs `gt done`, which pushes its branch and creates a merge-request bead.
  - The Refinery batches merge requests, runs verification gates, merges to main, and bisects on failure (Bors-style).
  - Polecats never push to main.
  - Source: [gastown README](https://github.com/steveyegge/gastown)
- Requirements: tmux 3.0+ for all roles, Git 2.20+, Go, Beads (`bd`), and sqlite3. Runtime presets: claude (default), gemini, codex, kiro, cursor, auggie, amp, opencode, copilot, and others. A scheduler caps concurrent polecat dispatch to avoid exhausting rate limits. Repo stats: about 19.1k stars, MIT license. — [gastown README](https://github.com/steveyegge/gastown)
- It reportedly runs 20–30+ agents in parallel. — [search summary of ascii.co.uk](https://ascii.co.uk/news/article/news-20260125-f25263de/steve-yegges-gas-town-reveals-agent-orchestration-design-pat)
- Complaints on HN ("Gas Town Decoded", 234 comments):
  - "wasted so many tokens… incredible cost inefficiency";
  - it runs in dangerous permissions mode;
  - one user uninstalled Beads because it "only confuse[d] my agents";
  - Beads is "10x the code needed";
  - "If you add enough agents, you basically recreate the structure of human teams";
  - skepticism over Yegge's crypto-token involvement.
  - Praise: it "implemented exactly what I asked for… with effectively one prompt."
  - Source: [HN thread](https://news.ycombinator.com/item?id=46624883)
- Klabnik (15 January 2026): the core is "boring and obvious", meaning agents working a bug tracker. It borrows Erlang supervisor trees and mailboxes, and is "aggressively not rigorous". — [Klabnik](https://steveklabnik.com/writing/how-to-think-about-gas-town/)

**claude-flow / Ruflo (ruvnet)**
- Rebranded as Ruflo. It offers a "hive-mind" with a Queen-led hierarchy and collective memory, delivered as an MCP and plugin layer on Claude Code. — [Ruflo repo](https://github.com/ruvnet/ruflo)
- An independent review (AlphaSignal) says several features are stubbed: agent execution, hive-mind transport, workflow runtime, WASM agent and neural prediction. It also says cross-machine swarms don't work because the system is single-process. — [AlphaSignal](https://alphasignalai.substack.com/p/how-ruflo-turns-claude-code-into)
- Claims such as 84.8% SWE-bench and about 75% token savings are self-reported and unverified. — [search summary](https://pasqualepillitteri.it/hi/news/5824/claude-flow-ruflo-multi-agent-orchestration-guide-hindi)

**Session multiplexers**

The first set below comes from [AgentsRoom comparison, June 2026](https://agentsroom.dev/blog/best-multi-agent-coding-tools). AgentsRoom is a competitor.
- **claude-squad**: Go TUI. One tmux session plus one git worktree per agent. AGPL, free. Supports Claude Code, Codex, Aider, Gemini and others. Terminal-only, needs tmux and `gh`, and has no overview dashboard.
- **Conductor (Melty Labs)**: native macOS (Apple Silicon) app. Worktree per agent with a strong diff-review panel. Closed source, free, bring your own login. Supports Claude Code, Codex, Cursor and OpenCode. Single-project.
- **Crystal (Stravu)**: MIT Electron app using worktrees. **Deprecated February 2026**, with users pointed to the paid, closed Nimbalyst.
- **Vibe Kanban (Bloop)**: kanban web UI. Moving a card to In Progress starts an agent on its own worktree branch. Apache-licensed. **Bloop announced its shutdown in April 2026**; the project is now community-maintained and the hosted cloud is being turned off.
- **Sculptor (Imbue)**: one **Docker container per agent** instead of worktrees, synced back to the local repo. MIT, beta, free.
- **ccmanager (kbwo)**: TUI managing Claude Code sessions across worktrees. Shows waiting, busy and idle status, restores sessions after a crash, and can copy Claude conversation data into a new worktree. Installed with npm. — [ccmanager README](https://cdn.jsdelivr.net/npm/ccmanager@4.4.3/README.md); [Classmethod](https://dev.classmethod.jp/articles/claude-code-and-ccmanager/)
- Worktrees still share the machine and environment, so "a runaway npm install or wild migration" can affect the real system. — [search summary of agentsroom.dev (de)](https://agentsroom.dev/de/blog/best-multi-agent-coding-tools)

**OpenAI Codex**
- Subagents launched on 4 March 2026 in the app and CLI. Codex spawns subagents only when explicitly asked.
- The docs recommend parallel agents for read-heavy work (exploration, tests, triage) and warn that parallel editing creates conflicts.
- Each subagent uses extra tokens.
- A separate multi-agent mode is marked experimental and is enabled with a `multi_agent` flag in `~/.codex/config.toml`.
- Sources: [Codex subagents](https://developers.openai.com/codex/subagents); [Codex multi-agent](https://developers.openai.com/codex/multi-agent); [Impress Watch](https://forest.watch.impress.co.jp/docs/news/2094681.html)

### Inferences
- **What's smart / what to steal:**
  1. **A merge queue owned by one role**, like Gas Town's Refinery: workers never push to main, merges are batched behind verification gates, and failures are bisected.
  2. **Work state lives in git or a database, not in agent context.** This covers Beads, hooks and molecules. Agents are disposable ("persistent identity, ephemeral sessions"), which favours fresh sessions over long-running ones.
  3. **A supervisor or watchdog role** (Witness/Deacon) that detects stuck agents, plus a dispatch scheduler that caps concurrency.
  4. **One worktree per worker** (universal across tools), or a container (Sculptor) when you need real isolation.
  5. **A file-based mailbox and a file-locked task board with dependencies**, as in Anthropic's own agent-teams design, plus hook-based quality gates (TaskCompleted, exit code 2).
  6. **Human review at the diff or PR boundary**: Conductor's review panel, Vibe Kanban's card columns.
- **What to avoid:**
  1. Peer-to-peer chatter. Costs scale linearly or worse with agent count, and coordination overhead recreates human-team dysfunction.
  2. Bypass-permissions everywhere.
  3. Feature sprawl and stubbed "neural" layers (Ruflo).
  4. Heavy proprietary jargon that confuses both agents and users.
  5. Depending on a single-vendor desktop app (Crystal and Vibe Kanban both died in 2026).
  6. Letting the lead or "Mayor" do the work itself, or declare completion prematurely.
  7. Auto-approved plans that no one reviews.

### Gaps
- **Claude Code Router**, **uzi**, **Amp** multi-agent features, **Gemini CLI** subagents and **OpenAI Codex cloud tasks** (best-of-N): no reliable source was gathered within the tool budget.
- **Conductor pricing and status in late 2026** come from a competitor's blog only.
- **Gas Town v1.0 changelog details, Dolt migration rationale, the Wasteland concept and concrete dollar costs**: the primary posts (Medium, The New Stack) returned 403.
- **Gas Town's "GUPP"**: the term appears but was not defined in the README.

## 3. Task assignment, merging, conflicts, review, human-in-the-loop, and failure modes

### Takeaway
How the tools handle the main concerns:
- **Task assignment**: either a lead or Mayor decomposes and assigns, or workers self-claim from a dependency-aware board.
- **Conflicts**: avoided by file ownership plus worktrees. Resolved by a serialized merge queue (Gas Town) or by a human reviewing each branch (multiplexers).
- **Recurring failure modes**: cost blowups, agents overwriting each other on shared files, stale task status, a lead that quits early, and permission-prompt floods.

### Cited Findings
- Claude agent teams: the lead assigns tasks or teammates self-claim the next unblocked task. Blocked tasks aren't self-claimed. Dependencies auto-unblock. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- "Two teammates editing the same file leads to overwrites. Break the work so each teammate owns a different set of files." — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Gas Town: merge requests go into the Refinery queue, which batches them, gates them, merges, and bisects on failure. — [gastown README](https://github.com/steveyegge/gastown)
- Vibe Kanban: the card column drives agent start and review. Conductor: a diff-review panel. — [AgentsRoom](https://agentsroom.dev/blog/best-multi-agent-coding-tools)
- Human in the loop (Claude): permission prompts bubble up to the lead, and agent messages cannot grant approval. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Human in the loop (SDK): approvals go through the `canUseTool` callback or `dontAsk` with pre-approved rules. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Long-running vs fresh sessions:
  - Gas Town uses ephemeral sessions with persistent git-backed state. — [gastown README](https://github.com/steveyegge/gastown)
  - Claude teammates can't be resumed after `/resume`. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
  - SDK sessions can be resumed or forked, and compaction may drop early instructions. — [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Codex: parallel agents are recommended for reading, not concurrent writing, because of conflicts. — [Codex subagents](https://developers.openai.com/codex/subagents)
- Failure modes:
  - Cost: [Towards AI ($150 / 3h)](https://pub.towardsai.net/i-burned-150-in-3-hours-using-claude-code-agent-teams-232811baaa24); [HN Gas Town "wasted so many tokens"](https://news.ycombinator.com/item?id=46624883)
  - Stuck tasks and early stops: [Agent teams](https://code.claude.com/docs/en/agent-teams)
  - Orphaned tmux sessions: [Agent teams](https://code.claude.com/docs/en/agent-teams)
  - Budget overshoot: [Agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
  - Overeager delegation by Opus 5: [SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)

### Inferences
- Recommended pattern for the new company:
  1. A cheap Python orchestrator, not an LLM, owns the task board and the merge queue.
  2. Role agents are launched on demand, each in its own worktree, with per-role `max_budget_usd`, `max_turns`, tools and model.
  3. Agents communicate through task-board entries rather than free chat.
  4. A single reviewer/merger role gates main.
  5. Human approval happens at the PR and plan level through `canUseTool` or hooks.

### Gaps
- No rigorous, independent benchmark of multi-agent vs single-agent cost and quality for these tools was found. All cost figures are anecdotal.
