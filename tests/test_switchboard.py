"""End-to-end flows through Switchboard with fake agents (no tokens)."""

import subprocess
import time

from vanguard import board, gauge, paths, report
from vanguard.runner import FakeRunner
from vanguard.switchboard import Switchboard


def main_file(repo, name="calc.py"):
    return subprocess.run(["git", "-C", str(repo), "show", f"main:{name}"], capture_output=True, text=True).stdout


def script_fix_then_accept(agent, brief, wd):
    if agent.role == "engineer":
        (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
        return report.blank(summary="fixed add", files_changed=["calc.py"])
    if agent.role == "reviewer":
        assert "return a + b" in brief  # the reviewer sees the diff, nothing else
        return report.blank(summary="looks right", verdict="ACCEPT")
    raise AssertionError(agent.id)


async def test_build_review_merge(conn, crew, project, repo):
    t = board.add_ticket(conn, project, "Fix add", "engineer", goal="add() should add")
    runner = FakeRunner(script_fix_then_accept)
    sb = Switchboard(conn, crew, runner)
    await sb.run_until_idle()
    assert [c[0] for c in runner.calls] == ["nova", "prism"]
    assert board.get_ticket(conn, t.id).state == "done"
    assert "return a + b" in main_file(repo)
    assert gauge.latest(conn).five_hour == 0.1


async def test_failed_check_sends_back_with_feedback(conn, crew, project, repo):
    tries = {"n": 0}

    def script(agent, brief, wd):
        if agent.role == "reviewer":
            return report.blank(verdict="ACCEPT")
        tries["n"] += 1
        if tries["n"] == 1:
            (wd / "calc.py").write_text("def add(a, b):\n    return a * b\n")  # still wrong
        else:
            assert "failed" in brief  # feedback from the check is in the next brief
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
        return report.blank(summary="tried")

    t = board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    t = board.get_ticket(conn, t.id)
    assert t.state == "done" and t.attempts == 1


async def test_review_changes_needed_then_accept(conn, crew, project, repo):
    reviews = {"n": 0}

    def script(agent, brief, wd):
        if agent.role == "reviewer":
            reviews["n"] += 1
            if reviews["n"] == 1:
                return report.blank(verdict="CHANGES_NEEDED", findings=["calc.py:2: add a docstring"])
            return report.blank(verdict="ACCEPT")
        if "docstring" in brief:
            (wd / "calc.py").write_text('def add(a, b):\n    """Add."""\n    return a + b\n')
        else:
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
        return report.blank()

    t = board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert board.get_ticket(conn, t.id).state == "done"
    assert '"""Add."""' in main_file(repo)


async def test_escalation_and_stuck(conn, crew, project):
    seen = []

    def script(agent, brief, wd):
        seen.append(agent.id)
        return report.blank(outcome="failed", summary="could not do it")

    t = board.add_ticket(conn, project, "Impossible", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert seen == ["nova", "nova", "cipher"]  # escalates after 2 attempts
    t = board.get_ticket(conn, t.id)
    assert t.state == "blocked"
    assert conn.execute("SELECT COUNT(*) FROM approvals WHERE state='pending'").fetchone()[0] == 1


async def test_needs_approval_goes_to_human(conn, crew, project):
    def script(agent, brief, wd):
        return report.blank(outcome="needs_approval", needs_from_human="install requests")

    t = board.add_ticket(conn, project, "Needs a package", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert board.get_ticket(conn, t.id).state == "needs_approval"
    row = conn.execute("SELECT what, asked_by FROM approvals").fetchone()
    assert row["what"] == "install requests" and row["asked_by"] == "nova"


async def test_dependencies_order_and_brief_context(conn, crew, project):
    order = []

    def script(agent, brief, wd):
        order.append(agent.id)
        if agent.role == "qa":
            (wd / "test_more.py").write_text("def test_more():\n    assert True\n")
            return report.blank(summary="QA wrote test_more.py", files_changed=["test_more.py"])
        if agent.role == "engineer":
            assert "QA wrote test_more.py" in brief  # earlier job's report is in the brief
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            return report.blank()
        return report.blank(verdict="ACCEPT")

    qa = board.add_ticket(conn, project, "Write test", "qa", check_cmd="true")
    board.add_ticket(conn, project, "Fix add", "engineer", after=[qa.id])
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert order == ["bastion", "prism", "nova", "prism"]


async def test_gauge_freeze_and_pause(conn, crew, project):
    t = board.add_ticket(conn, project, "Fix add", "engineer")
    gauge.record(conn, {"status": "allowed",
                        "unifiedWindows": {"five_hour": {"utilization": 0.85, "resetsAt": time.time() + 3600}}})
    sb = Switchboard(conn, crew, FakeRunner(lambda *a: report.blank()))
    assert sb.tick() == []
    gauge.record(conn, {"status": "allowed",
                        "unifiedWindows": {"five_hour": {"utilization": 0.65, "resetsAt": time.time() + 3600}}})
    assert sb.tick() == []  # slow: new builds wait, only reviews/QA/retries start
    gauge.record(conn, {"status": "allowed",
                        "unifiedWindows": {"five_hour": {"utilization": 0.2, "resetsAt": time.time() + 3600}}})
    paths.paused_flag().parent.mkdir(parents=True, exist_ok=True)
    paths.paused_flag().touch()
    assert sb.tick() == []
    paths.paused_flag().unlink()
    assert sb.tick() == [t.id]
    await sb.run_until_idle()


async def test_crashing_runner_does_not_kill_engine(conn, crew, project):
    def script(agent, brief, wd):
        return RuntimeError("network down")

    t = board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    t = board.get_ticket(conn, t.id)
    assert t.state == "blocked" and "network down" in t.feedback


async def test_caches_are_never_committed(conn, crew, project, repo):
    def script(agent, brief, wd):
        if agent.role == "reviewer":
            return report.blank(verdict="ACCEPT")
        (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
        (wd / "__pycache__").mkdir(exist_ok=True)
        (wd / "__pycache__" / "calc.cpython-312.pyc").write_bytes(b"junk")
        return report.blank()

    board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    files = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True).stdout
    assert "__pycache__" not in files and ".pytest_cache" not in files


async def test_recovers_runs_left_by_a_dead_engine(conn, crew, project):
    t = board.add_ticket(conn, project, "Fix add", "engineer")
    board.update(conn, t.id, state="running")
    conn.execute("INSERT INTO runs (ticket_id, agent_id, started_at) VALUES (?,?,?)", (t.id, "nova", time.time()))
    sb = Switchboard(conn, crew, FakeRunner(lambda *a: report.blank()))
    t = board.get_ticket(conn, t.id)
    assert t.state == "ready" and "interrupted" in t.feedback
    assert conn.execute("SELECT status FROM runs").fetchone()[0] == "stopped"
