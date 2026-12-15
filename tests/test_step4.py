"""Step 4: Codex's memory library, chat with the crew, the Comms and Library screens."""

from vanguard import board, chat, memory, report
from vanguard.runner import FakeRunner
from vanguard.switchboard import Switchboard
from vanguard.tui.app import CommsScreen, LibraryScreen, VanguardApp


async def test_proposals_trigger_codex_and_get_archived(conn, crew, project):
    for i in range(5):
        memory.propose(f"fact {i}", "nova", 1)
    seen = {}

    def script(agent, brief, wd):
        assert agent.id == "codex" and wd == memory.root()
        seen["brief"] = brief
        (wd / "INDEX.md").write_text("# Index\n- fact 0..4 (topics/facts.md)\n")
        return report.blank(summary="filed 5")

    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert "fact 4" in seen["brief"] and "How to keep the library" in seen["brief"]
    assert memory.pending() == []
    assert list((memory.root() / "archive").glob("proposals-*.jsonl"))
    assert "fact 0..4" in memory.index_file().read_text()


async def test_failed_tidy_gives_proposals_back(conn, crew, project):
    memory.propose("the user prefers tabs", "user", trusted=True)

    def script(agent, brief, wd):
        assert "TRUSTED" in brief
        return RuntimeError("boom")

    runner = FakeRunner(script)
    await Switchboard(conn, crew, runner).run_until_idle(max_seconds=10)
    assert [p["text"] for p in memory.pending()] == ["the user prefers tabs"]
    assert len(runner.calls) == 1  # no retry loop
    assert [t.state for t in board.list_tickets(conn) if t.kind == "memory"] == ["failed"]


async def test_lessons_reach_the_agent(conn, crew, project):
    memory.ensure()
    (memory.root() / "roles" / "nova.md").write_text("- Run make lint before reporting.\n")
    briefs = []

    def script(agent, brief, wd):
        briefs.append((agent.id, brief))
        if agent.role == "engineer":
            (wd / "calc.py").write_text("def add(a, b):\n    return a + b\n")
            return report.blank()
        return report.blank(verdict="ACCEPT")

    board.add_ticket(conn, project, "Fix add", "engineer")
    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    nova_brief = next(b for a, b in briefs if a == "nova")
    assert "Run make lint before reporting" in nova_brief


async def test_chat_echo_answers_and_routes_work(conn, crew, project):
    def script(agent, brief, wd):
        if agent.id == "echo":
            assert "user: can you add a search page?" in brief
            return report.blank(summary="Got it. That's real work, so I'm passing it to Rook.",
                                follow_ups=["Add a search page"])
        if agent.id == "rook":
            return {"summary": "one ticket", "needs_from_human": None, "tickets": []}
        raise AssertionError(agent.id)

    chat.user_says(conn, crew, "can you add a search page?")
    sb = Switchboard(conn, crew, FakeRunner(script))
    await sb.run_until_idle()
    msgs = [(m["sender"], m["text"]) for m in chat.recent(conn, "#hq")]
    assert msgs[0] == ("user", "can you add a search page?")
    assert msgs[1][0] == "echo" and "Rook" in msgs[1][1]
    assert msgs[2][0] == "switchboard" and "Passed to Rook" in msgs[2][1]
    assert any(t.kind == "plan" for t in board.list_tickets(conn))


async def test_mentions_and_dms_pick_the_agent(conn, crew, project):
    assert chat.who_answers("hey @Nova what's up", "#hq", crew) == "nova"
    assert chat.who_answers("hello", "@prism", crew) == "prism"
    assert chat.who_answers("hello", "#hq", crew) == "echo"
    t = chat.user_says(conn, crew, "why did #3 fail?", channel="@cipher")
    assert t.assignee == "cipher" and t.kind == "chat"

    def script(agent, brief, wd):
        return report.blank(summary="Timeout in the test. Here's the proof.")

    await Switchboard(conn, crew, FakeRunner(script)).run_until_idle()
    assert chat.recent(conn, "@cipher")[-1]["sender"] == "cipher"


async def test_comms_and_library_screens(conn, crew, project):
    memory.ensure()
    app = VanguardApp(conn=conn, crew=crew)
    async with app.run_test(size=(140, 45)) as pilot:
        await pilot.press("c")
        await pilot.pause()
        assert isinstance(app.screen, CommsScreen)
        await pilot.press(*"hello crew")
        await pilot.press("enter")
        await pilot.pause()
        assert chat.recent(conn, "#hq")[-1]["text"] == "hello crew"
        await pilot.press("escape")
        await pilot.press("m")
        await pilot.pause()
        assert isinstance(app.screen, LibraryScreen)
