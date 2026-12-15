from vanguard import board, report, roster


def test_roster_is_original_and_consistent(crew):
    assert {"rook", "nova", "prism", "bastion", "codex"} <= set(crew.agents)
    assert crew.for_role("engineer")[0].id == "nova"
    assert crew.get("prism").readonly and not crew.get("prism").writes
    assert crew.get("nova").writes
    assert set(crew.daemons) == {"switchboard", "warden", "gauge"}


def test_system_prompt_is_stable_for_caching(crew):
    a = crew.get("nova")
    assert roster.system_prompt(a) == roster.system_prompt(a)
    assert "Nova" in roster.system_prompt(a)
    assert "read-only" in roster.system_prompt(crew.get("prism"))


def test_tickets_and_deps(conn, project):
    t1 = board.add_ticket(conn, project, "write test", "qa")
    t2 = board.add_ticket(conn, project, "build", "engineer", after=[t1.id])
    assert not board.deps_done(conn, t2.id)
    board.set_state(conn, t1.id, "done")
    assert board.deps_done(conn, t2.id)
    assert board.deps_of(conn, t2.id) == [t1.id]


def test_report_validation():
    r = report.blank(summary="ok")
    assert r["outcome"] == "done"
    import pytest
    with pytest.raises(report.ReportError):
        report.validate({"outcome": "done"})
