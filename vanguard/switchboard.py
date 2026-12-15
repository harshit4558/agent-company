"""Switchboard: the plain-code dispatcher and merge queue. No AI here: rules decide who runs when."""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from . import board, brief, chat, gauge, memory, notify, paths, warden, worktree
from .board import Ticket
from .db import event, tx
from .roster import Agent, Roster
from .runner import Runner, RunOutcome

MAX_ATTEMPTS = 3          # after this many failed attempts a ticket is blocked and lands in your box
ESCALATE_AFTER = 2        # after this many, the ticket goes to the agent's escalation partner
FINISH_KINDS = ("review", "qa", "chat")  # allowed while Gauge says "slow" (chat: you're waiting)
WRITE_KINDS = ("build", "qa")    # kinds that change code and go through check → review → merge

import re as _re

# A change goes to Wraith (security) as well as Prism when its files or diff touch any of these.
SECURITY_PATH = _re.compile(r"(auth|login|passw|secret|token|crypt|permission|session|oauth|jwt|cookie|"
                            r"\.github/workflows|dockerfile|requirements.*\.txt|pyproject\.toml|package\.json|"
                            r"\.env|settings|config)", _re.I)
SECURITY_DIFF = _re.compile(r"^\+.*\b(subprocess|os\.system|eval\(|exec\(|pickle|yaml\.load|requests\.|urllib|"
                            r"socket|http[s]?://|sql|password|api[_-]?key|secret|token|chmod|sudo)\b", _re.I | _re.M)


