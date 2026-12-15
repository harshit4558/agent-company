"""Vanguard TUI: the Grid (home), the Board, and agent ident files. Cyberpunk theme.

Reads only. The engine (`hq engine`) does the work in its own process; this app polls SQLite and tails run logs."""

from __future__ import annotations

import datetime as dt
import random
import time
from pathlib import Path

from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.command import DiscoveryHit, Hit, Hits, Provider
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import DataTable, Footer, Input, Markdown, RichLog, Sparkline, Static, Tree

from .. import board, chat, db, engine, memory, paths, roster
from . import data

MAGENTA, CYAN, LIME, VIOLET, DIM, AMBER, RED = "#FF2E97", "#00F0FF", "#C6FF00", "#3A1F5D", "#9D8FC4", "#FFB000", "#FF3B5C"
STATUS_COLOR = {"working": LIME, "reviewing": CYAN, "waiting": AMBER, "idle": DIM, "failed": RED, "frozen": CYAN}
STATE_COLOR = {"ready": CYAN, "running": LIME, "review": MAGENTA, "needs_approval": AMBER, "blocked": RED,
               "done": DIM, "failed": RED, "cancelled": DIM, "backlog": DIM}
GLITCH = "▓▒░#@%&$*<>/\\|"
FX = {"on": True}  # `hq --fx low` turns effects off


def bar(fraction: float | None, width: int = 20) -> Text:
    f = max(0.0, min(1.0, fraction or 0.0))
    n = round(f * width)
    color = LIME if f < 0.6 else AMBER if f < 0.8 else RED
    t = Text("◢", style=VIOLET)
    t.append("█" * n, style=color)
    t.append("░" * (width - n), style=VIOLET)
    t.append("◤", style=VIOLET)
    return t


def scramble(text: str, revealed: int) -> str:
    """The first `revealed` characters are real; the rest are glitch noise (spaces stay spaces)."""
    return text[:revealed] + "".join(c if c in " \n│┃━─" else random.choice(GLITCH) for c in text[revealed:])


# ---------------------------------------------------------------- the Grid

class TopBar(Static):
    def refresh_from(self, conn, project_name: str) -> None:
        r = data.usage(conn)
        t = Text()
        t.append(" ▓▒░ V A N G U A R D ░▒▓ ", style=f"bold {MAGENTA}")
        t.append("  //grid  ", style=DIM)
        t.append(f"node: {project_name}", style=CYAN)
        online = engine.running_pid()
        t.append("   ● ENGINE ONLINE" if online else "   ○ ENGINE OFFLINE (hq start)",
                 style=f"bold {LIME}" if online else f"bold {RED}")
        t.append(f"    ⌁ {dt.datetime.now():%H:%M:%S}\n", style=DIM)
        t.append(" PRO WINDOW ", style=f"bold {CYAN}")
        if r and r.five_hour is not None:
            t.append_text(bar(r.five_hour))
            t.append(f" {r.five_hour:.0%}", style="bold")
            if r.five_hour_resets:
                t.append(f"  reset {dt.datetime.fromtimestamp(r.five_hour_resets):%H:%M}", style=DIM)
        else:
            t.append("◢ no reading yet ◤", style=DIM)
        if paths.paused_flag().exists():
            t.append("   ⏸ FROZEN", style=f"bold {CYAN}")
        n = data.pending_approvals(conn)
        if n:
            t.append(f"   ⚠ APPROVALS {n}", style=f"bold {AMBER}")
        self.update(t)


