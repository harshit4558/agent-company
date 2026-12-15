"""Step 6: help, command palette, and every screen rendering at small and large sizes."""

import pytest

from vanguard import board, memory, report
from vanguard.runner import FakeRunner
from vanguard.switchboard import Switchboard
from vanguard.tui.app import HelpScreen, VanguardApp


def script(agent, brief, wd):
    if agent.role == "reviewer":
        return report.blank(verdict="ACCEPT", summary="clean")
    (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    return report.blank(summary="fixed", memory_proposals=["calc.add adds"])


@pytest.mark.parametrize("size", [(80, 24), (200, 60)])
async def test_every_screen_renders(conn, crew, project, size):
    board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    memory.ensure()
    app = VanguardApp(conn=conn, crew=crew)
    async with app.run_test(size=size) as pilot:
        for key in ("b", "g", "a", "g", "r", "g", "c", "escape", "m", "g", "l", "g"):
            await pilot.press(key)
            await pilot.pause()
        await pilot.press("enter")
        await pilot.pause(1.0)
        await pilot.press("escape")
        await pilot.press("question_mark")
        await pilot.pause()
        assert isinstance(app.screen, HelpScreen)
        await pilot.press("escape")


async def test_palette_ask_and_say(conn, crew, project):
    app = VanguardApp(conn=conn, crew=crew)
    async with app.run_test(size=(140, 45)) as pilot:
        app.ask_rook("add a search page")
        app.say("hi @nova")
        await pilot.pause()
    kinds = sorted(t.kind for t in board.list_tickets(conn))
    assert kinds == ["chat", "plan"]
    assert [t.assignee for t in board.list_tickets(conn) if t.kind == "chat"] == ["nova"]


def test_eval_tasks_are_real_failures(tmp_path):
    """Every eval task starts broken (its test fails) and has a unique id."""
    from vanguard import eval as ev
    assert len(ev.TASKS) == 20 and len({t["id"] for t in ev.TASKS}) == 20
    for t in ev.TASKS:
        repo = ev.make_repo(tmp_path, t)
        assert not ev.check_main(repo), t["id"]
