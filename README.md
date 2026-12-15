# Vanguard

An AI company of Claude agents, with an original cyberpunk cast, that lives entirely in your terminal.

```
uv sync
uv run hq init
uv run hq project add ~/my-repo --check "python3 -m pytest -q"
uv run hq ticket add "Fix the discount bug" --goal "..." --done-when "tests pass"
uv run hq engine            # Switchboard: runs agents on the board (Ctrl-C to stop)
uv run hq                   # the terminal UI: Grid (home), b = Board, Enter = ident file, p = freeze
```

Other commands: `hq status`, `hq roster`, `hq ticket list|show`, `hq approvals`, `hq pause|resume`.
Runs on your Claude login (Pro works). Agents work one at a time by default (`hq engine --concurrency N`).

- **Design:** [docs/design.md](docs/design.md)
- **Progress:** [HANDOVER.md](HANDOVER.md), [Step 0](docs/step0-results.md), [Step 1](docs/step1-results.md)
- **Research:** [reports/](reports/)