class GridScreen(Screen):
    BINDINGS = [
        Binding("enter", "ident", "ident file"),
        Binding("b", "app.switch_mode('board')", "board"),
        Binding("a", "app.switch_mode('approvals')", "approvals"),
        Binding("r", "app.switch_mode('crew')", "crew"),
        Binding("c", "app.switch_mode('comms')", "comms"),
        Binding("m", "app.switch_mode('library')", "library"),
        Binding("l", "app.switch_mode('ledger')", "ledger"),
        Binding("p", "app.toggle_freeze", "freeze"),
        Binding("q", "app.quit", "quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        with Horizontal():
            crew = DataTable(id="crew", classes="pane", cursor_type="row", show_header=False)
            crew.border_title = "//CREW"
            yield crew
            live = RichLog(id="live", classes="pane", wrap=True, markup=False, max_lines=2000, min_width=20)
            live.border_title = "//LIVE"
            yield live
            with Vertical(id="side"):
                counts = Static(id="board-counts", classes="pane")
                counts.border_title = "//BOARD"
                yield counts
                with Vertical(id="today", classes="pane") as today:
                    today.border_title = "//TODAY"
                    yield Static(id="today-text")
                    yield Sparkline([0] * 12, id="today-spark")
        ticker = Static(id="ticker")
        ticker.border_title = "//FEED"
        yield ticker
        yield Footer()

    def on_mount(self) -> None:
        self.focused_agent: str | None = None
        self.log_path: Path | None = None
        self.log_offset = 0
        self.crew_ids: list[str] = []
        table = self.query_one("#crew", DataTable)
        table.add_columns("s", "name", "doing")
        self.refresh_all()
        self.set_interval(0.5, self.refresh_all)
        self.query_one("#crew").focus()

    def refresh_all(self) -> None:
        conn = self.app.conn
        projects = board.list_projects(conn)
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in projects) or "no project yet")
        self._refresh_crew(conn)
        self._refresh_side(conn)
        self._refresh_ticker(conn)
        self._refresh_live(conn)

    def _refresh_crew(self, conn) -> None:
        table = self.query_one("#crew", DataTable)
        rows = data.crew(conn, self.app.crew)
        ids = [r.agent.id for r in rows]
        cursor = table.cursor_row
        selected = self.crew_ids[cursor] if self.crew_ids and 0 <= cursor < len(self.crew_ids) else None
        table.clear()
        for r in rows:
            c = STATUS_COLOR[r.status]
            table.add_row(Text(data.GLYPH[r.status], style=c),
                          Text(f"{r.agent.emblem} {r.agent.name}", style=f"bold {c}" if r.status != "idle" else ""),
                          Text(r.doing[:16], style=c if r.status != "idle" else DIM), key=r.agent.id)
        self.crew_ids = ids
        if selected in ids:
            table.move_cursor(row=ids.index(selected), animate=False)

    def _refresh_side(self, conn) -> None:
        counts = data.board_counts(conn)
        t = Text()
        for state in ("ready", "running", "review", "needs_approval", "blocked", "done"):
            label = {"running": "live", "needs_approval": "needs you"}.get(state, state)
            t.append(f"{label:<11}", style=STATE_COLOR[state])
            t.append(f"{counts[state]:>4}\n", style="bold")
        self.query_one("#board-counts", Static).update(t)
        n_runs, n_done, hours = data.runs_today(conn)
        self.query_one("#today-text", Static).update(
            Text.assemble(("runs ", DIM), (f"{n_runs}", "bold"), ("   jobs done ", DIM), (f"{n_done}", "bold")))
        self.query_one("#today-spark", Sparkline).data = hours

    def _refresh_ticker(self, conn) -> None:
        evs = data.events(conn, limit=3)
        t = Text()
        for e in evs:
            t.append(" ⌁ ", style=MAGENTA)
            t.append(f"{dt.datetime.fromtimestamp(e['ts']):%H:%M} ", style=DIM)
            t.append(f"{e['actor']} ", style=CYAN)
            t.append(e["text"].splitlines()[0][:70])
        self.query_one("#ticker", Static).update(t)

    def _refresh_live(self, conn) -> None:
        live = self.query_one("#live", RichLog)
        path = data.current_log(conn, self.focused_agent)
        if path != self.log_path:
            self.log_path, self.log_offset = path, 0
            live.clear()
            row = conn.execute("SELECT r.agent_id, r.ticket_id, t.title FROM runs r JOIN tickets t ON t.id=r.ticket_id "
                               "WHERE r.log_path=?", (str(path),)).fetchone() if path else None
            if row:
                a = self.app.crew.agents.get(row["agent_id"])
                live.border_title = f"//LIVE ▸ {a.name.upper() if a else row['agent_id']} · job #{row['ticket_id']}"
            else:
                live.border_title = "//LIVE"
                live.write(Text("no runs yet. add a ticket and start the engine.", style=DIM))
        if not path:
            return
        lines, self.log_offset = data.read_log(path, self.log_offset)
        for e in lines:
            live.write(render_event(e))

    def action_ident(self) -> None:
        table = self.query_one("#crew", DataTable)
        if self.crew_ids:
            self.app.push_screen(IdentScreen(self.crew_ids[table.cursor_row]))

    @on(DataTable.RowHighlighted, "#crew")
    def _focus_agent(self, ev: DataTable.RowHighlighted) -> None:
        if ev.row_key and ev.row_key.value != self.focused_agent:
            self.focused_agent = ev.row_key.value
            self.log_path = None  # forces the live pane to switch

    @on(DataTable.RowSelected, "#crew")
    def _open(self, ev: DataTable.RowSelected) -> None:
        self.app.push_screen(IdentScreen(ev.row_key.value))


def render_event(e: dict) -> Text:
    k = e.get("kind")
    t = Text()
    if k == "start":
        t.append(f"⌁ LINK ESTABLISHED · {e.get('agent')} on {e.get('model')}", style=f"bold {MAGENTA}")
    elif k == "tool":
        t.append("⟩ ", style=MAGENTA)
        t.append(f"{e.get('tool', '').lower():<6} ", style=CYAN)
        t.append(_tool_arg(e.get("input", "")))
    elif k == "tool_result":
        out = (e.get("output") or "").strip().splitlines()
        t.append("  " + (out[-1][:100] if out else ""), style=RED if e.get("error") else DIM)
    elif k == "text":
        t.append("» ", style=LIME)
        t.append((e.get("text") or "")[:400])
    elif k == "guard" and not e.get("allow"):
        t.append(f"⛔ blocked {e.get('tool')}: {e.get('reason', '')[:100]}", style=AMBER)
    elif k == "end":
        rep = e.get("report") or {}
        if rep:
            ok = rep.get("outcome") == "done"
            t.append(("✓ " if ok else "✗ ") + f"{rep.get('outcome')} ", style=f"bold {LIME if ok else RED}")
            if rep.get("verdict") not in (None, "N/A"):
                t.append(f"[{rep['verdict']}] ", style=f"bold {CYAN}")
            t.append(rep.get("summary", "")[:300])
        else:
            t.append(f"✗ run ended: {e.get('error')}", style=RED)
        t.append("\n⌁ LINK CLOSED", style=DIM)
    return t


def _tool_arg(raw: str) -> str:
    import json
    try:
        d = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return str(raw)[:100]
    v = d.get("command") or d.get("file_path") or d.get("pattern") or d.get("path") or ""
    if isinstance(v, str) and "/worktrees/" in v:
        v = v.split("/worktrees/", 1)[1].split("/", 1)[-1]
    return str(v)[:100]


# ---------------------------------------------------------------- the Board

