import subprocess
from pathlib import Path

import pytest

from vanguard import board, db, roster


@pytest.fixture(autouse=True)
def vanguard_home(tmp_path, monkeypatch):
    home = tmp_path / "vhome"
    monkeypatch.setenv("VANGUARD_HOME", str(home))
    monkeypatch.setenv("VANGUARD_NOTIFY", "0")
    return home


@pytest.fixture
def conn(vanguard_home):
    c = db.connect()
    yield c
    c.close()


@pytest.fixture
def crew():
    return roster.load()


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path) -> Path:
    """A tiny project: calc.add is broken and the test says so."""
    r = tmp_path / "proj"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.name", "Test")
    _git(r, "config", "user.email", "t@example.com")
    (r / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    (r / "test_calc.py").write_text("from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "init")
    return r


@pytest.fixture
def project(conn, repo):
    return board.add_project(conn, repo, name="proj", check_cmd="python3 -m pytest -q")
