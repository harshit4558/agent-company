"""Step 3: Rook's plans, security routing, multi-reviewer merges, approvals."""

import subprocess

from vanguard import board, guard, report
from vanguard.runner import FakeRunner
from vanguard.switchboard import Switchboard


def plan(*tickets, summary="plan", question=None):
    return {"summary": summary, "needs_from_human": question, "tickets": list(tickets)}


def spec(title, role, after=(), check=None, scope=None):
    return {"title": title, "role": role, "goal": title, "done_when": "tests pass", "after": list(after),
            "check": check, "write_scope": scope}


async def test_ask_plans_then_builds_test_first(conn, crew, project, repo):
    order = []

    def script(agent, brief, wd):
        order.append(agent.id)
        if agent.role == "director":
            assert "`qa`" in brief and "Test first" in brief and "Fix add" in brief
            assert wd == repo.resolve() or wd == repo  # planners read the project itself
            return plan(spec("Test for add", "qa", check="true"), spec("Fix add", "engineer", after=[0]))
        if agent.role == "qa":
            (wd / "test_more.py").write_text("def test_more():\n    assert True\n")
            return report.blank()
        if agent.role == "engineer":
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            return report.blank()
        return report.blank(verdict="ACCEPT")

    board.add_ticket(conn, project, "Plan: Fix add", "director", kind="plan", goal="Fix add", needs_review=False)
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert order == ["rook", "bastion", "prism", "nova", "prism"]
    assert all(t.state == "done" for t in board.list_tickets(conn))


async def test_unclear_request_asks_the_user(conn, crew, project):
    def script(agent, brief, wd):
        return plan(summary="unclear", question="Which page do you mean?")

    t = board.add_ticket(conn, project, "Plan: fix it", "director", kind="plan", goal="fix it", needs_review=False)
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert board.get_ticket(conn, t.id).state == "needs_approval"
    assert board.pending_approvals(conn)[0]["what"] == "Which page do you mean?"


async def test_security_changes_need_wraith_too(conn, crew, project, repo):
    seen = []

    def script(agent, brief, wd):
        seen.append(agent.id)
        if agent.role == "engineer":
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            (wd / "auth.py").write_text("TOKEN_HEADER = 'x'\n")
            return report.blank()
        return report.blank(verdict="ACCEPT")

    t = board.add_ticket(conn, project, "Fix add and auth", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert seen == ["nova", "prism", "wraith"]
    assert board.get_ticket(conn, t.id).state == "done"


async def test_security_changes_needed_blocks_merge(conn, crew, project, repo):
    rounds = {"wraith": 0}

    def script(agent, brief, wd):
        if agent.role == "engineer":
            (wd / "auth.py").write_text("SECRET_CHECK = True\n" if "hardcoded" in brief else "SECRET = 'abc'\n")
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            return report.blank()
        if agent.role == "security":
            rounds["wraith"] += 1
            if rounds["wraith"] == 1:
                return report.blank(verdict="CHANGES_NEEDED", findings=["auth.py:1: hardcoded secret"])
        return report.blank(verdict="ACCEPT")

    t = board.add_ticket(conn, project, "Auth", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert board.get_ticket(conn, t.id).state == "done"
    main = subprocess.run(["git", "-C", str(repo), "show", "main:auth.py"], capture_output=True, text=True).stdout
    assert "SECRET_CHECK" in main  # the merged version is the fixed one


async def test_approve_with_allowed_command(conn, crew, project, repo):
    def script(agent, brief, wd):
        if agent.role == "reviewer":
            return report.blank(verdict="ACCEPT")
        if "You may now run: pip install six" in brief:
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            return report.blank()
        return report.blank(outcome="needs_approval", needs_from_human="install six")

    t = board.add_ticket(conn, project, "Needs six", "engineer")
    runner = FakeRunner(script)
    sb = Switchboard(conn, crew, runner)
    await sb.run_until_idle()
    a = board.pending_approvals(conn)[0]
    board.decide(conn, a["id"], approve=True, allow=["pip install six"])
    assert board.get_ticket(conn, t.id).grants == ["pip install six"]
    await sb.run_until_idle()
    assert board.get_ticket(conn, t.id).state == "done"


async def test_reject_without_note_cancels(conn, crew, project):
    def script(agent, brief, wd):
        return report.blank(outcome="needs_approval", needs_from_human="delete the database")

    t = board.add_ticket(conn, project, "Risky", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    board.decide(conn, board.pending_approvals(conn)[0]["id"], approve=False)
    assert board.get_ticket(conn, t.id).state == "cancelled"


def test_grants_unlock_only_that_exact_command(tmp_path):
    kw = dict(workdir=tmp_path, readonly=False, allowed_tools=("Bash",))
    assert not guard.check("Bash", {"command": "pip install six"}, **kw).allow
    assert guard.check("Bash", {"command": "pip install six"}, grants=("pip install six",), **kw).allow
    assert not guard.check("Bash", {"command": "pip install six; rm -rf ~"}, grants=("pip install six",), **kw).allow
    assert not guard.check("Bash", {"command": "pip install requests"}, grants=("pip install six",), **kw).allow