class BoardScreen(Screen):
    BINDINGS = [
        Binding("g", "app.switch_mode('grid')", "grid"),
        Binding("r", "app.switch_mode('crew')", "crew"),
        Binding("a", "toggle_all", "show done"),
        Binding("p", "app.toggle_freeze", "freeze"),
        Binding("q", "app.quit", "quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        table = DataTable(id="board-table", classes="pane", cursor_type="row", zebra_stripes=False)
        table.border_title = "//BOARD"
        yield table
        yield Footer()

    def on_mount(self) -> None:
        self.show_all = False
        t = self.query_one(DataTable)
        t.add_columns("#", "state", "kind", "agent", "title", "tries")
        self.refresh_all()
        self.set_interval(1.0, self.refresh_all)
        t.focus()

    def action_toggle_all(self) -> None:
        self.show_all = not self.show_all
        self.refresh_all()

    def refresh_all(self) -> None:
        conn = self.app.conn
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in board.list_projects(conn)) or "-")
        table = self.query_one(DataTable)
        cursor = table.cursor_row
        table.clear()
        order = {s: i for i, s in enumerate(("needs_approval", "blocked", "running", "review", "ready", "backlog",
                                              "done", "failed", "cancelled"))}
        tickets = sorted(board.list_tickets(conn), key=lambda t: (order[t.state], -t.priority, t.id))
        for tk in tickets:
            if not self.show_all and tk.state in ("done", "cancelled"):
                continue
            a = self.app.crew.agents.get(tk.assignee or "")
            label = {"running": "live", "needs_approval": "needs you"}.get(tk.state, tk.state)
            table.add_row(Text(f"{tk.id}", style=DIM), Text(label, style=STATE_COLOR[tk.state]),
                          Text(tk.kind, style=DIM), Text(f"{a.emblem} {a.name}" if a else tk.role, style=CYAN),
                          tk.title[:70], Text(str(tk.attempts) if tk.attempts else "", style=AMBER), key=str(tk.id))
        if table.row_count:
            table.move_cursor(row=min(cursor, table.row_count - 1), animate=False)


# ---------------------------------------------------------------- help + command palette

HELP_KEYS = [
    ("SCREENS", [("g", "Grid (home)"), ("b", "Board"), ("a", "Approvals"), ("r", "Crew (org chart)"),
                 ("c", "Comms (chat)"), ("m", "Library (memory)"), ("l", "Ledger (usage)")]),
    ("ANYWHERE", [("? ", "this help"), (": / ctrl+p", "command palette: ask Rook, talk, open an agent, jump"),
                  ("p", "freeze / unfreeze the crew"), ("q", "close the UI (the crew keeps working)")]),
    ("ON A LIST", [("↑ ↓", "move"), ("enter", "open (an agent's ident file, a channel…)"), ("esc", "back")]),
    ("APPROVALS", [("y", "approve"), ("n", "reject (cancels the job)")]),
    ("COMMS", [("type + enter", "send (@nova picks Nova; Echo answers otherwise)"), ("ctrl+n", "next channel")]),
]


class HelpScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "close"), Binding("question_mark", "dismiss", "close"),
                Binding("q", "dismiss", "close")]

    def compose(self) -> ComposeResult:
        t = Text()
        t.append("▓▒░ V A N G U A R D ░▒▓\n", style=f"bold {MAGENTA}")
        t.append("an AI company in your terminal\n\n", style=DIM)
        for section, rows in HELP_KEYS:
            t.append(f"◢ {section}\n", style=f"bold {CYAN}")
            for k, what in rows:
                t.append(f"   {k:<14}", style=f"bold {AMBER}")
                t.append(f"{what}\n")
            t.append("\n")
        t.append("From any terminal: hq help · hq ask \"...\" · hq say \"...\" · hq stop", style=DIM)
        with Vertical(id="ident"):
            yield Static(t)


class CrewCommands(Provider):
    """Ctrl+P / ':' commands: jump to screens, open agents, freeze, and type a request for Rook or the crew."""

    def _static(self):
        app = self.app
        yield ("Go to Grid", lambda: app.switch_mode("grid"), "home screen")
        yield ("Go to Board", lambda: app.switch_mode("board"), "all tickets")
        yield ("Go to Approvals", lambda: app.switch_mode("approvals"), "what needs you")
        yield ("Go to Crew", lambda: app.switch_mode("crew"), "org chart")
        yield ("Go to Comms", lambda: app.switch_mode("comms"), "chat with the crew")
        yield ("Go to Library", lambda: app.switch_mode("library"), "company memory")
        yield ("Go to Ledger", lambda: app.switch_mode("ledger"), "usage")
        yield ("Freeze / unfreeze the crew", app.action_toggle_freeze, "stop or allow new runs")
        yield ("Help", lambda: app.push_screen(HelpScreen()), "all keys")
        for a in app.crew.agents.values():
            yield (f"Open {a.name}'s ident file", lambda a=a: app.push_screen(IdentScreen(a.id)),
                   f"{a.emblem} {a.title}")

    async def discover(self) -> Hits:
        for name, fn, help_ in self._static():
            yield DiscoveryHit(name, fn, help=help_)

    async def search(self, query: str) -> Hits:
        matcher = self.matcher(query)
        for name, fn, help_ in self._static():
            score = matcher.match(name)
            if score > 0:
                yield Hit(score, matcher.highlight(name), fn, help=help_)
        q = query.strip()
        if len(q) > 3:
            yield Hit(0.5, Text.assemble(("Ask Rook to plan: ", f"bold {MAGENTA}"), q),
                      lambda q=q: self.app.ask_rook(q), help="becomes tickets on the board")
            yield Hit(0.4, Text.assemble(("Say to the crew: ", f"bold {CYAN}"), q),
                      lambda q=q: self.app.say(q), help="Echo answers (or whoever you @mention)")


