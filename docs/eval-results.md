# Eval results

## Run 1: 2026-12-16 01:47, started with the Pro window at 84%

**17/17 passed** (the test stopped itself at 97% of the 5-hour window, as designed). Not run yet: the 3
ask-mode tasks, where Rook plans the work (`binary-search`, `stack`, `email`).

| | |
|---|---|
| Pipeline per task | Nova (Sonnet) fixes → Switchboard runs the tests itself → Prism (Opus) reviews only the diff → merge to main |
| Runs | 34 (2 per task: one build, one review). Zero retries, zero escalations |
| Tokens in | ≈1.22M total, ≈72K per task (mostly cache reads of the lean prefix) |
| Tokens out | ≈31.9K total, ≈1.9K per task |
| Time | 21–44 s per task |
| Usage | ≈0.8% of the Pro 5-hour window per task (84% → 97% over 17 tasks) |

Task list and raw numbers: `evals/results-run1.json`.

### What it shows
- The full pipeline works for real, end to end, 17 times in a row with no retries.
- **Cost per small task is about 0.8% of a Pro window.** So a fresh window covers roughly 100 small fixes,
  or fewer for bigger ones.
- Prism (Opus) is the larger share of each task. If usage gets tight, try Sonnet for reviews (`model` in
  `vanguard/roster.toml`) and compare.

## Run 2: 2026-12-16 03:09, fresh window

**3/3 passed.** These are the ask-mode tasks: a plain-English request goes to Rook, who plans it into tickets.

| Task | Agents | Runs | Tokens in / out | Time |
|---|---|---|---|---|
| binary-search | Rook → Bastion (test first) → Prism → Pip → Prism | 5 | ≈159K / 6.6K | 72 s |
| stack | Rook → Pip → Prism | 3 | ≈97K / 3.3K | 32 s |
| email | Rook → Pip → Prism | 3 | ≈112K / 5.0K | 46 s |

- This is the first real run of Rook's planning. It worked every time: for the bug fix, Rook planned test first, so Bastion wrote the test and Pip fixed it.
- Rook sent this easy work to Pip, the junior on Haiku, instead of Nova. That's cheaper, and every fix still passed Prism's review.
- Usage: about 1% of the window per task (0% → 4%).

## Total: 20/20 passed

No retries, no escalations, no approvals needed. Raw numbers: `evals/results-run1.json`, `evals/results-run2.json`.
