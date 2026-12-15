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
