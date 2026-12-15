"""Drive the TUI headlessly with Textual's Pilot, on a company filled by a fake run (no tokens)."""

from vanguard import board, report
from vanguard.runner import FakeRunner
from vanguard.switchboard import Switchboard
from vanguard.tui import data
from vanguard.tui.app import (ApprovalsScreen, BoardScreen, CrewScreen, GridScreen, IdentScreen, VanguardApp,
                              ident_code, scramble)


def fix_script(agent, brief, wd):
    if agent.role == "reviewer":
        return report.blank(summary="clean", verdict="ACCEPT")
    (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    return report.blank(summary="fixed add", files_changed=["calc.py"])


async def _filled(conn, crew, project):
    board.add_ticket(conn, project, "Fix add", "engineer")
    board.add_ticket(conn, project, "Later thing", "engineer", state="backlog")
    await Switchboard(conn, crew, FakeRunner(fix_script)).run_until_idle()


async def test_data_layer(conn, crew, project):
    await _filled(conn, crew, project)
    rows = data.crew(conn, crew)
    assert {r.agent.id for r in rows} == set(crew.agents)
    assert all(r.status == "idle" for r in rows)
    assert data.board_counts(conn)["done"] == 2
    st = data.agent_stats(conn, crew, "nova")
    assert st.jobs == 1 and st.succeeded == 1 and dict(st.achievements)["First Merge"]
    assert dict(st.linked).get("prism") == 1
    assert data.agent_stats(conn, crew, "prism").skills == [("reviewing", 1)]
    lines, off = data.read_log(data.current_log(conn, "nova"))
    assert lines[0]["kind"] == "start" and off > 0


async def test_grid_board_and_ident(conn, crew, project):
    await _filled(conn, crew, project)
    app = VanguardApp(conn=conn, crew=crew)
    async with app.run_test(size=(140, 45)) as pilot:
        assert isinstance(app.screen, GridScreen)
        await pilot.pause()
        top = str(app.screen.query_one("#topbar").render())
        assert "V A N G U A R D" in top and "10%" in top
        await pilot.press("enter")
        await pilot.pause(1.0)  # let the decrypt animation finish
        assert isinstance(app.screen, IdentScreen)
        body = str(app.screen.query_one("#ident-body").render())
        assert "STATS" in body and "ACHIEVEMENTS" in body
        await pilot.press("escape")
        await pilot.press("b")
        await pilot.pause()
        assert isinstance(app.screen, BoardScreen)
        await pilot.press("p")
        assert (conn and __import__("vanguard.paths", fromlist=["x"]).paused_flag().exists())
        await pilot.press("p")


def test_helpers():
    assert ident_code("nova") == "0xN0-VA"
    s = scramble("HELLO WORLD", 5)
    assert s.startswith("HELLO ") and len(s) == 11


async def test_approvals_and_crew_screens(conn, crew, project):
    def script(agent, brief, wd):
        return report.blank(outcome="needs_approval", needs_from_human="install six")

    t = board.add_ticket(conn, project, "Needs six", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    app = VanguardApp(conn=conn, crew=crew)
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("a")
        await pilot.pause()
        assert isinstance(app.screen, ApprovalsScreen)
        assert "install six" in str(app.screen.query_one("#appr-detail").render())
        await pilot.press("y")
        await pilot.pause()
        assert board.get_ticket(conn, t.id).state == "ready"
        await pilot.press("g")
        await pilot.press("r")
        await pilot.pause()
        assert isinstance(app.screen, CrewScreen)


def test_live_log_shows_short_paths_and_plans():
    from vanguard.tui.app import render_event
    wd = "/var/folders/x/T/eval/shop"
    tool = {"kind": "tool", "tool": "Read", "input": '{"file_path": "/private/var/folders/x/T/eval/shop/cart.py"}'}
    assert "cart.py" in render_event(tool, wd).plain and "folders" not in render_event(tool, wd).plain
    plan = {"kind": "end", "report": {"summary": "QA first, then fix", "tickets": [{}, {}]}}
    assert render_event(plan).plain.startswith("✓ planned 2 tickets")