# ---------------------------------------------------------------- approvals

class ApprovalsScreen(Screen):
    BINDINGS = [
        Binding("y", "decide(True)", "approve"),
        Binding("n", "decide(False)", "reject"),
        Binding("g", "app.switch_mode('grid')", "grid"),
        Binding("b", "app.switch_mode('board')", "board"),
        Binding("q", "app.quit", "quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        with Horizontal():
            table = DataTable(id="appr-table", classes="pane", cursor_type="row")
            table.border_title = "//NEEDS YOU"
            yield table
            detail = Static(id="appr-detail", classes="pane")
            detail.border_title = "//DETAIL"
            yield detail
        yield Footer()

    def on_mount(self) -> None:
        self.ids: list[int] = []
        t = self.query_one(DataTable)
        t.add_columns("id", "from", "job", "what")
        self.refresh_all()
        self.set_interval(1.0, self.refresh_all)
        t.focus()

    def refresh_all(self) -> None:
        conn = self.app.conn
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in board.list_projects(conn)) or "-")
        table = self.query_one(DataTable)
        cursor = table.cursor_row
        rows = board.pending_approvals(conn)
        table.clear()
        self.ids = [r["id"] for r in rows]
        for r in rows:
            a = self.app.crew.agents.get(r["asked_by"])
            who = f"{a.emblem} {a.name}" if a else r["asked_by"]
            table.add_row(Text(str(r["id"]), style=AMBER), Text(who, style=CYAN), f"#{r['ticket_id']}",
                          r["what"].splitlines()[0][:60], key=str(r["id"]))
        if rows:
            table.move_cursor(row=min(cursor, len(rows) - 1), animate=False)
        self._show_detail()

    def _show_detail(self) -> None:
        detail = self.query_one("#appr-detail", Static)
        table = self.query_one(DataTable)
        if not self.ids:
            detail.update(Text("Nothing needs you. The crew is handling it.", style=DIM))
            return
        aid = self.ids[min(table.cursor_row, len(self.ids) - 1)]
        r = self.app.conn.execute("SELECT * FROM approvals WHERE id=?", (aid,)).fetchone()
        t = Text()
        t.append(f"[{aid}] from {r['asked_by']} · ticket #{r['ticket_id']}\n\n", style=f"bold {AMBER}")
        t.append(r["what"] + "\n\n")
        t.append("y approve · n reject (cancels the job)\n", style=DIM)
        t.append("For a note or an allowed command, use:\n", style=DIM)
        t.append(f"  hq approve {aid} --note '...' --allow '<exact command>'\n  hq reject {aid} --note '...'", style=CYAN)
        detail.update(t)

    @on(DataTable.RowHighlighted, "#appr-table")
    def _hl(self, _ev) -> None:
        self._show_detail()

    def action_decide(self, approve: bool) -> None:
        if not self.ids:
            return
        aid = self.ids[min(self.query_one(DataTable).cursor_row, len(self.ids) - 1)]
        outcome = board.decide(self.app.conn, aid, approve=approve)
        self.notify(outcome, title="⌁ APPROVED" if approve else "⌁ REJECTED")
        self.refresh_all()


# ---------------------------------------------------------------- crew (org chart)

DIVISIONS = [
    ("COMMAND", ("director", "ops", "frontdesk")),
    ("ENGINEERING", ("architect", "engineer", "junior", "research", "devops", "debugger")),
    ("QUALITY", ("reviewer", "qa", "security")),
    ("KNOWLEDGE", ("intel", "librarian", "writer")),
]


class CrewScreen(Screen):
    BINDINGS = [
        Binding("g", "app.switch_mode('grid')", "grid"),
        Binding("b", "app.switch_mode('board')", "board"),
        Binding("a", "app.switch_mode('approvals')", "approvals"),
        Binding("q", "app.quit", "quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        tree: Tree = Tree(Text("▓▒░ VANGUARD ░▒▓", style=f"bold {MAGENTA}"), id="crew-tree", classes="pane")
        tree.border_title = "//CREW · enter = ident file"
        yield tree
        yield Footer()

    def on_mount(self) -> None:
        self.build_tree()
        self.set_interval(1.0, self.build_tree)
        self.query_one(Tree).focus()

    def build_tree(self) -> None:
        conn = self.app.conn
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in board.list_projects(conn)) or "-")
        tree = self.query_one(Tree)
        status = {r.agent.id: r for r in data.crew(conn, self.app.crew)}
        line = tree.cursor_line
        tree.clear()
        tree.root.expand()
        for div, roles in DIVISIONS:
            node = tree.root.add(Text(f"◢ {div}", style=f"bold {CYAN}"), expand=True)
            for a in self.app.crew.agents.values():
                if a.role in roles:
                    r = status[a.id]
                    c = STATUS_COLOR[r.status]
                    label = Text.assemble((f"{data.GLYPH[r.status]} ", c), (f"{a.emblem} {a.name:<8}", f"bold {c}"),
                                          (f" {a.handle:<13}", DIM), (f" {a.model:<7}", MAGENTA),
                                          (f" {r.doing[:40]}", c if r.status != "idle" else DIM))
                    node.add_leaf(label, data=a.id)
        machine = tree.root.add(Text("◢ MACHINERY (plain code)", style=f"bold {CYAN}"), expand=True)
        for d in self.app.crew.daemons.values():
            machine.add_leaf(Text.assemble((f"≡ {d.emblem} {d.name:<12}", f"bold {LIME}"), (f" {d.handle}", DIM),
                                           (f"  \"{d.line}\"", DIM)))
        tree.cursor_line = line

    @on(Tree.NodeSelected)
    def _open(self, ev: Tree.NodeSelected) -> None:
        if ev.node.data:
            self.app.push_screen(IdentScreen(ev.node.data))


