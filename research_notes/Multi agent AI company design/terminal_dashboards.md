# Terminal Dashboards (TUIs) for Monitoring and Controlling AI Agents, and Textual Capabilities

Scope: inspiration for a mission-control style Textual TUI running a company of Claude agents (roster with live status, chat channels/DMs, task board, live agent output, token/cost gauges, approval queue, logs). Researched 2026-12-16.

## Agent-focused TUIs: what they show, how they detect status, and how they interact

### Takeaway
Most current agent TUIs follow one shape. A list of sessions or agents on the left, a live preview of the selected agent on the right, a key hint bar at the bottom, and Enter to attach to the agent's real terminal (tmux) with a key to detach. The best ones read agent status from Claude Code hooks, not by screen-scraping. They put attention states such as "waiting for you", "blocked", "over budget" and "stalled" first, and add budget kill switches and rule-based auto-approval.

### Cited Findings
**claude-squad (smtg-ai)**
- A Go TUI. Each task gets its own git worktree and tmux session, so several agents work in parallel without conflicts. It supports Claude Code, Codex, Gemini CLI, Aider and OpenCode. Install is `cs`, and the config lives at `~/.claude-squad/config.json` — [claude-squad README](https://raw.githubusercontent.com/smtg-ai/claude-squad/main/README.md); [DEV Community](https://dev.to/stevengonsalvez/claude-squad-run-multiple-ai-agents-in-parallel-without-the-mess-1hfl)
- Layout: a session list, a **Preview** tab and a **Diff** tab (switched with `tab`), and a bottom menu of available commands — [claude-squad README](https://raw.githubusercontent.com/smtg-ai/claude-squad/main/README.md)
- Keys: `n` new, `N` new with prompt, `D` kill, `j/k` or arrows to navigate, `Enter`/`o` attach, `ctrl-q` detach, `s` commit and push, `c` checkout (commit and pause), `r` resume, `shift-up/down` scroll the diff, `?` help, `q` quit — [claude-squad README](https://raw.githubusercontent.com/smtg-ai/claude-squad/main/README.md)
- An experimental `-y/--autoyes` flag auto-accepts prompts for Claude Code and Aider — [claude-squad README](https://raw.githubusercontent.com/smtg-ai/claude-squad/main/README.md)
- Because it runs on tmux, agents survive terminal disconnects — [DEV Community](https://dev.to/stevengonsalvez/claude-squad-run-multiple-ai-agents-in-parallel-without-the-mess-1hfl)

**Agent Deck (asheshgoplani/agent-deck)**, described as "mission control for your AI coding agents"
- A session list with a live preview of the selected agent. Each session is a tmux session. `Enter` attaches, `Ctrl+Q` detaches, `n` starts a new session, `/` searches, `?` opens help (Tab inside help lists every key) — [agent-deck GitHub](https://github.com/asheshgoplani/agent-deck)
- Four states: running, waiting for you, idle, error. Status comes from hooks where the harness supports them (Claude Code, Codex, Gemini CLI). Otherwise it reads the terminal screen (OpenCode, Crush) — [agent-deck GitHub](https://github.com/asheshgoplani/agent-deck)
- Each session can have its own worktree, MCP servers and skills, picked from a picker. Conversations can be forked — [agent-deck GitHub](https://github.com/asheshgoplani/agent-deck)
- A "conductor" is a long-running agent that watches other sessions and reports to Telegram, Slack, Discord or Mattermost. `agent-deck session send` and `session output` let one agent hand work to another or read another's last answer — [agent-deck GitHub](https://github.com/asheshgoplani/agent-deck)

**claudectl (Rust TUI, crates.io; versions up to 0.49.x)**
- One dashboard for all Claude Code sessions. It shows which agent is blocked, burning budget, waiting for approval, or stalled — [claudectl docs.rs](https://docs.rs/crate/claudectl/0.47.0/source/README.md); [search listing](https://docs.rs/crate/claudectl/0.19.0)
- Health signals: a "cognitive decay" score from 0 to 100, context-saturation warnings and compaction suggestions at about 50% context, cost spikes, loop and stall detection, and file conflicts between sessions — [claudectl README](https://docs.rs/crate/claudectl/0.47.0/source/README.md)
- Budget controls: `--budget` with `--kill-on-budget`, `--notify` for desktop notifications, and filters `--filter-status NeedsInput` and `--focus attention`. Approvals come from a local LLM "brain" that is advisory by default or automatic with `Ctrl+b`. Rules can approve, deny or terminate, and deny wins over approve — [claudectl README](https://docs.rs/crate/claudectl/0.47.0/source/README.md)
- Orchestration takes a JSON task file with `name`, `cwd`, `prompt` and `depends_on`. One task's output feeds later tasks through placeholders such as `{{auth.stdout}}`. A SQLite coordination store is mentioned. `R` records a GIF of a session — [claudectl README](https://docs.rs/crate/claudectl/0.47.0/source/README.md)

**Other tools in the same niche** (READMEs not read in depth)
- Pitboss: a tmux dashboard whose sidebar shows which sessions are busy, done or waiting — [pitboss](https://github.com/tholman/pitboss)
- claude-tmux (PyPI): a `claude-tmux ui` dashboard with worktree isolation and an "attention filter" for panes that need input — [PyPI claude-tmux](https://pypi.org/project/claude-tmux/)
- ccdeck: groups sessions and shows a real-time output preview, with interaction from the TUI — [ccdeck](https://github.com/DrayChou/ccdeck)
- Other similar projects: [hive](https://github.com/lucascaro/hive), [tenex](https://docs.rs/crate/tenex/1.0.7), [Codeman (web)](https://github.com/Ark0N/Codeman)

**Gas Town (Steve Yegge)**
- A Go orchestrator for 20 to 30 parallel coding agents, built on Beads. Its roles are Mayor, Polecats, Refinery, Witness, Deacon, Dogs and Crew. Work is grouped into "Convoys", and the native UI is tmux — [pkg.go.dev gastown](https://pkg.go.dev/github.com/steveyegge/gastown); [heise](https://heise.de/-11178824); [Maggie Appleton](https://maggieappleton.com/gastown)
- A community web GUI (gastown-gui) spawns, stops and restarts polecats and pushes status changes to all clients over WebSocket. Kilo offers a hosted version — [gastown-gui](https://github.com/web3dev1337/gastown-gui); [The New Stack](https://thenewstack.io/steve-yegges-ai-agent-orchestration-project-gas-town-comes-to-the-cloud-and-brings-the-wasteland-with-it/); [SD Times](https://sdtimes.com/softwaredev/gas-town-by-kilo-multi-agent-orchestrator-now-available/)

**Claude Code's own status line**, the data a cost and context gauge can use
- The status line script receives JSON on stdin. Fields include `model.id/display_name`, `session_id`, `session_name`, `transcript_path`, `workspace.git_worktree`, `cost.total_cost_usd`, `cost.total_duration_ms`, `cost.total_api_duration_ms`, `cost.total_lines_added/removed`, `context_window.total_input_tokens/total_output_tokens/context_window_size/used_percentage/remaining_percentage/current_usage` (including cache creation and cache read tokens), `rate_limits.five_hour/seven_day.used_percentage/resets_at`, and `prompt_cache.{warm,hit_ratio,...}` — [Claude Code statusline docs](https://code.claude.com/docs/en/statusline)
- Updates are event-driven and debounced at 300 ms. An in-flight script is cancelled when a new update arrives. An optional `refreshInterval` (minimum 1 s) keeps idle sessions current, for example while a coordinator waits on background subagents. `cost.total_cost_usd` is computed on the client at list price and may differ from the bill — [Claude Code statusline docs](https://code.claude.com/docs/en/statusline)

**Toad (Will McGugan, the author of Textual and Rich)**
- A Textual-based front end for coding agents over the Agent Client Protocol (ACP). It works with Claude Code, Gemini CLI, OpenHands and others (12 agent CLIs as of InfoQ's Dec 2025 article). `toad serve` runs it as a web app. Its roadmap lists UI for MCP servers, sessions and multiple agents — [InfoQ](https://infoq.com/news/2025/12/llm-agent-cli/); [PyPI batrachian-toad](https://pypi.org/project/batrachian-toad/0.5.28/); [HN willm](https://news.ycombinator.com/threads?id=willm)

**OpenCode TUI**
- Uses a leader key (default `Ctrl+X`) followed by a second key, for example `<leader>n` for a new session, `<leader>l` for the session list and `<leader>x` to export a session. The leader timeout (default 2000 ms) and all bindings are configurable in `tui.json` — [opencode keybinds](https://opencode.ai/docs/keybinds); [opencode TUI](https://opencode.ai/docs/tui/)
- A proposed persistent sessions sidebar (`Ctrl+X B`) was a community PR. It is not confirmed as shipped — [opencode PR 5568](https://github.com/anomalyco/opencode/pull/5568)

### Inferences
- Copy the shared pattern. Put the roster on the left with state badges (running, waiting for you/needs approval, idle, error, over budget, stalled), the live output of the selected agent on the right, and a contextual footer of keys. Add an "attention" filter that shows only agents needing a human.
- Read status from Claude Code hooks and the status line JSON or transcript JSONL (`transcript_path`), not from screen scraping. Agent Deck treats hooks as the reliable path and screen reading as the fallback.
- claudectl's ideas map directly onto a cost gauge and approval queue: kill on budget, deny-wins approval rules, alerts at about 50% context, and loop and stall detection.
- A dependency task file (`depends_on`, output placeholders) is a good model for the task board. Gas Town's named roles show that a role or org view is valued.

### Gaps
- Crush (Charm), OpenAI Codex CLI and Aider TUI details: search returned nothing usable within the call budget.
- How Claude Code's in-app task list and teammates view render: not researched.
- The details of Gas Town's own terminal views (any dashboard or feed commands) beyond "runs in tmux" were not verified from primary docs.
- Star counts and adoption numbers for the newer tools were not checked.

## Patterns from well-loved ops TUIs (k9s, lazygit, lazydocker, btop, Toolong, Posting, Harlequin)

### Takeaway
These tools are loved for being keyboard-first and dense, with discoverable keys. k9s contributes a `:` command mode to jump between resource views, `/` regex, inverse and fuzzy filters, `?` help, and `esc` to back out of any mode. lazygit and lazydocker contribute fixed panes with Tab cycling and a status bar that shows only the keys that work right now. Toolong shows that a Textual app can tail and merge huge logs quickly.

### Cited Findings
- k9s command mode: `:pod`, `:pod ns-x`, `:pod /fred` (view with a filter), `:pod app=fred,env=dev` (labels), `:ctx`, `:ns`, `:pulses` (pulse overview), `:xray RESOURCE` (tree/X-ray view), `:q` — [k9s commands](https://k9scli.io/topics/commands/)
- k9s filter mode: `/regex`, `/!inverse`, `/-l label`, `/-f fuzzy`. `?` shows help, `ctrl-a` lists all aliases, and `esc` leaves a view, command or filter mode. `d/v/e/l` describe, view, edit and show logs. `ctrl-d` deletes after a confirm, and `ctrl-k` kills with no confirmation — [k9s commands](https://k9scli.io/topics/commands/)
- The lazygit-style template that other TUIs copy: a left navigator, Tab between panes, and a status bar showing the keys that work right now. Several k8s TUIs name Lens, lazygit, lazydocker and k9s as their inspirations — [kli wiki](https://github.com/bjarneo/kli/wiki); [km8](https://pkg.go.dev/github.com/vulcanshen/km8)
- lazydocker puts containers, images, volumes and logs behind one keyboard-driven dashboard. It is by the lazygit author and follows "same playbook, different domain" — [freeCodeCamp roundup](https://www.freecodecamp.org/news/essential-cli-tui-tools-for-developers/)
- Design essay principles: keyboard first with the mouse optional, every feature reachable without a mouse, high information density, and Esc always returns to a responsive interface — [DEV "Terminal Renaissance"](https://dev.to/hyperb1iss/the-terminal-renaissance-designing-beautiful-tuis-in-the-age-of-ai-24do)
- Some TUIs pair `?` help with a `Ctrl+K` command palette — [kli wiki](https://github.com/bjarneo/kli/wiki)
- Toolong (Textual): live tails logs, merges several files by auto-detected timestamp (`--merge`), pretty prints JSONL lines, highlights common web-server log formats, and opens multi-GB files as fast as small ones. `f1` opens help — [Toolong GitHub](https://github.com/Textualize/toolong)
- Harlequin (a SQL IDE) and Posting (an API client) are Textual apps that can be served to colleagues in a browser with textual-serve — [Textual blog: towards textual web applications](https://textual.textualize.io/blog/2024/09/08/towards-textual-web-applications/)

### Inferences
- Use a k9s-style `:` jump bar for views, such as `:agents`, `:tasks`, `:chan #eng`, `:dm alice`, `:approvals`, `:logs` and `:cost`, alongside Textual's Ctrl+P palette. Add `/` filtering on every list or table, with inverse and fuzzy variants.
- Keep a context-sensitive Footer (Textual's Footer shows active bindings) as the lazygit "keys that work now" bar.
- Put dangerous actions behind a confirmation (the k9s `ctrl-d` model), with a separate no-confirm kill for power users, for example to stop a runaway agent.
- Toolong's timestamp merge suits a unified log pane across agents. JSONL pretty printing suits agent transcripts.

### Gaps
- No primary sources were fetched for btop/htop (meters and graphs), gitui, or Elia. Patterns attributed to them, such as btop's braille graphs, are not cited here.
- No primary author write-ups (from Duffield or the k9s author) on why their designs work were found.

## Textual capabilities (current: v8.x in 2026) for building it

### Takeaway
Textual 8.x has every building block needed. DataTable, RichLog/Log, Markdown with a streaming API, TabbedContent, Sparkline, ProgressBar, Tree, Toast/notify, a fuzzy Ctrl+P command palette with custom providers, screens, modals and modes, `Screen.maximize` for zooming a pane, async and thread workers, and headless Pilot plus SVG snapshot testing. textual-serve or textual-web put the same app in a browser.

### Cited Findings
**Versions**
- v7.0.0 (2026-01-03), v8.0.0 (2026-02-16; `Select.BLANK` renamed to `Select.NULL`), v8.1.0 (2026-03-10; an experimental garbage-collection pause flag for scrolling), v8.2.6 (2026-04-13), v8.2.7 (2026-05-19), v8.2.8 (2026-06-30) — [v8.2.8](https://newreleases.io/project/github/Textualize/textual/release/v8.2.8); [v8.0.0](https://newreleases.io/project/github/Textualize/textual/release/v8.0.0); [v7.0.0](https://newreleases.io/project/github/Textualize/textual/release/v7.0.0); [v8.1.0](https://newreleases.io/project/github/Textualize/textual/release/v8.1.0)

**Widgets** (from the gallery)
- DataTable (configurable cursors), Log (line-oriented updates), RichLog (scrolling Rich renderables), Markdown and MarkdownViewer, Sparkline, ProgressBar (ETA and percent), TabbedContent, Tabs, ContentSwitcher, Collapsible, Digits (large numbers), ListView, OptionList, SelectionList, LoadingIndicator, TextArea (syntax highlighting), Input, Header, Footer (shows key bindings), Tree, DirectoryTree, Toast — [Textual widget gallery](https://textual.textualize.io/widget_gallery/)

**Streaming LLM text**
- `Markdown.append(fragment)` appends. `Markdown.get_stream(markdown)` returns a `MarkdownStream`: call `stream.write(chunk)` in a loop, then `await stream.stop()`. The docs warn that the widget may fall behind at around 20 appends per second, and that MarkdownStream merges updates to keep up — [Textual Markdown widget](https://textual.textualize.io/widgets/markdown/)

**Command palette**
- Opens with Ctrl+P (since v0.77; the old key was `ctrl+backslash`, configurable with `COMMAND_PALETTE_BINDING`). Matching is fuzzy. Custom `command.Provider` subclasses are registered in `COMMANDS` and implement `search()` (yielding `Hit`s scored with `matcher(query).match()`), plus optional `discover()`, `startup()` and `shutdown()`. `get_system_commands()` yields `SystemCommand`s. A screen-level `COMMANDS` attribute scopes commands to that screen. `ENABLE_COMMAND_PALETTE = False` turns the palette off — [Textual command palette guide](https://textual.textualize.io/guide/command_palette/)

**Screens, modals and modes**
- `push_screen(screen, callback)`. A `ModalScreen[T]` blocks app bindings and shows a translucent backdrop, and `dismiss(value)` returns a value. `push_screen_wait()` awaits the result but must run inside a worker. `MODES` maps names to screens, each mode with its own screen stack, switched with `switch_mode`. `DEFAULT_MODE` sets the starting mode — [Textual screens guide](https://textual.textualize.io/guide/screens/)

**Zooming a pane**
- `Screen.maximize`/`Screen.minimize`, `Widget.is_maximized`, `Widget.allow_maximize`, `Widget.ALLOW_MAXIMIZE` and `Screen.ALLOW_IN_MAXIMIZED_VIEW` were added in v0.78.0. Maximize is available from the command palette or by binding a key to the `screen.maximize` action. `action_maximize` maximizes the focused widget — [v0.78.0 release](https://newreleases.io/project/github/Textualize/textual/release/v0.78.0); [Screen API](https://textual.textualize.io/api/screen)

**Workers**
- `@work` starts a worker when the method is called, with no await. `exclusive=True` cancels earlier workers of the same group. `thread=True` is for blocking APIs. Thread workers must use `App.call_from_thread` or `post_message`, which is thread-safe, to touch the UI. `worker.cancel()` works for async workers, while threads must check `get_current_worker().is_cancelled`. `Worker.StateChanged` reports PENDING, RUNNING, CANCELLED, ERROR or SUCCESS. Pass `exit_on_error=False` so a failing worker doesn't crash the app — [Textual workers guide](https://textual.textualize.io/guide/workers/)

**Other app features**
- `App.suspend()` hands the terminal to an external editor. `action_suspend_process` is Ctrl+Z on Unix. Neither works under textual-web — [Textual app guide](https://textual.textualize.io/guide/app/)

**Testing**
- `async with app.run_test(size=(w,h)) as pilot:` with `pilot.press(...)`, `pilot.click(selector, offset=, times=)` and `pilot.pause()`. pytest-textual-snapshot's `snap_compare(app, press=..., terminal_size=..., run_before=...)` compares SVG screenshots. The first run fails until `pytest --snapshot-update` saves a baseline — [Textual testing guide](https://textual.textualize.io/guide/testing/)

**Browser serving**
- textual-serve is self-hosted and needs only a few lines (`server.serve()`). It uses a custom websocket protocol rather than exposing a shell, so users can't run commands the app author didn't intend. textual-web (beta) publishes apps on public URLs and can serve several apps from a TOML config. textual-serve calls itself the self-hosted equivalent of textual-web — [PyPI textual-serve](https://pypi.org/project/textual-serve); [PyPI textual-web](https://pypi.org/project/textual-web); [Textual blog](https://textual.textualize.io/blog/2024/09/08/towards-textual-web-applications/)

### Inferences
- Suggested architecture: one async worker per agent, or a single event-bus worker, that reads Claude Code hook events, status line JSON and transcript JSONL. It posts custom Messages (AgentStatusChanged, TokensUpdated, ApprovalRequested, ChatMessage), and widgets update reactive attributes. Coalesce updates, for example with `set_interval` at about 4 to 10 Hz for gauges. Claude Code itself debounces at 300 ms, and MarkdownStream already coalesces.
- Live agent output: use MarkdownStream for the focused agent, and RichLog or Log (cheaper) for background agents and the system log. Cap line counts. RichLog's `max_lines` is likely (not verified here).
- Modes for the major areas: `MODES = {"ops", "chat", "tasks", "approvals", "logs"}` bound to number keys. Use a ModalScreen for each approval decision and `Screen.maximize` (for example on `z`) to zoom a pane.
- Use Sparkline for tokens per minute per agent, ProgressBar for context-window percent and budget percent, and Digits for total company spend.
- Snapshot tests with fixed fake agent event streams give deterministic UI regression tests.

### Gaps
- Exact latest Textual version as of December 2026: the newest found was v8.2.8 (2026-06-30). Later releases may exist.
- Not verified from docs: RichLog `max_lines`, the grid layout CSS specifics, the theme API (`App.theme`, built-in themes), and the `notify()` signature. These are believed to exist but were not checked this session.
- No benchmark data was found on Textual throughput for many simultaneous streaming panes.

## Rendering a team graph or org chart in a terminal

### Takeaway
No dedicated source was found. The practical options visible in the research are a hierarchical Tree (Textual has a Tree widget; k9s's `:xray` presents resources as a tree) and a role roster grouped by function, as in Gas Town's named roles.

### Cited Findings
- Textual ships Tree and DirectoryTree widgets — [Textual widget gallery](https://textual.textualize.io/widget_gallery/)
- k9s's `:xray RESOURCE` view shows a resource and its related objects as a tree — [k9s commands](https://k9scli.io/topics/commands/)
- Gas Town organizes agents into named roles (Mayor, Polecats, Refinery, Witness, Deacon, Dogs, Crew) — [pkg.go.dev gastown](https://pkg.go.dev/github.com/steveyegge/gastown)

### Inferences
- Use a Textual Tree (CEO, then department leads, then agents) with a status glyph and color per node, and live labels such as tokens or the current task, updated through reactive state. Cycle the tree's role with a hotkey, like k9s's xray. A full node-and-edge graph is likely more trouble than it is worth in a terminal. Show communication edges ("who is messaging whom") as a recent-activity feed or an adjacency DataTable instead.

### Gaps
- No sources were gathered on ASCII or box-drawing graph layout libraries (such as graph-easy or Python options) or on existing terminal org-chart widgets. This needs a follow-up search if a true graph view is wanted.
