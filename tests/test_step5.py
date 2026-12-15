"""Step 5: Warden (loops, overruns, daily cap), notifications, the Ledger screen."""

import time

from vanguard import board, notify, report
from vanguard.runner import FakeRunner
from vanguard.switchboard import Switchboard
from vanguard.warden import Warden


def test_warden_catches_loops_not_normal_work():
    w = Warden()
    for f in ("a.py", "b.py", "c.py", "a.py", "b.py"):
        assert w.observe_tool("Read", {"file_path": f}) is None
    for _ in range(2):
        assert w.observe_tool("Bash", {"command": "pytest -q"}) is None
    w.observe_tool("Bash", {"command": "pytest -q"})
    reason = w.observe_tool("Bash", {"command": "pytest -q"})
    assert reason and "loop" in reason


def test_warden_overrun():
    w = Warden(max_run_seconds=0.01)
    time.sleep(0.02)
    assert "minutes" in w.overrun()


async def test_daily_cap_stops_new_runs(conn, crew, project):
    board.add_ticket(conn, project, "Fix add", "engineer")
    sb = Switchboard(conn, crew, FakeRunner(lambda *a: report.blank()))
    sb.daily_cap = 0
    assert sb.tick() == []
    assert conn.execute("SELECT COUNT(*) FROM events WHERE actor='warden'").fetchone()[0] == 1


def test_notifications_are_off_in_tests():
    assert not notify.enabled()


async def test_ledger_screen(conn, crew, project):
    from vanguard.tui import data
    from vanguard.tui.app import LedgerScreen, VanguardApp

    def script(agent, brief, wd):
        if agent.role == "reviewer":
            return report.blank(verdict="ACCEPT")
        (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
        return report.blank()

    board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert {r["key"] for r in data.ledger_by(conn, "agent_id")} == {"nova", "prism"}
    assert data.ledger_days(conn)[-1] == 260  # 2 fake runs x 130 tokens
    assert data.top_tickets(conn)[0]["id"] == 1
    app = VanguardApp(conn=conn, crew=crew)
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("l")
        await pilot.pause()
        assert isinstance(app.screen, LedgerScreen)
        assert app.screen.query_one("#by-agent").row_count == 2