class Switchboard:
    def __init__(self, conn, roster: Roster, runner: Runner, concurrency: int = 1,
                 slow_at: float = gauge.SLOW_AT, freeze_at: float = gauge.FREEZE_AT):
        self.conn = conn
        self.roster = roster
        self.runner = runner
        self.concurrency = concurrency
        self.slow_at, self.freeze_at = slow_at, freeze_at
        self.daily_cap = warden.DAILY_RUN_CAP
        self.running: dict[int, asyncio.Task] = {}
        self.busy: dict[str, int] = {}  # agent id -> ticket id
        self._last_gauge_note: str | None = None
        self.recover()

    def recover(self) -> int:
        """A previous engine stopped mid-run: mark those runs stopped and put their tickets back."""
        stale = self.conn.execute("SELECT id, ticket_id FROM runs WHERE status='running'").fetchall()
        for r in stale:
            self.conn.execute("UPDATE runs SET status='stopped', ended_at=?, error='engine stopped' WHERE id=?",
                              (time.time(), r["id"]))
            t = board.get_ticket(self.conn, r["ticket_id"])
            if t.state == "running":
                board.update(self.conn, t.id, state="ready",
                             feedback=(t.feedback or "") + "\n(The last run was interrupted. Start again from the brief.)")
                event(self.conn, "recover", "switchboard", f"#{t.id} back to ready (engine restarted)", t.id)
        return len(stale)

    # ---------- choosing ----------

    def _candidates(self) -> list[Ticket]:
        ready = [t for t in board.list_tickets(self.conn, ("ready",))
                 if t.id not in self.running and board.deps_done(self.conn, t.id)]
        # finishing work first (reviews, QA), then priority, then oldest
        return sorted(ready, key=lambda t: (t.kind not in FINISH_KINDS, -t.priority, t.id))

    def _pick_agent(self, t: Ticket) -> Agent | None:
        if t.assignee:
            a = self.roster.agents.get(t.assignee)
            return a if a and a.id not in self.busy else None
        for a in self.roster.for_role(t.role):
            if a.id not in self.busy:
                return a
        return None

    def _scope_clash(self, t: Ticket) -> bool:
        """One writer per area: two code-changing tickets in the same project may not overlap."""
        if t.kind not in WRITE_KINDS:
            return False
        for tid in self.running:
            other = board.get_ticket(self.conn, tid)
            if other.project_id != t.project_id or other.kind not in WRITE_KINDS:
                continue
            if t.write_scope is None or other.write_scope is None:
                return True
            if any(a.startswith(b) or b.startswith(a) for a in t.write_scope for b in other.write_scope):
                return True
        return False

    def tick(self) -> list[int]:
        """Start whatever may start now. Returns the ticket ids started."""
        if paths.paused_flag().exists():
            return []
        v = gauge.verdict(self.conn, slow_at=self.slow_at, freeze_at=self.freeze_at)
        if v.level != "go" and v.reason != self._last_gauge_note:
            event(self.conn, "gauge", "gauge", f"{v.level.upper()}: {v.reason}")
            if v.level == "freeze":
                notify.send("Frozen for usage", v.reason)
            self._last_gauge_note = v.reason
        if v.level == "freeze":
            return []
        if warden.runs_today(self.conn) >= self.daily_cap:
            if self._last_gauge_note != "daily cap":
                event(self.conn, "warden", "warden", f"daily cap of {self.daily_cap} runs reached; resuming tomorrow")
                notify.send("Daily cap reached", f"{self.daily_cap} runs today. The crew rests until tomorrow.")
                self._last_gauge_note = "daily cap"
            return []
        if v.level == "go" and not self.running and memory.needs_tidy() and self.roster.agents.get("codex"):
            projects = board.list_projects(self.conn)
            if projects:
                memory.queue_tidy(self.conn, projects[0].id)
        started = []
        for t in self._candidates():
            if len(self.running) >= self.concurrency:
                break
            if v.level == "slow" and t.kind not in FINISH_KINDS and t.attempts == 0:
                continue
            if self._scope_clash(t):
                continue
            agent = self._pick_agent(t)
            if agent is None:
                continue
            self._start(t, agent)
            started.append(t.id)
        return started

    # ---------- running ----------

    def _start(self, t: Ticket, agent: Agent) -> None:
        project = board.get_project(self.conn, t.project_id)
        if t.kind == "review" and t.review_of:
            target = board.get_ticket(self.conn, t.review_of)
            branch, wt = target.branch, Path(target.worktree)
        elif t.kind == "memory":
            memory.ensure()
            branch, wt = None, memory.root()      # Codex works inside the library only
        elif t.kind not in WRITE_KINDS:
            branch, wt = None, Path(project.path)  # planners/researchers read the project, change nothing
        elif t.worktree and Path(t.worktree).exists():
            branch, wt = t.branch, Path(t.worktree)
        else:
            branch, wt = worktree.create(project.path, t.id, t.title, project.main_branch)
        with tx(self.conn):
            board.update(self.conn, t.id, state="running", assignee=agent.id, branch=branch, worktree=str(wt))
            log_path = paths.runs_dir() / f"ticket-{t.id}-{int(time.time() * 1000)}.jsonl"
            cur = self.conn.execute(
                "INSERT INTO runs (ticket_id, agent_id, model, started_at, log_path) VALUES (?,?,?,?,?)",
                (t.id, agent.id, agent.model, time.time(), str(log_path)),
            )
            run_id = cur.lastrowid
            event(self.conn, "dispatch", "switchboard", f"#{t.id} → {agent.name}: {t.title}", t.id)
        self.busy[agent.id] = t.id
        t = board.get_ticket(self.conn, t.id)
        text = brief.build(self.conn, t, project, wt, self.roster)
        self.running[t.id] = asyncio.create_task(self._execute(t, agent, run_id, text, wt, log_path))

    async def _execute(self, t: Ticket, agent: Agent, run_id: int, text: str, wt: Path, log_path: Path) -> None:
        try:
            outcome = await self.runner.run(agent, text, wt, log_path, kind=t.kind, grants=tuple(t.grants or ()))
        except Exception as e:  # never let one run take the engine down
            outcome = RunOutcome(report=None, error=f"{type(e).__name__}: {e}")
        try:
            self._record_run(run_id, outcome)
            await self._finish(board.get_ticket(self.conn, t.id), agent, outcome)
        except Exception as e:
            event(self.conn, "error", "switchboard", f"#{t.id} finishing failed: {e}", t.id)
            board.update(self.conn, t.id, state="blocked", feedback=f"Switchboard error: {e}")
        finally:
            self.busy.pop(agent.id, None)
            self.running.pop(t.id, None)

    def _record_run(self, run_id: int, o: RunOutcome) -> None:
        if o.error and o.error.startswith("Warden"):
            row = self.conn.execute("SELECT ticket_id FROM runs WHERE id=?", (run_id,)).fetchone()
            event(self.conn, "warden", "warden", o.error, row["ticket_id"] if row else None)
        u = o.usage or {}
        self.conn.execute(
            """UPDATE runs SET status=?, ended_at=?, turns=?, model=COALESCE(?, model), input_tokens=?,
                   cache_write=?, cache_read=?, output_tokens=?, cost_estimate=?, report=?, error=? WHERE id=?""",
            ("error" if o.error and not o.report else "done", time.time(), o.turns, o.model,
             u.get("input_tokens", 0), u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0),
             u.get("output_tokens", 0), o.cost_estimate, json.dumps(o.report) if o.report else None, o.error, run_id),
        )
        for raw in o.rate_limit_raw[-1:]:
            gauge.record(self.conn, raw)

    # ---------- outcomes ----------

    async def _finish(self, t: Ticket, agent: Agent, o: RunOutcome) -> None:
        rep = o.report
        if rep is None:
            if t.kind == "memory":  # don't retry a failed tidy in a loop; proposals wait for the next one
                memory.finish(t.id, ok=False)
                return board.set_state(self.conn, t.id, "failed", note=str(o.error)[:160])
            if t.kind == "chat":
                chat.reply(self.conn, t.id, "switchboard", f"{agent.name} couldn't answer ({o.error}).")
                return board.set_state(self.conn, t.id, "failed", note=str(o.error))
            return self._send_back(t, agent, f"The run ended without a report ({o.error}).")
        if t.kind == "plan":
            return self._finish_plan(t, agent, rep)
        if t.kind == "chat":
            return self._finish_chat(t, agent, rep)
        if t.kind == "memory":
            memory.finish(t.id, ok=rep["outcome"] == "done")
            return board.set_state(self.conn, t.id, "done" if rep["outcome"] == "done" else "failed",
                                   actor=agent.id, note=rep["summary"][:160])
        for f in rep.get("follow_ups") or []:
            event(self.conn, "follow_up", agent.id, f, t.id)
        self._save_memory_proposals(t, agent, rep)

        if rep["outcome"] == "needs_approval" or (rep.get("needs_from_human") and rep["outcome"] != "done"):
            return self._ask_human(t, agent, rep.get("needs_from_human") or rep["summary"])
        if rep["outcome"] in ("blocked", "failed"):
            return self._send_back(t, agent, rep["summary"])

        if t.kind == "review":
            return await self._finish_review(t, agent, rep)
        if t.kind in WRITE_KINDS:
            return await self._finish_build(t, agent, rep)
        board.set_state(self.conn, t.id, "done", note=f"{agent.name}: {rep['summary'][:120]}")

    async def _finish_build(self, t: Ticket, agent: Agent, rep: dict) -> None:
        project = board.get_project(self.conn, t.project_id)
        wt = Path(t.worktree)
        committed = await asyncio.to_thread(
            worktree.commit_all, wt, f"#{t.id} {t.title}\n\nBy {agent.name} ({agent.title}).",
            f"{agent.name} (Vanguard) <{agent.id}@vanguard.local>")
        changed = worktree.changed_files(wt, project.main_branch)
        if not changed:
            return self._send_back(t, agent, "No files were changed, so there is nothing to merge.")
        check = t.check_cmd or project.check_cmd
        if check:
            ok, tail = await asyncio.to_thread(worktree.run_check, wt, check)
            event(self.conn, "check", "switchboard", f"#{t.id} check {'passed' if ok else 'FAILED'}: {check}", t.id)
            if not ok:
                return self._send_back(t, agent, f"Switchboard ran `{check}` and it failed:\n{tail}")
        if t.needs_review:
            roles = ["reviewer"]
            if self._security_relevant(changed, worktree.diff(wt, project.main_branch)) and self.roster.for_role("security"):
                roles.append("security")
            with tx(self.conn):
                board.set_state(self.conn, t.id, "review", note=f"{len(changed)} file(s) changed"
                                + ("" if committed else " (no new commit)")
                                + (" · security review too" if "security" in roles else ""))
            for role in roles:
                label = "Security review" if role == "security" else "Review"
                board.add_ticket(self.conn, t.project_id, f"{label} #{t.id}: {t.title}", role, kind="review",
                                 review_of=t.id, priority=t.priority + 1, needs_review=False, actor="switchboard")
        else:
            await self._merge(t, project)

    @staticmethod
    def _security_relevant(changed: list[str], diff: str) -> bool:
        return any(SECURITY_PATH.search(f) for f in changed) or bool(SECURITY_DIFF.search(diff))

    async def _finish_review(self, t: Ticket, agent: Agent, rep: dict) -> None:
        target = board.get_ticket(self.conn, t.review_of)
        project = board.get_project(self.conn, target.project_id)
        board.update(self.conn, t.id, worktree=None)
        board.set_state(self.conn, t.id, "done", note=f"{agent.name}: {rep['verdict']}")
        open_reviews = [r for r in board.list_tickets(self.conn, ("ready", "running", "backlog"))
                        if r.review_of == target.id and r.id != t.id]
        if rep["verdict"] == "ACCEPT":
            event(self.conn, "review", agent.id, f"#{target.id} ACCEPTED by {agent.name}", target.id)
            if open_reviews:
                return  # the last reviewer to accept triggers the merge
            if target.state == "review":
                await self._merge(target, project)
        else:
            for r in open_reviews:
                if r.id not in self.running:
                    board.set_state(self.conn, r.id, "cancelled", note=f"{agent.name} already asked for changes")
            findings = "\n".join(f"- {f}" for f in rep.get("findings") or []) or rep["summary"]
            event(self.conn, "review", agent.id, f"#{target.id} CHANGES NEEDED from {agent.name}", target.id)
            self._send_back(target, self.roster.agents.get(target.assignee or ""),
                            f"{agent.name} reviewed it and asked for changes:\n{findings}")

    async def _merge(self, t: Ticket, project) -> None:
        wt = Path(t.worktree)
        check = t.check_cmd or project.check_cmd
        try:
            # bring the branch up to date with main, re-check, then fast-forward main
            await asyncio.to_thread(worktree.git, wt, "-c", "user.name=Vanguard", "-c",
                                    "user.email=vanguard@localhost", "merge", "--no-edit", "-q", project.main_branch)
            if check:
                ok, tail = await asyncio.to_thread(worktree.run_check, wt, check)
                if not ok:
                    return self._send_back(t, None, f"After updating with {project.main_branch}, `{check}` failed:\n{tail}")
            await asyncio.to_thread(worktree.merge, project.path, wt, t.branch, project.main_branch,
                                    f"#{t.id} {t.title}")
        except worktree.GitError as e:
            board.update(self.conn, t.id, state="blocked", feedback=str(e))
            event(self.conn, "merge", "switchboard", f"#{t.id} could not merge: {e}", t.id)
            return
        await asyncio.to_thread(worktree.remove, project.path, wt)
        with tx(self.conn):
            board.update(self.conn, t.id, worktree=None)
            board.set_state(self.conn, t.id, "done", note=f"merged into {project.main_branch}")
        notify.send("Merged", f"#{t.id} {t.title} is in {project.main_branch}.")

    def _finish_chat(self, t: Ticket, agent: Agent, rep: dict) -> None:
        chat.reply(self.conn, t.id, agent.id, rep["summary"])
        notify.send(f"{agent.name} replied", rep["summary"][:200])
        work = [f for f in rep.get("follow_ups") or [] if f.strip()]
        if work:
            pt = board.add_ticket(self.conn, t.project_id, f"Plan: {work[0][:60]}", "director", kind="plan",
                                  goal=t.goal + "\n\n(" + agent.name + "'s note: " + "; ".join(work) + ")",
                                  needs_review=False, actor=agent.id)
            chat.post(self.conn, chat.channel_of(self.conn, t.id), "switchboard",
                      f"Passed to Rook as #{pt.id}.", t.id)
        board.set_state(self.conn, t.id, "done", actor=agent.id)

    def _finish_plan(self, t: Ticket, agent: Agent, plan: dict) -> None:
        if not plan["tickets"]:
            return self._ask_human(t, agent, plan.get("needs_from_human") or "Rook made no tickets: " + plan["summary"])
        known_roles = {a.role for a in self.roster.agents.values()}
        ids: list[int] = []
        for i, spec in enumerate(plan["tickets"]):
            role = spec["role"] if spec["role"] in known_roles else "engineer"
            if role != spec["role"]:
                event(self.conn, "plan", "switchboard", f"unknown role {spec['role']!r} → engineer", t.id)
            kind = "qa" if role == "qa" else "research" if role in ("intel",) else "build"
            nt = board.add_ticket(
                self.conn, t.project_id, spec["title"], role, goal=spec.get("goal", ""),
                done_when=spec.get("done_when", ""), kind=kind, check_cmd=spec.get("check"),
                write_scope=spec.get("write_scope"), after=[ids[j] for j in spec.get("after") or []] + [],
                priority=t.priority, actor=agent.id)
            ids.append(nt.id)
        board.set_state(self.conn, t.id, "done", actor=agent.id,
                        note=f"{len(ids)} ticket(s): " + ", ".join(f"#{i}" for i in ids))
        event(self.conn, "plan", agent.id, plan["summary"][:300], t.id)
        if plan.get("needs_from_human"):
            self.conn.execute("INSERT INTO approvals (ticket_id, asked_by, what, created_at) VALUES (?,?,?,?)",
                              (t.id, agent.id, plan["needs_from_human"], time.time()))

    def _send_back(self, t: Ticket, agent: Agent | None, why: str) -> None:
        attempts = t.attempts + 1
        if attempts >= MAX_ATTEMPTS:
            with tx(self.conn):
                board.update(self.conn, t.id, state="blocked", attempts=attempts, feedback=why)
                self.conn.execute("INSERT INTO approvals (ticket_id, asked_by, what, created_at) VALUES (?,?,?,?)",
                                  (t.id, "switchboard", f"#{t.id} is stuck after {attempts} attempts:\n{why}",
                                   time.time()))
                event(self.conn, "stuck", "switchboard", f"#{t.id} stuck after {attempts} attempts", t.id)
            notify.send("A job is stuck", f"#{t.id} {t.title}: tried {attempts} times. It needs you (hq approvals).",
                        sound=True)
            return
        assignee = t.assignee  # the same agent retries with the feedback in its brief...
        current = self.roster.agents.get(t.assignee or "") or agent
        if attempts >= ESCALATE_AFTER and current and current.escalate:  # ...until it escalates
            assignee = current.escalate
            event(self.conn, "escalate", "switchboard",
                  f"#{t.id} handed from {current.name} to {self.roster.get(assignee).name}", t.id)
        with tx(self.conn):
            board.update(self.conn, t.id, state="ready", attempts=attempts, feedback=why, assignee=assignee)
            event(self.conn, "sent_back", "switchboard", f"#{t.id} sent back (attempt {attempts}): {why[:160]}", t.id)

    def _ask_human(self, t: Ticket, agent: Agent, what: str) -> None:
        with tx(self.conn):
            board.update(self.conn, t.id, state="needs_approval")
            self.conn.execute("INSERT INTO approvals (ticket_id, asked_by, what, created_at) VALUES (?,?,?,?)",
                              (t.id, agent.id, what, time.time()))
            event(self.conn, "approval", agent.id, f"#{t.id} needs you: {what[:160]}", t.id)
        notify.send(f"{agent.name} needs you", f"#{t.id}: {what}", sound=True)

    def _save_memory_proposals(self, t: Ticket, agent: Agent, rep: dict) -> None:
        for p in rep.get("memory_proposals") or []:
            if p.strip():
                memory.propose(p.strip(), agent.id, t.id)

    # ---------- loops ----------

    async def run_until_idle(self, poll: float = 0.5, max_seconds: float | None = None) -> None:
        """Keep dispatching until nothing is running and nothing more can start."""
        start = time.time()
        while True:
            self.tick()
            if not self.running:
                return
            if max_seconds and time.time() - start > max_seconds:
                return
            await asyncio.wait(list(self.running.values()), timeout=poll, return_when=asyncio.FIRST_COMPLETED)

    async def run_forever(self, poll: float = 3.0) -> None:
        while True:
            self.tick()
            if self.running:
                await asyncio.wait(list(self.running.values()), timeout=poll, return_when=asyncio.FIRST_COMPLETED)
            else:
                await asyncio.sleep(poll)