# ---------------------------------------------------------------- comms (chat)

class CommsScreen(Screen):
    BINDINGS = [
        Binding("escape", "app.switch_mode('grid')", "grid"),
        Binding("ctrl+n", "next_channel", "next channel"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        with Horizontal():
            chans = DataTable(id="chans", classes="pane", cursor_type="row", show_header=False)
            chans.border_title = "//CHANNELS"
            yield chans
            with Vertical(id="chat-col"):
                log = RichLog(id="chat-log", classes="pane", wrap=True, markup=False, min_width=20)
                log.border_title = "//#HQ"
                yield log
                yield Input(placeholder="message the crew… (@nova to pick someone, Enter to send)", id="chat-input")
        yield Footer()

    def on_mount(self) -> None:
        self.channel = chat.DEFAULT_CHANNEL
        self.last_id = 0
        t = self.query_one("#chans", DataTable)
        t.add_column("ch")
        for ch in chat.channels(self.app.conn, self.app.crew):
            a = self.app.crew.agents.get(ch[1:]) if ch.startswith("@") else None
            t.add_row(Text(f"{a.emblem} {a.name}" if a else ch, style=CYAN if a else f"bold {MAGENTA}"), key=ch)
        self.refresh_all()
        self.set_interval(0.5, self.refresh_all)
        self.query_one("#chat-input", Input).focus()

    def refresh_all(self) -> None:
        conn = self.app.conn
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in board.list_projects(conn)) or "-")
        log = self.query_one("#chat-log", RichLog)
        for m in chat.recent(conn, self.channel, limit=200, after_id=self.last_id):
            self.last_id = m["id"]
            log.write(self.render_msg(m))
        busy = conn.execute("SELECT t.assignee FROM tickets t JOIN messages m ON m.ticket_id=t.id "
                            "WHERE m.channel=? AND t.kind='chat' AND t.state IN ('ready','running') LIMIT 1",
                            (self.channel,)).fetchone()
        name = self.app.crew.agents.get(busy["assignee"]).name if busy and busy["assignee"] in self.app.crew.agents else None
        log.border_subtitle = f"{name} is typing ▒▓█▓▒" if name else ""

    def render_msg(self, m: dict) -> Text:
        t = Text()
        t.append(f"{dt.datetime.fromtimestamp(m['ts']):%H:%M} ", style=DIM)
        if m["sender"] == "user":
            t.append("you ", style=f"bold {AMBER}")
        elif m["sender"] in self.app.crew.agents:
            a = self.app.crew.agents[m["sender"]]
            t.append(f"{a.emblem} {a.name} ", style=f"bold {MAGENTA}")
        else:
            t.append(f"≡ {m['sender']} ", style=f"bold {LIME}")
        t.append(m["text"])
        return t

    def switch_to(self, ch: str) -> None:
        self.channel, self.last_id = ch, 0
        log = self.query_one("#chat-log", RichLog)
        log.clear()
        a = self.app.crew.agents.get(ch[1:]) if ch.startswith("@") else None
        log.border_title = f"//DM {a.name.upper()}" if a else f"//{ch.upper()}"
        self.refresh_all()

    @on(DataTable.RowSelected, "#chans")
    def _pick(self, ev: DataTable.RowSelected) -> None:
        self.switch_to(ev.row_key.value)
        self.query_one("#chat-input", Input).focus()

    def action_next_channel(self) -> None:
        t = self.query_one("#chans", DataTable)
        t.move_cursor(row=(t.cursor_row + 1) % t.row_count)
        self.switch_to(list(t.rows)[t.cursor_row].value)

    @on(Input.Submitted, "#chat-input")
    def _send(self, ev: Input.Submitted) -> None:
        text = ev.value.strip()
        if not text:
            return
        try:
            chat.user_says(self.app.conn, self.app.crew, text, channel=self.channel)
        except ValueError as e:
            self.notify(str(e), severity="error")
            return
        ev.input.value = ""
        self.refresh_all()


# ---------------------------------------------------------------- library (memory)

class LibraryScreen(Screen):
    BINDINGS = [
        Binding("g", "app.switch_mode('grid')", "grid"),
        Binding("c", "app.switch_mode('comms')", "comms"),
        Binding("q", "app.quit", "quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        with Horizontal():
            files = DataTable(id="lib-files", classes="pane", cursor_type="row", show_header=False)
            files.border_title = "//LIBRARY"
            yield files
            view = Markdown(id="lib-view", classes="pane")
            view.border_title = "//INDEX.md"
            yield view
        yield Footer()

    def on_mount(self) -> None:
        self.paths: list[Path] = []
        self.refresh_files()
        self.set_interval(3.0, self.refresh_files)
        self.query_one("#lib-files").focus()

    def refresh_files(self) -> None:
        conn = self.app.conn
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in board.list_projects(conn)) or "-")
        t = self.query_one("#lib-files", DataTable)
        files = memory.files()
        if files == self.paths:
            return
        cursor = t.cursor_row
        self.paths = files
        t.clear(columns=True)
        t.add_column("file")
        for f in files:
            label = f.name if f.parent == memory.root() else f"{f.parent.name}/{f.stem}"
            t.add_row(Text(label, style=f"bold {MAGENTA}" if f.name == "INDEX.md" else CYAN), key=str(f))
        n = len(memory.pending())
        t.border_subtitle = f"{n} waiting for Codex" if n else ""
        t.move_cursor(row=min(cursor, len(files) - 1), animate=False)
        self.show(files[min(cursor, len(files) - 1)])

    def show(self, f: Path) -> None:
        view = self.query_one("#lib-view", Markdown)
        view.border_title = f"//{f.name}"
        view.update(f.read_text(encoding="utf-8") if f.exists() else "_missing_")

    @on(DataTable.RowHighlighted, "#lib-files")
    def _hl(self, ev: DataTable.RowHighlighted) -> None:
        if ev.row_key and ev.row_key.value:
            self.show(Path(ev.row_key.value))


