# Step 1 results (2026-12-16)

**Verdict: PASS.** A real ticket went from the board to a tested, reviewed, merged change, with no human touching code.

## The end-to-end run (sandbox repo `shop`, bug: discount subtracted instead of applied as a fraction)
| # | Who | What happened | Turns | Tokens in (mostly cache) | Out |
|---|---|---|---|---|---|
| 1 | Nova (Sonnet) | Changed `cart.py` to `sum(prices) * (1 - discount)`, ran the tests herself: 2 passed | 6 | ≈52.8K | 934 |
| – | Switchboard | Committed, re-ran `python3 -m pytest -q` itself: passed. Opened review #2 | – | 0 | 0 |
| 2 | Prism (Opus) | Saw only the diff. ACCEPT, plus 3 follow-ups (input validation, Decimal for money, let reviewers run tests) | 5 | ≈28.7K | 1,527 |
| – | Switchboard | Merged main into the branch, re-ran the check, fast-forwarded `main`, removed the worktree | – | 0 | 0 |

- **Opus works on the Pro plan** (Prism ran on it).
- **Personality shows up but stays out of the facts:** "Quick fix: total() now multiplies by (1 - discount)…"

## Bugs found by the real run and fixed
1. **Reviewers couldn't run tests:** the read-only guard allowed `python -m pytest` but not `python3 -m pytest`.
   Fixed, with Prism's exact command added as a test.
2. **Found earlier by the fake-runner tests:** Python caches were being committed, and stale bytecode made a correct
   fix fail. Checks now run with `PYTHONDONTWRITEBYTECODE=1` and no pytest cache, and cache folders are never committed.

## Tests
`uv run pytest -q`: 18 pass, using a fake runner, so no tokens. Covered:
- build → check → review → merge
- a failed check sends the ticket back with feedback in the next brief
- CHANGES_NEEDED → fix → ACCEPT
- escalation (Nova → Cipher) after 2 failures, and blocked after 3
- needs-approval
- dependency order, and the dependency's report showing up in the next brief
- Gauge freeze/slow and the pause switch
- a crashing run doesn't stop the engine
- caches are never committed
- guard rules
