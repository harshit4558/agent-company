"""Builds the short brief an agent run starts from (instead of a long-lived conversation)."""

from __future__ import annotations

from pathlib import Path

from . import board, chat, memory, paths, worktree
from .board import Project, Ticket

MAX_MEMORY_CHARS = 6_000
MAX_DEP_SUMMARY = 1_200


def _memory_index() -> str:
    f = paths.memory_dir() / "INDEX.md"
    if not f.exists():
        return ""
    text = f.read_text(encoding="utf-8")
    return text[:MAX_MEMORY_CHARS]


def _dep_context(conn, t: Ticket) -> str:
    lines = []
    for dep_id in board.deps_of(conn, t.id):
        dep = board.get_ticket(conn, dep_id)
        rep = board.last_report(conn, dep_id) or {}
        summary = (rep.get("summary") or "").strip()[:MAX_DEP_SUMMARY]
        files = ", ".join(rep.get("files_changed") or [])
        lines.append(f"- #{dep.id} {dep.title} ({dep.state}): {summary}" + (f" Files: {files}" if files else ""))
    return "\n".join(lines)


PLAN_RULES = """\
How to plan:
- Cut the request into small tickets (one sitting each), at most 8. One ticket is fine for a small request.
- Every ticket needs a role from the list below, a goal, an observable done_when, and a check command
  (or null to use the project's check).
- Test first: when behaviour changes, put a `qa` ticket first that writes the test (and shows it failing),
  and make the build ticket wait for it with `after`.
- Use `after` (0-based indexes into your own list) only for real dependencies, so independent work can run.
- Give write_scope (paths) when you can, so two engineers never edit the same files.
- Use `junior` for small, clear fixes, `engineer` for most building, `architect` first for big features.
- Don't plan reviews: every change is reviewed automatically.
- If the request is too unclear to plan, return no tickets and ask your question in needs_from_human.
- Read the code first (you are read-only) so the tickets name real files."""


def build(conn, t: Ticket, project: Project, workdir: Path, roster=None) -> str:
    if t.kind == "plan":
        return _plan_brief(t, project, workdir, roster)
    if t.kind == "memory":
        return _memory_brief(conn, t)
    if t.kind == "chat":
        return _chat_brief(conn, t, project, workdir)
    out = [f"# Job #{t.id}: {t.title}", ""]
    if t.goal:
        out += ["## Goal", t.goal.strip(), ""]
    if t.done_when:
        out += ["## Done when", t.done_when.strip(), ""]
    check = t.check_cmd or project.check_cmd
    if check and t.kind != "review":
        out += ["## The check", f"`{check}`",
                "Run it yourself before reporting. Switchboard runs it again after you finish, and it must pass.", ""]
    out += ["## Where you work",
            f"Your work folder is `{workdir}` (a private git worktree, branch `{t.branch}`). "
            "Use paths inside it. Don't commit, push or switch branches.", ""]

    if t.kind == "review" and t.review_of:
        target = board.get_ticket(conn, t.review_of)
        base = project.main_branch
        out += ["## What you are reviewing",
                f"Ticket #{target.id}: {target.title}",
                f"Goal: {target.goal.strip() or '(none given)'}",
                f"Done when: {target.done_when.strip() or '(none given)'}", "",
                "You see only the change, not the author's reasoning. Judge it on its own.",
                "ACCEPT only if it does what the ticket asks, is correct, and has no serious problem. "
                "Otherwise CHANGES_NEEDED with findings as 'file:line: problem'.", ""]
        if check:
            out += [f"You may run the check yourself: `{check}`", ""]
        out += ["## The change", "```diff", worktree.diff(workdir, base), "```", ""]

    deps = _dep_context(conn, t)
    if deps:
        out += ["## Earlier jobs this one builds on", deps, ""]
    if t.feedback:
        out += ["## Feedback on the last attempt (fix this)", t.feedback.strip(), ""]
    notes = memory.role_notes(t.assignee) if t.assignee else ""
    if notes:
        out += ["## Your notes (lessons from your past jobs)", notes, ""]
    mem = _memory_index()
    if mem:
        out += ["## Company memory (index)", mem, ""]
    return "\n".join(out).rstrip() + "\n"


def _memory_brief(conn, t: Ticket) -> str:
    props = memory.take_for(t.id)
    lines = [f"- {'TRUSTED (from the user)' if p.get('trusted') else 'from ' + p.get('agent', '?')}"
             f"{' on ticket #' + str(p['ticket']) if p.get('ticket') else ''}: {p['text']}" for p in props]
    topics = [f.name for f in (memory.root() / "topics").glob("*.md")]
    roles = [f.name for f in (memory.root() / "roles").glob("*.md")]
    out = [f"# Job #{t.id}: tidy the company memory", "",
           f"Your work folder is the memory library: `{memory.root()}`.", "",
           "## New proposals to file", *(lines or ["(none)"]), "",
           "## Why work was sent back since your last tidy (turn into lessons in roles/<agent>.md)",
           *(memory.lessons_feed(conn, memory.last_tidy()) or ["(nothing)"]), "",
           "## What is in the library now",
           f"topics/: {', '.join(sorted(topics)) or '(empty)'}", f"roles/: {', '.join(sorted(roles)) or '(empty)'}", "",
           "## INDEX.md now", memory.index_file().read_text(encoding="utf-8")[:6000], "",
           memory.LIBRARIAN_RULES, ""]
    return "\n".join(out)


def _chat_brief(conn, t: Ticket, project: Project, workdir: Path) -> str:
    ch = chat.channel_of(conn, t.id)
    history = chat.recent(conn, ch, limit=chat.HISTORY)
    lines = [f"{m['sender']}: {m['text']}" for m in history]
    out = [f"# Message for you in {ch}", "", "## The conversation so far (latest last)", *lines, "",
           "## Context", f"Project `{project.name}` is at `{workdir}`.", ""]
    board_lines = [f"- #{x.id} {x.state}: {x.title}" for x in board.list_tickets(conn)
                   if x.state not in ("done", "cancelled") and x.kind != "chat"][:15]
    if board_lines:
        out += ["## The board right now", *board_lines, ""]
    notes = memory.role_notes(t.assignee) if t.assignee else ""
    if notes:
        out += ["## Your notes", notes, ""]
    mem = _memory_index()
    if mem:
        out += ["## Company memory (index)", mem, ""]
    out += [chat.CHAT_RULES, ""]
    return "\n".join(out)


def _plan_brief(t: Ticket, project: Project, workdir: Path, roster) -> str:
    roles = []
    if roster is not None:
        seen = set()
        for a in roster.agents.values():
            if a.role in seen or a.role in ("director", "frontdesk", "ops", "librarian"):
                continue
            seen.add(a.role)
            roles.append(f"- `{a.role}`: {a.name}, {a.title}. {a.job}")
    out = [f"# Plan request #{t.id}", "", "## What the user asked for", t.goal.strip() or t.title, "",
           "## The project", f"`{project.name}` at `{workdir}` (main branch `{project.main_branch}`). "
           f"Default check: `{project.check_cmd or 'none set'}`.", "",
           "## Roles you can assign", *roles, "", PLAN_RULES, ""]
    if t.feedback:
        out += ["## Feedback on your last plan", t.feedback.strip(), ""]
    mem = _memory_index()
    if mem:
        out += ["## Company memory (index)", mem, ""]
    return "\n".join(out)
