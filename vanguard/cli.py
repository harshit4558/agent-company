"""`hq`: the Vanguard command line. (The terminal UI arrives in Step 2; this is the engine's control panel.)"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import fcntl
import os
import sys

import signal

from . import board, chat, db, engine, gauge, memory, paths, roster
from .runner import SDKRunner
from .switchboard import Switchboard


def _conn():
    return db.connect()


def cmd_init(a) -> None:
    paths.ensure()
    db.connect().close()
    print(f"Vanguard home ready at {paths.home()}")


def cmd_project_add(a) -> None:
    conn = _conn()
    p = board.add_project(conn, a.path, name=a.name, check_cmd=a.check, main_branch=a.main)
    print(f"Project {p.name}: {p.path} (main branch {p.main_branch}, check {p.check_cmd or '-'})")


def cmd_project_list(a) -> None:
    for p in board.list_projects(_conn()):
        print(f"{p.name:<20} {p.path}  [{p.main_branch}]  check: {p.check_cmd or '-'}")


def cmd_ticket_add(a) -> None:
    conn = _conn()
    project = board.get_project(conn, a.project) if a.project else _only_project(conn)
    t = board.add_ticket(conn, project, a.title, a.role, goal=a.goal or "", done_when=a.done_when or "",
                         kind=a.kind, check_cmd=a.check, priority=a.priority, after=a.after or None,
                         assignee=a.agent, needs_review=not a.no_review,
                         write_scope=a.scope.split(",") if a.scope else None)
    print(f"#{t.id} {t.title} [{t.role}] ready")


def _only_project(conn):
    ps = board.list_projects(conn)
    if len(ps) != 1:
        sys.exit("Say which project with --project (there are %d)." % len(ps))
    return ps[0]


def cmd_ticket_list(a) -> None:
    conn = _conn()
    for t in board.list_tickets(conn):
        if not a.all and t.state in ("done", "cancelled"):
            continue
        who = t.assignee or t.role
        print(f"#{t.id:<4} {t.state:<15} {t.kind:<7} {who:<10} {t.title}" + (f"  (attempts {t.attempts})" if t.attempts else ""))


def cmd_ticket_show(a) -> None:
    conn = _conn()
    t = board.get_ticket(conn, a.id)
    print(f"#{t.id} {t.title}\n  state {t.state} · kind {t.kind} · role {t.role} · agent {t.assignee or '-'}"
          f" · attempts {t.attempts}\n  branch {t.branch or '-'}\n  worktree {t.worktree or '-'}")
    for label, val in (("goal", t.goal), ("done when", t.done_when), ("check", t.check_cmd), ("feedback", t.feedback)):
        if val:
            print(f"  {label}: {val}")
    for r in conn.execute("SELECT * FROM runs WHERE ticket_id=? ORDER BY id", (t.id,)):
        tok = (r["input_tokens"] or 0) + (r["cache_write"] or 0) + (r["cache_read"] or 0)
        print(f"  run {r['id']}: {r['agent_id']} {r['status']} turns={r['turns']} in≈{tok} out={r['output_tokens']}"
              + (f" error={r['error']}" if r["error"] else ""))
    rep = board.last_report(conn, t.id)
    if rep:
        print(f"  last report: {rep['outcome']} / {rep['verdict']}: {rep['summary']}")


def cmd_status(a) -> None:
    conn = _conn()
    counts = {s: 0 for s in board.STATES}
    for t in board.list_tickets(conn):
        counts[t.state] += 1
    v = gauge.verdict(conn)
    r = gauge.latest(conn)
    print("▓▒░ V A N G U A R D ░▒▓")
    pid = engine.running_pid()
    print(f"Engine: {'ONLINE (pid %s)' % pid if pid else 'OFFLINE (hq start)'}")
    if paths.paused_flag().exists():
        print("FROZEN (hq resume to continue)")
    if r and r.five_hour is not None:
        resets = dt.datetime.fromtimestamp(r.five_hour_resets).strftime("%H:%M") if r.five_hour_resets else "?"
        print(f"Pro window {r.five_hour:.0%} (resets {resets}) · week {r.seven_day or 0:.0%} · Gauge: {v.level}")
    else:
        print(f"Gauge: {v.level} ({v.reason})")
    print("Board: " + "  ".join(f"{s} {n}" for s, n in counts.items() if n))
    pending = conn.execute("SELECT COUNT(*) FROM approvals WHERE state='pending'").fetchone()[0]
    if pending:
        print(f"⚠ {pending} item(s) need you: hq approvals")
    print("Recent:")
    for e in conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT 8").fetchall()[::-1]:
        print(f"  {dt.datetime.fromtimestamp(e['ts']).strftime('%H:%M')} {e['actor']:<11} {e['text'][:100]}")


def cmd_roster(a) -> None:
    r = roster.load()
    for ag in r.agents.values():
        print(f" {ag.emblem} {ag.name:<8} {ag.handle:<13} {ag.model:<7} {ag.role:<10} \"{ag.line}\"")
    for d in r.daemons.values():
        print(f" {d.emblem} {d.name:<12} {d.handle:<9} code    \"{d.line}\"")


def cmd_ask(a) -> None:
    conn = _conn()
    project = board.get_project(conn, a.project) if a.project else _only_project(conn)
    request = " ".join(a.request)
    t = board.add_ticket(conn, project, f"Plan: {request[:60]}", "director", kind="plan", goal=request,
                         needs_review=False, priority=a.priority)
    print(f"#{t.id} → Rook will plan it. Start the engine (hq engine) or watch in hq.")


def cmd_say(a) -> None:
    conn = _conn()
    text = " ".join(a.text)
    channel = f"@{a.to}" if a.to else chat.DEFAULT_CHANNEL
    try:
        t = chat.user_says(conn, roster.load(), text, channel=channel)
    except ValueError as e:
        sys.exit(str(e))
    print(f"→ {roster.load().get(t.assignee).name} will answer in {channel} (job #{t.id}). "
          f"Read replies with: hq chat" + (f" {a.to}" if a.to else ""))


def cmd_chat(a) -> None:
    conn = _conn()
    channel = f"@{a.who}" if a.who else chat.DEFAULT_CHANNEL
    crew = roster.load()
    for m in chat.recent(conn, channel, limit=a.n):
        who = "you" if m["sender"] == "user" else (crew.agents[m["sender"]].name if m["sender"] in crew.agents
                                                    else m["sender"])
        print(f"{dt.datetime.fromtimestamp(m['ts']):%H:%M} {who:>11} │ {m['text']}")


def cmd_memory(a) -> None:
    memory.ensure()
    if a.action == "add":
        memory.propose(" ".join(a.text), "user", trusted=True)
        print("Noted as a trusted fact. Codex files it at the next tidy.")
    elif a.action == "tidy":
        conn = _conn()
        projects = board.list_projects(conn)
        if not projects:
            sys.exit("Add a project first.")
        tid = memory.queue_tidy(conn, projects[0].id, force=True)
        print(f"#{tid} queued for Codex." if tid else "A tidy is already queued.")
    else:
        print(memory.index_file().read_text(encoding="utf-8"))
        print(f"({len(memory.pending())} proposal(s) waiting for Codex · library: {memory.root()})")


def cmd_decide(a) -> None:
    conn = _conn()
    print(board.decide(conn, a.id, approve=a.cmd == "approve", note=a.note or "", allow=a.allow or None))


def cmd_approvals(a) -> None:
    conn = _conn()
    rows = conn.execute("SELECT * FROM approvals WHERE state='pending' ORDER BY id").fetchall()
    if not rows:
        print("Nothing needs you.")
    for r in rows:
        print(f"[{r['id']}] ticket #{r['ticket_id']} from {r['asked_by']}:\n    {r['what']}")
    if rows:
        print("\nhq approve <id> [--note ...] [--allow 'exact command']   ·   hq reject <id> [--note ...]")


def cmd_engine(a) -> None:
    paths.ensure()
    lock = open(paths.engine_lock(), "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("The engine is already running.")
    lock.seek(0)
    lock.truncate()
    lock.write(str(os.getpid()))
    lock.flush()
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    sb = Switchboard(_conn(), roster.load(), SDKRunner(model_override=a.model), concurrency=a.concurrency)
    print(f"Switchboard online · {a.concurrency} agent(s) at once" + (" · until idle" if a.once else ""), flush=True)
    try:
        asyncio.run(sb.run_until_idle() if a.once else sb.run_forever())
    except KeyboardInterrupt:
        print("Switchboard offline.")


def cmd_pause(a) -> None:
    paths.ensure()
    paths.paused_flag().touch()
    print("Frozen: no new agent runs will start. (Running ones finish.)")


def cmd_resume(a) -> None:
    paths.paused_flag().unlink(missing_ok=True)
    print("Resumed.")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hq", description="Vanguard: an AI company in your terminal. "
                                "Run `hq help` for the cheat sheet.")
    p.add_argument("--fx", choices=("on", "low"), default="on", help="glitch effects in the TUI")
    p.add_argument("--no-engine", action="store_true", help="open the UI without starting the engine")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("init", help="create the company's home folder").set_defaults(fn=cmd_init)

    pr = sub.add_parser("project", help="projects the company works on").add_subparsers(dest="sub", required=True)
    pa = pr.add_parser("add")
    pa.add_argument("path")
    pa.add_argument("--name")
    pa.add_argument("--check", help="default check command, e.g. 'uv run pytest -q'")
    pa.add_argument("--main", help="main branch (default: the branch checked out now)")
    pa.set_defaults(fn=cmd_project_add)
    pr.add_parser("list").set_defaults(fn=cmd_project_list)

    tk = sub.add_parser("ticket", help="the board").add_subparsers(dest="sub", required=True)
    ta = tk.add_parser("add")
    ta.add_argument("title")
    ta.add_argument("--goal")
    ta.add_argument("--done-when")
    ta.add_argument("--role", default="engineer")
    ta.add_argument("--agent", help="pin to one agent id")
    ta.add_argument("--kind", default="build")
    ta.add_argument("--check")
    ta.add_argument("--project")
    ta.add_argument("--priority", type=int, default=0)
    ta.add_argument("--after", type=int, action="append")
    ta.add_argument("--scope", help="comma-separated paths this ticket may change")
    ta.add_argument("--no-review", action="store_true")
    ta.set_defaults(fn=cmd_ticket_add)
    tl = tk.add_parser("list")
    tl.add_argument("--all", action="store_true")
    tl.set_defaults(fn=cmd_ticket_list)
    ts = tk.add_parser("show")
    ts.add_argument("id", type=int)
    ts.set_defaults(fn=cmd_ticket_show)

    sub.add_parser("tui", help="open the terminal UI (same as plain `hq`)").set_defaults(fn=cmd_tui)
    sub.add_parser("help", help="the cheat sheet").set_defaults(fn=cmd_help)
    st = sub.add_parser("start", help="start the engine in the background")
    st.add_argument("--concurrency", type=int, default=1)
    st.set_defaults(fn=cmd_start)
    sub.add_parser("stop", help="stop the background engine").set_defaults(fn=cmd_stop)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("roster", help="meet the crew").set_defaults(fn=cmd_roster)
    sub.add_parser("approvals", help="what needs you").set_defaults(fn=cmd_approvals)
    ev = sub.add_parser("eval", help="the 20-task real test (uses REAL usage)")
    ev.add_argument("-n", type=int, help="only the first N tasks")
    ev.add_argument("--only", action="append", help="task id (repeatable)")
    ev.add_argument("--model", help="force one model for every agent, e.g. haiku")
    ev.add_argument("--out")
    ev.add_argument("--stop-at", type=float, default=0.85, help="stop when the 5-hour window passes this")
    ev.add_argument("--task-seconds", type=float, default=900)
    ev.set_defaults(fn=lambda a: __import__("vanguard.eval", fromlist=["cli"]).cli(a))
    sy = sub.add_parser("say", help="talk to the crew (@name to pick someone; Echo answers otherwise)")
    sy.add_argument("text", nargs="+")
    sy.add_argument("--to", help="DM one agent, e.g. --to nova")
    sy.set_defaults(fn=cmd_say)
    ch = sub.add_parser("chat", help="read a channel (#hq) or a DM (hq chat nova)")
    ch.add_argument("who", nargs="?")
    ch.add_argument("-n", type=int, default=30)
    ch.set_defaults(fn=cmd_chat)
    me = sub.add_parser("memory", help="the company memory: show | add <fact> | tidy")
    me.add_argument("action", nargs="?", choices=("show", "add", "tidy"), default="show")
    me.add_argument("text", nargs="*")
    me.set_defaults(fn=cmd_memory)
    ask = sub.add_parser("ask", help="ask Rook to plan a request into tickets")
    ask.add_argument("request", nargs="+")
    ask.add_argument("--project")
    ask.add_argument("--priority", type=int, default=0)
    ask.set_defaults(fn=cmd_ask)
    for name in ("approve", "reject"):
        d = sub.add_parser(name)
        d.add_argument("id", type=int)
        d.add_argument("--note")
        if name == "approve":
            d.add_argument("--allow", action="append", help="a command the agent may now run (exact prefix)")
        d.set_defaults(fn=cmd_decide)
    en = sub.add_parser("engine", help="run Switchboard")
    en.add_argument("--once", action="store_true", help="stop when there is nothing left to do")
    en.add_argument("--concurrency", type=int, default=1)
    en.add_argument("--model", help="force one model for every agent (e.g. haiku for cheap tests)")
    en.set_defaults(fn=cmd_engine)
    sub.add_parser("pause", help="freeze: start no new runs").set_defaults(fn=cmd_pause)
    sub.add_parser("resume").set_defaults(fn=cmd_resume)
    return p


CHEATSHEET = [
    ("START", [
        ("hq", "THE one command: starts the engine in the background + opens the UI"),
        ("hq stop", "turn the engine off (closing the UI does NOT stop work)"),
        ("hq start", "start the engine without the UI"),
        ("hq init", "first-time setup (creates ~/.vanguard)"),
    ]),
    ("PROJECTS", [
        ("hq project add <folder> --check \"<test cmd>\"", "give the company a git repo to work on"),
        ("hq project list", "projects it knows"),
    ]),
    ("GIVE IT WORK", [
        ("hq ask \"<what you want>\"", "Rook plans it into tickets"),
        ("hq ticket add \"<title>\" --goal ... --done-when ...", "add one ticket yourself"),
        ("hq ticket list [--all]", "the board"),
        ("hq ticket show <id>", "a ticket's brief, runs and report"),
    ]),
    ("TALK & REMEMBER", [
        ("hq say \"<message>\"", "talk to the crew (Echo answers; @nova picks Nova)"),
        ("hq say --to nova \"<message>\"", "DM one agent"),
        ("hq chat [nova]", "read #hq, or your DM with one agent"),
        ("hq memory [add \"<fact>\" | tidy]", "the company memory (Codex keeps it)"),
    ]),
    ("YOUR CALLS", [
        ("hq approvals", "what needs your OK"),
        ("hq approve <id> [--note ...] [--allow \"cmd\"]", "say yes (optionally allow one exact command)"),
        ("hq reject <id> [--note ...]", "say no (with a note, it tries another way)"),
    ]),
    ("TEST THE COMPANY", [
        ("hq eval [-n 5] [--model haiku]", "20 tiny real projects; uses REAL usage"),
    ]),
    ("CONTROL", [
        ("hq status", "one-screen summary: usage window, board, recent events"),
        ("hq roster", "meet the crew"),
        ("hq pause / hq resume", "freeze / unfreeze new runs"),
    ]),
    ("IN THE UI", [
        ("g  b  a  r  c  m  l", "Grid · Board · Approvals · Crew · Comms · Library · Ledger"),
        ("enter", "open an agent's ident file (esc to close)"),
        ("y / n", "approve / reject (Approvals screen)"),
        ("p", "freeze / unfreeze"),
        ("ctrl+p · q", "command palette · quit"),
    ]),
]


def cmd_help(a) -> None:
    M, C, D, R = "\033[1;38;2;255;46;151m", "\033[38;2;0;240;255m", "\033[38;2;157;143;196m", "\033[0m"
    if not sys.stdout.isatty():
        M = C = D = R = ""
    print(f"{M}▓▒░ V A N G U A R D ░▒▓{R}  {D}an AI company in your terminal · one command: hq{R}\n")
    for section, rows in CHEATSHEET:
        print(f"{M}◢ {section}{R}")
        for cmd, what in rows:
            print(f"  {C}{cmd:<52}{R}{D}{what}{R}")
        print()
    print(f"{D}Typical day:  hq   ·   hq ask \"...\" (from any terminal)   ·   q closes the UI, the crew keeps working{R}")


def cmd_start(a) -> None:
    started, pid = engine.start(concurrency=getattr(a, "concurrency", 1) or 1)
    if started:
        print(f"⌁ Engine online in the background (pid {pid}). Log: {paths.engine_log()}")
    elif pid:
        print(f"⌁ Engine already online (pid {pid}).")
    else:
        sys.exit(f"The engine did not start. See {paths.engine_log()}")


def cmd_stop(a) -> None:
    print("⌁ Engine offline." if engine.stop() else "The engine was not running.")


def cmd_tui(a) -> None:
    from .tui.app import run
    if not getattr(a, "no_engine", False):
        engine.start()
    run(fx=a.fx == "on")


def main(argv: list[str] | None = None) -> None:
    a = build_parser().parse_args(argv)
    (getattr(a, "fn", None) or cmd_tui)(a)


if __name__ == "__main__":
    main()