# ---------------------------------------------------------------- ledger (usage)

def fmt_tokens(n: float) -> str:
    return f"{n / 1e6:.2f}M" if n >= 1e6 else f"{n / 1e3:.1f}K" if n >= 1e3 else f"{n:.0f}"


class LedgerScreen(Screen):
    BINDINGS = [
        Binding("g", "app.switch_mode('grid')", "grid"),
        Binding("b", "app.switch_mode('board')", "board"),
        Binding("q", "app.quit", "quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="topbar")
        with Horizontal():
            with Vertical(id="ledger-left"):
                by_agent = DataTable(id="by-agent", classes="pane", cursor_type="row")
                by_agent.border_title = "//BY AGENT"
                yield by_agent
                by_model = DataTable(id="by-model", classes="pane", cursor_type="none")
                by_model.border_title = "//BY MODEL"
                yield by_model
            with Vertical(id="ledger-right"):
                with Vertical(id="window-box", classes="pane") as box:
                    box.border_title = "//PRO WINDOW (recent readings)"
                    yield Static(id="window-text")
                    yield Sparkline([0], id="window-spark")
                with Vertical(id="days-box", classes="pane") as box2:
                    box2.border_title = "//TOKENS PER DAY (14d)"
                    yield Static(id="days-text")
                    yield Sparkline([0], id="days-spark")
                top = DataTable(id="top-tickets", classes="pane", cursor_type="none")
                top.border_title = "//HEAVIEST JOBS"
                yield top
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#by-agent", DataTable).add_columns("agent", "runs", "tokens", "share", "out", "avg turns", "errors")
        self.query_one("#by-model", DataTable).add_columns("model", "runs", "tokens", "cache hits", "out")
        self.query_one("#top-tickets", DataTable).add_columns("#", "job", "runs", "tokens")
        self.refresh_all()
        self.set_interval(2.0, self.refresh_all)

    def refresh_all(self) -> None:
        conn = self.app.conn
        self.query_one(TopBar).refresh_from(conn, ", ".join(p.name for p in board.list_projects(conn)) or "-")
        agents = data.ledger_by(conn, "agent_id")
        total = sum(r["tokens"] for r in agents) or 1
        t = self.query_one("#by-agent", DataTable)
        t.clear()
        for r in agents:
            a = self.app.crew.agents.get(r["key"])
            t.add_row(Text(f"{a.emblem} {a.name}" if a else r["key"], style=CYAN), str(r["runs"]),
                      fmt_tokens(r["tokens"]), bar(r["tokens"] / total, 10), fmt_tokens(r["out"]),
                      f"{r['turns']:.0f}", Text(str(r["errors"] or ""), style=RED))
        m = self.query_one("#by-model", DataTable)
        m.clear()
        for r in data.ledger_by(conn, "model"):
            hit = r["cached"] / r["tokens"] if r["tokens"] else 0
            m.add_row(Text(str(r["key"]), style=MAGENTA), str(r["runs"]), fmt_tokens(r["tokens"]),
                      f"{hit:.0%}", fmt_tokens(r["out"]))
        hist = data.window_history(conn)
        u = data.usage(conn)
        self.query_one("#window-text", Static).update(
            Text.assemble(("now ", DIM), (f"{u.five_hour:.0%}" if u and u.five_hour is not None else "-", "bold"),
                          ("   week ", DIM), (f"{u.seven_day:.0%}" if u and u.seven_day is not None else "-", "bold"),
                          ("   readings ", DIM), (str(len(hist)), "")))
        self.query_one("#window-spark", Sparkline).data = hist or [0]
        days = data.ledger_days(conn)
        self.query_one("#days-text", Static).update(
            Text.assemble(("today ", DIM), (fmt_tokens(days[-1]), "bold"), ("   14 days ", DIM),
                          (fmt_tokens(sum(days)), "bold")))
        self.query_one("#days-spark", Sparkline).data = days
        top = self.query_one("#top-tickets", DataTable)
        top.clear()
        for r in data.top_tickets(conn):
            top.add_row(Text(str(r["id"]), style=DIM), r["title"][:40], str(r["runs"]), fmt_tokens(r["tokens"]))


# ---------------------------------------------------------------- ident files

class IdentScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "disconnect"), Binding("q", "dismiss", "disconnect")]

    def __init__(self, agent_id: str):
        super().__init__()
        self.agent_id = agent_id

    def compose(self) -> ComposeResult:
        with Vertical(id="ident"):
            yield Static(id="ident-body")
        yield Footer()

    def on_mount(self) -> None:
        a = self.app.crew.agents[self.agent_id]
        box = self.query_one("#ident")
        box.border_title = f"▓▒░ IDENT // {ident_code(a.id)} ░▒▓"
        self.final = self.render_file()
        self.plain = self.final.plain
        self.revealed = 0
        if FX["on"]:
            self.query_one("#ident-body", Static).update(Text("⌁ LINK ESTABLISHED ⌁ DECRYPTING IDENT…",
                                                              style=f"bold {MAGENTA}"))
            self.timer = self.set_interval(1 / 30, self._decrypt)
        else:
            self.query_one("#ident-body", Static).update(self.final)

    def _decrypt(self) -> None:
        self.revealed += max(12, len(self.plain) // 40)
        body = self.query_one("#ident-body", Static)
        if self.revealed >= len(self.plain):
            self.timer.stop()
            body.update(self.final)
        else:
            body.update(Text(scramble(self.plain, self.revealed), style=CYAN))

    def render_file(self) -> Text:
        app = self.app
        a = app.crew.agents[self.agent_id]
        st = data.agent_stats(app.conn, app.crew, a.id)
        crewrow = next((r for r in data.crew(app.conn, app.crew) if r.agent.id == a.id), None)
        status = crewrow.status if crewrow else "idle"
        tier = 3 if a.readonly else 6 if a.model == "haiku" else 7
        t = Text()
        t.append(f"ACCESS TIER ", style=DIM)
        t.append("▰" * tier + "▱" * (10 - tier), style=MAGENTA)
        t.append(f" {tier}\n\n", style="bold")
        t.append(f"   {a.emblem}   ", style=f"bold {MAGENTA}")
        t.append(" ".join(a.name.upper()), style=f"bold {CYAN}")
        t.append(f"        {data.GLYPH[status]} {data.STATUS_WORD[status].upper()}\n",
                 style=f"bold {STATUS_COLOR[status]}")
        t.append(f"       handle  ", style=DIM)
        t.append(f"{a.handle}\n")
        t.append(f"       crew    ", style=DIM)
        t.append(f"{a.title} · role {a.role}" + (f" · escalates to {app.crew.get(a.escalate).name}" if a.escalate else "") + "\n")
        t.append(f"       core    ", style=DIM)
        t.append(f"{a.model} · {len(a.tools)} tools · {a.max_turns} turns max" + (" · read-only" if a.readonly else "") + "\n")
        if st.current:
            t.append(f"       job     ", style=DIM)
            t.append(f"#{st.current['ticket']} {st.current['title']}\n", style=LIME)
        t.append(f"\n   » {a.line} «\n", style=f"italic {AMBER}")

        t.append("\n━━ //STATS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n", style=VIOLET)
        rate = st.succeeded / st.jobs if st.jobs else 0
        rows = [("jobs run", f"{st.jobs}"), ("success", f"{rate:.0%}" if st.jobs else "-"),
                ("first-try", f"{st.first_try}/{st.first_try_of}" if st.first_try_of else "-"),
                ("avg job", f"{st.avg_turns:.0f} turns" if st.jobs else "-"),
                ("usage share", f"{st.share:.0%} of crew ({st.tokens:,} tokens)")]
        for k, v in rows:
            t.append(f"   {k:<13}", style=DIM)
            t.append(f"{v}\n")
        t.append(f"   {'last 10':<13}", style=DIM)
        for good in st.last10:
            t.append("✓ " if good else "✗ ", style=LIME if good else RED)
        t.append("-\n" if not st.last10 else "\n")
        t.append(f"   {'signal (14d)':<13}", style=DIM)
        t.append(spark(st.activity14) + "\n", style=CYAN)

        t.append("\n━━ //SKILL TREE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n", style=VIOLET)
        if st.skills:
            for name, lv in st.skills:
                t.append(f"   {name:<18}", style=DIM)
                t.append("▰" * lv + "▱" * (10 - lv), style=MAGENTA)
                t.append(f"  LV {lv}\n", style="bold")
        else:
            t.append("   no skills logged yet: levels grow with finished jobs\n", style=DIM)

        t.append("\n━━ //ACHIEVEMENTS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n   ", style=VIOLET)
        for name, got in st.achievements:
            t.append(f"◆ {name}   " if got else f"◇ {scramble(name, 0)}   ", style=f"bold {LIME}" if got else VIOLET)
        t.append("\n")

        if st.linked:
            t.append("\n━━ //LINKED WITH ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n", style=VIOLET)
            for other, n in st.linked:
                o = app.crew.agents.get(other)
                t.append(f"   {o.emblem if o else '?'} {o.name if o else other:<10}", style=CYAN)
                t.append(f"{n} shared job(s)\n", style=DIM)

        mem = data.lessons(a.id)
        t.append("\n━━ //MEMORY SHARDS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n", style=VIOLET)
        for m in mem or ["none yet: Codex files lessons here as the agent works"]:
            t.append(f"   ⟩ {m}\n", style="" if mem else DIM)

        t.append("\n━━ //JOB LOG ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n", style=VIOLET)
        for r in st.recent or []:
            t.append("   ✓ " if r["ok"] else "   ✗ ", style=LIME if r["ok"] else RED)
            t.append(f"#{r['ticket']:<4}{r['title'][:44]:<46}", style="")
            t.append(f"{r['state']:<10}{r['turns']} turns\n", style=DIM)
        if not st.recent:
            t.append("   no jobs yet\n", style=DIM)
        return t


def spark(values: list[int]) -> str:
    blocks = "▁▂▃▄▅▆▇█"
    top = max(values) if values and max(values) else 1
    return "".join(blocks[min(7, round(v / top * 7))] for v in values)


def ident_code(agent_id: str) -> str:
    s = agent_id.upper().ljust(4, "X")
    return f"0x{s[:2].replace('O', '0')}-{s[2:5].replace('O', '0')}"


# ---------------------------------------------------------------- help + command palette

HELP_KEYS = [
    ("SCREENS", [("g", "Grid (home)"), ("b", "Board"), ("a", "Approvals"), ("r", "Crew (org chart)"),
                 ("c", "Comms (chat)"), ("m", "Library (memory)"), ("l", "Ledger (usage)")]),
    ("ANYWHERE", [("? ", "this help"), (": / ctrl+p", "command palette: ask Rook, talk, open an agent, jump"),
                  ("p", "freeze / unfreeze the crew"), ("q", "close the UI (the crew keeps working)")]),
    ("ON A LIST", [("↑ ↓", "move"), ("enter", "open (an agent's ident file, a channel…)"), ("esc", "back")]),
    ("APPROVALS", [("y", "approve"), ("n", "reject (cancels the job)")]),
    ("COMMS", [("type + enter", "send (@nova picks Nova; Echo answers otherwise)"), ("ctrl+n", "next channel")]),
]


class HelpScreen(ModalScreen):
    BINDINGS = [Binding("escape", "dismiss", "close"), Binding("question_mark", "dismiss", "close"),
                Binding("q", "dismiss", "close")]

    def compose(self) -> ComposeResult:
        t = Text()
        t.append("▓▒░ V A N G U A R D ░▒▓\n", style=f"bold {MAGENTA}")
        t.append("an AI company in your terminal\n\n", style=DIM)
        for section, rows in HELP_KEYS:
            t.append(f"◢ {section}\n", style=f"bold {CYAN}")
            for k, what in rows:
                t.append(f"   {k:<14}", style=f"bold {AMBER}")
                t.append(f"{what}\n")
            t.append("\n")
        t.append("From any terminal: hq help · hq ask \"...\" · hq say \"...\" · hq stop", style=DIM)
        with Vertical(id="ident"):
            yield Static(t)


class CrewCommands(Provider):
    """Ctrl+P / ':' commands: jump to screens, open agents, freeze, and type a request for Rook or the crew."""

    def _static(self):
        app = self.app
        yield ("Go to Grid", lambda: app.switch_mode("grid"), "home screen")
        yield ("Go to Board", lambda: app.switch_mode("board"), "all tickets")
        yield ("Go to Approvals", lambda: app.switch_mode("approvals"), "what needs you")
        yield ("Go to Crew", lambda: app.switch_mode("crew"), "org chart")
        yield ("Go to Comms", lambda: app.switch_mode("comms"), "chat with the crew")
        yield ("Go to Library", lambda: app.switch_mode("library"), "company memory")
        yield ("Go to Ledger", lambda: app.switch_mode("ledger"), "usage")
        yield ("Freeze / unfreeze the crew", app.action_toggle_freeze, "stop or allow new runs")
        yield ("Help", lambda: app.push_screen(HelpScreen()), "all keys")
        for a in app.crew.agents.values():
            yield (f"Open {a.name}'s ident file", lambda a=a: app.push_screen(IdentScreen(a.id)),
                   f"{a.emblem} {a.title}")

    async def discover(self) -> Hits:
        for name, fn, help_ in self._static():
            yield DiscoveryHit(name, fn, help=help_)

    async def search(self, query: str) -> Hits:
        matcher = self.matcher(query)
        for name, fn, help_ in self._static():
            score = matcher.match(name)
            if score > 0:
                yield Hit(score, matcher.highlight(name), fn, help=help_)
        q = query.strip()
        if len(q) > 3:
            yield Hit(0.5, Text.assemble(("Ask Rook to plan: ", f"bold {MAGENTA}"), q),
                      lambda q=q: self.app.ask_rook(q), help="becomes tickets on the board")
            yield Hit(0.4, Text.assemble(("Say to the crew: ", f"bold {CYAN}"), q),
                      lambda q=q: self.app.say(q), help="Echo answers (or whoever you @mention)")


# ---------------------------------------------------------------- app

class VanguardApp(App):
    TITLE = "Vanguard"
    CSS_PATH = "theme.tcss"
    COMMANDS = App.COMMANDS | {CrewCommands}
    MODES = {"grid": GridScreen, "board": BoardScreen, "approvals": ApprovalsScreen, "crew": CrewScreen,
             "comms": CommsScreen, "library": LibraryScreen, "ledger": LedgerScreen}
    DEFAULT_MODE = "grid"
    BINDINGS = [Binding("ctrl+c", "quit", "quit", show=False),
                Binding("question_mark", "help", "help"),
                Binding("colon", "command_palette", "commands", show=False)]

    def __init__(self, conn=None, crew=None):
        super().__init__()
        self.conn = conn or db.connect()
        self.crew = crew or roster.load()

    def action_help(self) -> None:
        if not isinstance(self.screen, HelpScreen):
            self.push_screen(HelpScreen())

    def ask_rook(self, request: str) -> None:
        projects = board.list_projects(self.conn)
        if not projects:
            self.notify("Add a project first: hq project add <folder>", severity="error")
            return
        t = board.add_ticket(self.conn, projects[0], f"Plan: {request[:60]}", "director", kind="plan",
                             goal=request, needs_review=False)
        self.notify(f"#{t.id}: Rook will plan it.", title="⌁ SENT TO ROOK")

    def say(self, text: str) -> None:
        try:
            t = chat.user_says(self.conn, self.crew, text)
        except ValueError as e:
            self.notify(str(e), severity="error")
            return
        self.notify(f"{self.crew.get(t.assignee).name} will answer in Comms (c).", title="⌁ SENT")

    def action_toggle_freeze(self) -> None:
        f = paths.paused_flag()
        if f.exists():
            f.unlink()
            self.notify("Resumed. Switchboard will start new runs.", title="⌁ UNFROZEN")
        else:
            paths.ensure()
            f.touch()
            self.notify("No new runs will start. Running ones finish.", title="⏸ FROZEN")


def run(fx: bool = True) -> None:
    FX["on"] = fx
    VanguardApp().run()
