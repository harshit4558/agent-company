"""`hq eval`: the company's real-world test. Each task is a tiny project with a bug or a missing piece and
a test that proves it. The crew must get the test passing on main, through the full pipeline
(ticket → engineer → Switchboard's check → review → merge). Uses REAL usage: run it on purpose.

Results go to evals/results-<time>.json in the Vanguard repo (or --out)."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

T = "\n"

TASKS: list[dict] = [
    {"id": "discount", "request": "total() should apply discount as a fraction (0.1 = 10% off).",
     "files": {"shop.py": "def total(prices, discount=0.0):\n    return sum(prices) - discount\n",
               "test_shop.py": "from shop import total\n\ndef test_off():\n    assert total([10, 20], 0.1) == 27\n\ndef test_none():\n    assert total([10, 20]) == 30\n"}},
    {"id": "average-empty", "request": "average([]) should return 0 instead of crashing.",
     "files": {"stats.py": "def average(xs):\n    return sum(xs) / len(xs)\n",
               "test_stats.py": "from stats import average\n\ndef test_empty():\n    assert average([]) == 0\n\ndef test_avg():\n    assert average([1, 3]) == 2\n"}},
    {"id": "fizzbuzz", "request": "fizzbuzz(15) must return 'FizzBuzz'.",
     "files": {"fb.py": "def fizzbuzz(n):\n    if n % 3 == 0:\n        return 'Fizz'\n    if n % 5 == 0:\n        return 'Buzz'\n    if n % 15 == 0:\n        return 'FizzBuzz'\n    return str(n)\n",
               "test_fb.py": "from fb import fizzbuzz\n\ndef test_all():\n    assert [fizzbuzz(i) for i in (3, 5, 15, 7)] == ['Fizz', 'Buzz', 'FizzBuzz', '7']\n"}},
    {"id": "palindrome", "request": "is_palindrome should ignore case, spaces and punctuation.",
     "files": {"text.py": "def is_palindrome(s):\n    return s == s[::-1]\n",
               "test_text.py": "from text import is_palindrome\n\ndef test_loose():\n    assert is_palindrome('A man, a plan, a canal: Panama')\n\ndef test_not():\n    assert not is_palindrome('hello')\n"}},
    {"id": "slugify", "request": "slugify should lowercase and join words with single hyphens, dropping punctuation.",
     "files": {"slug.py": "def slugify(s):\n    return s.replace(' ', '-')\n",
               "test_slug.py": "from slug import slugify\n\ndef test_slug():\n    assert slugify('  Hello, World!  Again ') == 'hello-world-again'\n"}},
    {"id": "word-count", "request": "word_count should count words split by any whitespace, including newlines and tabs.",
     "files": {"wc.py": "def word_count(s):\n    return len(s.split(' '))\n",
               "test_wc.py": "from wc import word_count\n\ndef test_ws():\n    assert word_count('a b\\nc\\td  e') == 5\n\ndef test_empty():\n    assert word_count('') == 0\n"}},
    {"id": "celsius", "request": "c_to_f has the wrong formula.",
     "files": {"temp.py": "def c_to_f(c):\n    return c * 5 / 9 + 32\n",
               "test_temp.py": "from temp import c_to_f\n\ndef test_f():\n    assert c_to_f(100) == 212\n    assert c_to_f(0) == 32\n"}},
    {"id": "clamp", "request": "Implement clamp(value, lo, hi).",
     "files": {"mathx.py": "def clamp(value, lo, hi):\n    raise NotImplementedError\n",
               "test_mathx.py": "from mathx import clamp\n\ndef test_clamp():\n    assert [clamp(v, 0, 10) for v in (-5, 5, 15)] == [0, 5, 10]\n"}},
    {"id": "dedupe", "request": "dedupe must keep the first occurrence order.",
     "files": {"lists.py": "def dedupe(xs):\n    return list(set(xs))\n",
               "test_lists.py": "from lists import dedupe\n\ndef test_order():\n    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]\n"}},
    {"id": "parse-kv", "request": "parse_kv('a=1;b=2') should return {'a': '1', 'b': '2'} and ignore empty parts.",
     "files": {"kv.py": "def parse_kv(s):\n    return dict(p.split('=') for p in s.split(';'))\n",
               "test_kv.py": "from kv import parse_kv\n\ndef test_kv():\n    assert parse_kv('a=1;b=2;') == {'a': '1', 'b': '2'}\n\ndef test_empty():\n    assert parse_kv('') == {}\n"}},
    {"id": "chunk", "request": "chunk(xs, n) drops the last partial chunk; it should keep it.",
     "files": {"chunks.py": "def chunk(xs, n):\n    return [xs[i:i + n] for i in range(0, len(xs) - n + 1, n)]\n",
               "test_chunks.py": "from chunks import chunk\n\ndef test_chunk():\n    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]\n"}},
    {"id": "roman", "request": "to_roman must handle subtractive forms (4 = IV, 9 = IX, 14 = XIV, 40 = XL).",
     "files": {"roman.py": "def to_roman(n):\n    out = ''\n    for v, s in ((50, 'L'), (10, 'X'), (5, 'V'), (1, 'I')):\n        while n >= v:\n            out += s\n            n -= v\n    return out\n",
               "test_roman.py": "from roman import to_roman\n\ndef test_roman():\n    assert [to_roman(n) for n in (4, 9, 14, 40, 3)] == ['IV', 'IX', 'XIV', 'XL', 'III']\n"}},
    {"id": "flatten", "request": "flatten should flatten nested lists of any depth.",
     "files": {"flat.py": "def flatten(xs):\n    return [y for x in xs for y in x]\n",
               "test_flat.py": "from flat import flatten\n\ndef test_deep():\n    assert flatten([1, [2, [3, [4]]], 5]) == [1, 2, 3, 4, 5]\n"}},
    {"id": "safe-div", "request": "safe_div should return None when dividing by zero.",
     "files": {"div.py": "def safe_div(a, b):\n    return a / b\n",
               "test_div.py": "from div import safe_div\n\ndef test_zero():\n    assert safe_div(1, 0) is None\n\ndef test_ok():\n    assert safe_div(6, 3) == 2\n"}},
    {"id": "deep-merge", "request": "merge(a, b) should merge nested dicts recursively; b wins on conflicts.",
     "files": {"merge.py": "def merge(a, b):\n    return {**a, **b}\n",
               "test_merge.py": "from merge import merge\n\ndef test_deep():\n    assert merge({'x': {'a': 1, 'b': 1}}, {'x': {'b': 2}}) == {'x': {'a': 1, 'b': 2}}\n"}},
    {"id": "vowels", "request": "count_vowels should be case-insensitive.",
     "files": {"vowels.py": "def count_vowels(s):\n    return sum(c in 'aeiou' for c in s)\n",
               "test_vowels.py": "from vowels import count_vowels\n\ndef test_case():\n    assert count_vowels('AEiou xyz') == 5\n"}},
    {"id": "title-case", "request": "title() should keep small words (a, an, the, of, and) lowercase unless first.",
     "files": {"titles.py": "def title(s):\n    return s.title()\n",
               "test_titles.py": "from titles import title\n\ndef test_small():\n    assert title('the lord of the rings') == 'The Lord of the Rings'\n"}},
    {"id": "binary-search", "mode": "ask", "request": "binary_search misses the last element. Fix it.",
     "files": {"search.py": "def binary_search(xs, x):\n    lo, hi = 0, len(xs) - 1\n    while lo < hi:\n        mid = (lo + hi) // 2\n        if xs[mid] == x:\n            return mid\n        if xs[mid] < x:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n",
               "test_search.py": "from search import binary_search\n\ndef test_all():\n    xs = [1, 3, 5, 7]\n    assert [binary_search(xs, v) for v in xs] == [0, 1, 2, 3]\n    assert binary_search(xs, 4) == -1\n"}},
    {"id": "stack", "mode": "ask", "request": "Add peek() and is_empty() to the Stack class.",
     "files": {"stack.py": "class Stack:\n    def __init__(self):\n        self.items = []\n\n    def push(self, x):\n        self.items.append(x)\n\n    def pop(self):\n        return self.items.pop()\n",
               "test_stack.py": "from stack import Stack\n\ndef test_stack():\n    s = Stack()\n    assert s.is_empty()\n    s.push(1); s.push(2)\n    assert s.peek() == 2 and not s.is_empty()\n    assert s.pop() == 2\n"}},
    {"id": "email", "mode": "ask", "request": "valid_email accepts obvious junk. Make it reject missing '@', missing domain dot, and spaces.",
     "files": {"email_check.py": "def valid_email(s):\n    return len(s) > 3\n",
               "test_email_check.py": "from email_check import valid_email\n\ndef test_good():\n    assert valid_email('a@b.co')\n\ndef test_bad():\n    for s in ('abcd', 'a@b', 'a b@c.com', '@b.com'):\n        assert not valid_email(s), s\n"}},
]

CHECK = "python3 -m pytest -q"


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


def make_repo(base: Path, task: dict) -> Path:
    r = base / task["id"]
    r.mkdir(parents=True)
    for name, body in task["files"].items():
        (r / name).write_text(body, encoding="utf-8")
    _git(r, "init", "-q", "-b", "main")
    _git(r, "add", "-A")
    _git(r, "-c", "user.name=Eval", "-c", "user.email=eval@local", "commit", "-q", "-m", "task")
    return r


def check_main(repo: Path) -> bool:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_ADDOPTS": "-p no:cacheprovider"}
    p = subprocess.run(CHECK, shell=True, cwd=repo, capture_output=True, text=True, env=env, timeout=300)
    return p.returncode == 0


async def run_task(task: dict, base: Path, model: str | None, per_task_seconds: float) -> dict:
    from . import board, db, gauge, roster
    from .runner import SDKRunner
    from .switchboard import Switchboard

    home = base / f"home-{task['id']}"
    os.environ["VANGUARD_HOME"] = str(home)
    os.environ["VANGUARD_NOTIFY"] = "0"
    repo = make_repo(base, task)
    conn = db.connect()
    project = board.add_project(conn, repo, name=task["id"], check_cmd=CHECK)
    if task.get("mode") == "ask":
        board.add_ticket(conn, project, f"Plan: {task['request'][:60]}", "director", kind="plan",
                         goal=task["request"], needs_review=False)
    else:
        board.add_ticket(conn, project, task["request"][:70], "engineer", goal=task["request"],
                         done_when=f"`{CHECK}` passes.")
    sb = Switchboard(conn, roster.load(), SDKRunner(model_override=model))
    sb.freeze_at, sb.slow_at = 0.97, 0.97  # the eval decides for itself when to stop (see main loop)
    started = time.time()
    await sb.run_until_idle(max_seconds=per_task_seconds)
    passed = check_main(repo)
    runs = [dict(r) for r in conn.execute("SELECT agent_id, turns, input_tokens + cache_write + cache_read AS tin, "
                                          "output_tokens AS tout, status FROM runs")]
    states = [t.state for t in board.list_tickets(conn)]
    reading = gauge.latest(conn)
    conn.close()
    return {"id": task["id"], "mode": task.get("mode", "ticket"), "passed": passed,
            "seconds": round(time.time() - started), "runs": len(runs),
            "agents": [r["agent_id"] for r in runs], "turns": sum(r["turns"] or 0 for r in runs),
            "tokens_in": sum(r["tin"] or 0 for r in runs), "tokens_out": sum(r["tout"] or 0 for r in runs),
            "states": states, "window_after": reading.five_hour if reading else None}


async def main(n: int | None, only: list[str] | None, model: str | None, out: Path | None,
               stop_at: float, per_task_seconds: float) -> list[dict]:
    tasks = [t for t in TASKS if not only or t["id"] in only][: n or None]
    base = Path(tempfile.mkdtemp(prefix="vanguard-eval-"))
    results = []
    print(f"▓▒░ VANGUARD EVAL ░▒▓  {len(tasks)} task(s) · workspace {base}")
    for i, task in enumerate(tasks, 1):
        r = await run_task(task, base, model, per_task_seconds)
        results.append(r)
        mark = "✓" if r["passed"] else "✗"
        w = f"{r['window_after']:.0%}" if r["window_after"] is not None else "?"
        print(f" {mark} {i:>2}/{len(tasks)} {task['id']:<14} {r['mode']:<6} runs={r['runs']} "
              f"agents={'+'.join(r['agents'])} in≈{r['tokens_in']} out={r['tokens_out']} "
              f"{r['seconds']}s · window {w}", flush=True)
        if r["window_after"] is not None and r["window_after"] >= stop_at:
            print(f" ⏸ stopping: usage window at {r['window_after']:.0%} (limit {stop_at:.0%})")
            break
    passed = sum(r["passed"] for r in results)
    print(f"\n{passed}/{len(results)} passed · runs {sum(r['runs'] for r in results)} · "
          f"tokens in≈{sum(r['tokens_in'] for r in results)} out={sum(r['tokens_out'] for r in results)}")
    out = out or Path(__file__).resolve().parent.parent / "evals" / f"results-{time.strftime('%Y%m%d-%H%M')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model_override": model, "results": results}, indent=2))
    print(f"saved {out}")
    return results


def cli(a) -> None:
    asyncio.run(main(a.n, a.only, a.model, Path(a.out) if a.out else None, a.stop_at, a.task_seconds))
