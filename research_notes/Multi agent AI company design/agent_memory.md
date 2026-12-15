# Memory Systems for LLM Agents (input for a multi-agent Claude company, Agent SDK, fresh-start runs)

Research date: 2026-12-16. About 20 tool calls. Several sources (Letta benchmark blog, full Mem0 and Zep paper bodies) could only be read through search snippets or abstracts, and those items are marked. Vendor numbers are labelled as self-reported.

## 1. How do the major memory systems work? (Letta/MemGPT, Mem0, Zep/Graphiti, LangMem, Cognee, A-MEM, Claude memory tool and context editing, Claude Code CLAUDE.md and auto-memory, ChatGPT memory, beads/file-based)

### Takeaway
The systems split into three families:
- **Extract-and-store services** (Mem0, Zep/Graphiti, Cognee). An LLM pulls facts or graph edges out of conversations and retrieval brings them back.
- **Agent-managed context** (Letta memory blocks, Anthropic memory tool, Claude Code auto-memory). The agent itself reads and edits structured text it controls.
- **Task-state trackers** (beads, progress logs).

For coding and work agents, Anthropic and Claude Code use plain files plus just-in-time grep and reads rather than vector retrieval.

### Cited Findings

**Comparison table** (every cell is sourced in the bullets below)

| System | What it stores | Retrieval | Write and consolidation | Ops complexity |
|---|---|---|---|---|
| Letta (MemGPT) | In-context "memory blocks" (editable text sections) plus archival/recall storage | Blocks are always in context; the rest by search tool | The agent edits its own blocks; a "sleep-time" background agent rewrites shared blocks asynchronously | Server + DB; a full agent runtime |
| Mem0 | Atomic facts (semantic/episodic); Mem0g adds a graph | Vector search (+ graph) | LLM extracts salient facts and consolidates them with existing memories | Hosted or OSS; vector DB, optional graph DB |
| Zep / Graphiti | Temporal knowledge graph (entities, relationships, history) | Graph + search | LLM builds a graph that is "temporally-aware" and keeps historical relationships | Graph DB (e.g. Neo4j) + service |
| LangMem | Semantic, episodic, **procedural** (the agent's own prompt) | LangGraph store | Prompt optimizer rewrites system prompt from feedback | LangGraph-native library |
| Cognee | KG built from unstructured data | 14 retrieval modes (RAG to graph CoT) | Ingestion pipeline extracts entities and relations | Graph + vector stores |
| A-MEM | Zettelkasten-style atomic notes with keywords, tags, links | Embedding + links | New notes link to old ones; "memory evolution" updates older notes | Research code |
| Claude memory tool | Files under `/memories` | Agent `view`s directory/files (just-in-time) | Agent create/str_replace/insert/delete/rename | You implement a client-side handler; trivial on local FS |
| Claude Code | CLAUDE.md (human-written rules) + auto-memory topic files with a MEMORY.md index | Index loaded at start; files read on demand; grep/glob for the codebase | Claude writes typed notes (user/feedback/project/reference) | Zero infra; markdown on disk |
| ChatGPT | "Saved memories" + "chat history" insights | Saved memories always in context | Model decides; user controls; temporary chats skip | Closed product |
| Beads | Issues/tasks graph + `bd remember` insights | `bd prime` injects into session | Agents file/close issues; hash IDs avoid merge collisions | Now Dolt-backed; getting heavier |

**Letta / MemGPT**
- Letta's sleep-time setup has all agents in the system share one or more memory blocks. A background agent edits the blocks asynchronously and the primary agent reads them when needed — [Letta docs, sleeptime](https://docs.letta.com/guides/agents/architectures/sleeptime/index.md); [Letta blog: memory blocks](https://letta.com/blog/memory-blocks)
- The sleep-time compute paper reports that precomputing during "sleep" cuts the test-time compute needed for the same accuracy by about 5x on Stateful GSM-Symbolic and Stateful AIME. These are reasoning tasks, not memory QA — [arXiv 2504.13171](https://arxiv.org/html/2504.13171v1); [Letta blog](https://letta.com/blog/sleep-time-compute)
- Letta reports that a plain filesystem agent (files attached, searched with simple tools) scored **74.0% on LoCoMo with GPT-4o-mini**, above Mem0's reported 68.5% for its best graph variant. Letta also says Mem0 did not answer questions about how its numbers were computed. This is a vendor claim; I saw only the search snippet because the page returned 403 — [Letta: Benchmarking AI agent memory](https://www.letta.com/blog/benchmarking-ai-agent-memory)
- Letta argues LoCoMo tests retrieval, not memory management. Its Letta Leaderboard instead creates memory interactions on the fly — [same](https://www.letta.com/blog/benchmarking-ai-agent-memory)

**Mem0**
- The paper describes a memory-centric architecture that "dynamically extracts, consolidates, and retrieves salient information". Mem0g adds graph memory and scores about 2% above base. It claims a 26% relative LLM-judge gain over OpenAI memory, about 91% lower p95 latency, and over 90% token savings versus full context. All of these are self-reported — [arXiv 2504.19413](https://arxiv.org/abs/2504.19413)
- Numbers from the paper as quoted by Zep: Mem0 base 66.88% J, Mem0 graph 68.44% J, Zep (as Mem0 ran it) 65.99% — [Zep blog](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/)
- Mem0 now claims 91.6–92.5% on LoCoMo and 93.4–94.4% on LongMemEval, all self-reported — [Mem0 benchmarks blog](https://mem0.ai/blog/ai-memory-benchmarks); [dev.to claimed-vs-observed](https://dev.to/gaurav_dadhich/the-state-of-ai-memory-in-2026-claimed-vs-observed-1n94)

**Zep / Graphiti**
- Graphiti is a "temporally-aware knowledge graph engine". It combines conversational and business data and keeps historical relationships. Reported results: DMR 94.8% vs MemGPT 93.4%; LongMemEval accuracy up to +18.5% with about 90% lower latency than baselines (self-reported) — [arXiv 2501.13956](https://arxiv.org/abs/2501.13956)

**LangMem and Cognee**
- LangMem supports semantic, episodic and procedural memory. Procedural memory means the agent rewrites its own system prompt from feedback. LangMem is LangGraph-native. One source says it was still at v0.0.30 (Oct 2025), with mostly dependency updates since — [LangChain launch blog](https://blog.langchain.com/langmem-sdk-launch); [usecarly review](https://www.usecarly.com/blog/langmem/)
- Cognee builds knowledge graphs from unstructured data and offers 14 retrieval modes. The source is Cognee's own comparison page — [Cognee](https://www.cognee.ai/blog/guides/open-source-memory-frameworks-llm-agents)

**A-MEM**
- A-MEM uses Zettelkasten-inspired atomic notes with context, keywords and tags. New notes link to related memories, and "memory evolution" updates older notes. It was a NeurIPS 2025 main-track paper evaluated on LoCoMo across six models — [arXiv 2502.12110](https://arxiv.org/html/2502.12110v9); [NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/19909c36f51abc4856b4560aff3d36d6-Abstract-Conference.html)
- According to a secondary survey, A-MEM beats the baselines on non-GPT models, but with GPT models full-context and MemGPT still lead in some categories. I did not verify this against the paper's tables — [Hitchhiker's Guide to Agentic AI](https://arxiv.org/pdf/2606.24937)

**Anthropic memory tool, context editing and compaction**
- The memory tool is client-side. Claude issues `view/create/str_replace/insert/delete/rename` on a `/memories` path, and your handler maps that path to any storage (files, DB). The tool type is `memory_20250818`. It is now stable on all Claude 4+ models. Python and TypeScript ship `BetaLocalFilesystemMemoryTool` — [Claude docs: memory tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool)
- The API auto-injects a system prompt: "ALWAYS VIEW YOUR MEMORY DIRECTORY BEFORE DOING ANYTHING ELSE … ASSUME INTERRUPTION: Your context window might be reset at any moment" — [same](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool)
- The recommended multi-session pattern for software work is in three steps — [same](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool); [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents):
  - An initializer session creates a progress log, a feature checklist and a reference to the init script.
  - Each later session reads those files first.
  - Each session updates the progress log at the end. A feature is marked complete only after end-to-end verification.
- Memory pairs with context editing (client-side clearing of stale tool results) and with server-side compaction. Per the docs, "compaction keeps the active context small … memory preserves the information that must survive summarization" — [same](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool)
- Anthropic reports two internal results, both self-reported and not independently verified — [Anthropic: context management](https://www.anthropic.com/news/context-management); [Towards AI critique](https://pub.towardsai.net/what-context-editing-actually-clears-and-what-it-costs-53f580a7e62e):
  - On an agentic-search eval, memory tool plus context editing gave +39% over baseline, and context editing alone gave +29%.
  - On a 100-turn web search eval, context editing cut token use by 84%.

**Claude Code CLAUDE.md and auto memory**
- CLAUDE.md is written by humans and loads every session. Docs advise keeping each file under 200 lines because "longer files consume more context and reduce adherence". `@path` imports don't reduce context cost. Contradictory instructions lead Claude to "pick one arbitrarily". Path-scoped `.claude/rules/` files load only when Claude touches matching files — [Claude Code memory docs](https://code.claude.com/docs/en/memory)
- How auto memory works — [same](https://code.claude.com/docs/en/memory):
  - Claude writes typed notes (`user`, `feedback`, `project`, `reference`).
  - It skips anything derivable from the code or git history, or already in CLAUDE.md.
  - Storage is `~/.claude/projects/<project>/memory/`: a `MEMORY.md` index with one line per memory, plus one topic file per memory.
  - Only the first 200 lines or 25KB of MEMORY.md load at start. Topic files are read on demand.
  - It is machine-local, and subagents can keep their own auto memory.
- CLAUDE.md and memory "aren't enforced configuration". For hard guarantees, use a PreToolUse hook — [same](https://code.claude.com/docs/en/memory)

**ChatGPT memory**
- ChatGPT has two parts: "saved memories" (explicit, always in context) and "reference chat history" (insights drawn from past chats, which change over time). Temporary Chats neither use nor create memories. The architecture is not documented publicly — [OpenAI help](https://help.openai.com/en/articles/8590148-memory-faq); [OpenAI blog](https://openai.com/blog/memory-and-new-controls-for-chatgpt)

**Beads (file/DB task memory)**
- Beads is Yegge's "distributed graph issue tracker for AI agents". `bd remember` stores insights and `bd prime` injects them into a session. Hash IDs (bd-a1b2) avoid merge collisions in multi-agent and multi-branch work — [beads README](https://raw.githubusercontent.com/steveyegge/beads/main/README.md); [Yegge, Introducing Beads](https://steve-yegge.medium.com/introducing-beads-a-coding-agent-memory-system-637d7d92514a)
- Thoughtworks Radar (Nov 2026) rates it "Trial". It notes that Dolt is now the only backend, and that the HTTP API, work leases and store sync make it "heavier than the lightweight tracker it started as" — [Thoughtworks Radar](https://www.thoughtworks.com/radar/tools/beads)

**Grep vs vector retrieval**
- Anthropic: Claude Code uses a hybrid. CLAUDE.md loads up front, and glob/grep/head/tail fetch data just-in-time, which "avoids issues with stale indexing". The trade-off is that "runtime exploration is slower than retrieving pre-computed data" — [Anthropic: Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

### Inferences
- For Claude agents, the memory tool, Claude Code auto-memory and the Anthropic harness pattern all point the same way: plain text files the model edits itself, a small always-loaded index, and on-demand reads. The model is trained against this interface, which is a strong reason to copy it rather than introduce embeddings.
- Graph and vector services mainly help with large volumes of conversational facts about many users, such as chat personalization. They are less useful for a small team of work agents whose knowledge is decisions, conventions and task state.
- Procedural memory (LangMem-style prompt rewriting, or Claude Code "feedback" notes and skills) is the most useful kind for a work-agent company: lessons that change behaviour.

### Gaps
- I could not read the full text of Letta's benchmark post (403), so its exact tool set is not confirmed.
- I did not extract the Mem0 and Zep paper bodies (operation types such as ADD/UPDATE/DELETE/NOOP, Zep's bi-temporal edge invalidation details). Those come from my background knowledge and are not cited here.
- I found no reliable public description of ChatGPT memory internals.

## 2. Benchmark results and disputes (LoCoMo, LongMemEval)

### Takeaway
Published memory benchmarks are badly contested. Vendors re-run each other's systems with misconfigurations, judge prompts are tuned, and LoCoMo conversations (about 16–26K tokens) fit in context, so a full-context baseline beats most memory systems on it. Treat every vendor number as an upper bound.

### Cited Findings
- **Zep vs Mem0.** Zep says Mem0 misconfigured it: both speakers were set as "user", timestamps were put in the text instead of `created_at`, and searches ran sequentially. Zep's corrected score is 75.14% J vs Mem0g's 68.44%. A full-context GPT-4o-mini baseline scored **72.90%**, beating Mem0's best. Zep's p95 search latency was 0.632s, Mem0g 0.657s and Mem0 base 0.200s — [Zep blog](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/)
- **Zep's criticisms of LoCoMo itself** — [same](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/):
  - Conversations are about 16–26K tokens.
  - There are no knowledge-update questions.
  - Category 5 has no ground truth.
  - It contains image, speaker-attribution and ambiguity errors.
- **Mem0's counter-claims.** Mem0 rebutted that Zep was misconfigured, re-ran Zep at 58.44%, and alleged errors in how the adversarial category was included. I saw these only through search summaries — [Mem0 blog](https://mem0.ai/blog/ai-memory-benchmarks); [Atlan summary](https://atlan.com/know/zep-vs-mem0/)
- **Independent re-run (by a competitor).** The author is affiliated with Maximem, which sells a competing product (Synap). Using a standardized harness (gpt-5 answerer, binary judge, five seeds), they observed Mem0 at 57.5%, and later 73.8%, on LongMemEval vs Mem0's claimed 93.4%. They attribute the gap to benchmark-specific prompt tuning: dataset-specific equivalence rules and a judge prompt that leans "yes". They found multi-session synthesis hardest for all vendors — [dev.to](https://dev.to/gaurav_dadhich/the-state-of-ai-memory-in-2026-claimed-vs-observed-1n94)
- **Redis re-run (also a vendor).** On a common GPT-4o backbone, Redis reports 86.5% LongMemEval for its own strategy. Its reproduction of Vertex Memory Bank scored 42.4%, against about 70% claimed in that system's paper — [Redis report](https://redis.io/resources/agent-memory-benchmark-report/)
- **Neutral academic study.** Long-context LLMs achieve higher factual recall than a Mem0-based memory system on most of LongMemEval, LoCoMo and PersonaMem v2. Memory stays competitive on persona consistency. I saw this only as a search snippet — [arXiv 2603.04814](https://arxiv.org/html/2603.04814)
- **Not directly comparable.** Zep's 94.7% (2026) and Mem0's 92.5% LoCoMo claims use different models and setups — [Zep vs Mem0 summary](https://atlan.com/know/zep-vs-mem0/)

### Inferences
- No benchmark measures what a work-agent company needs: whether agent B correctly reuses a decision agent A made last week, and stops using it once it is outdated. Build a small internal eval of about 20 "does the agent recall decision X / respect superseded decision Y" cases.
- Benchmarks barely separate "dump everything into context" from fancy memory at current context sizes. That argues for spending effort on curation and compaction (what goes in), not on retrieval infrastructure.

### Gaps
- I found no fully neutral, peer-reviewed head-to-head of Letta, Mem0, Zep, Cognee and LangMem on one harness.
- No benchmark is targeted at coding or work-agent memory.

## 3. Shared team memory vs per-agent memory in multi-agent systems

### Takeaway
Working patterns:
- A shared, structured, append-mostly store (blackboard, task tracker or shared memory block) with role-scoped writes.
- Small private notes per agent.
- Subagents that return condensed summaries (1–2K tokens) instead of raw context.

Naive global sharing creates clutter, write contention and weak access control.

### Cited Findings
- Anthropic: subagents use tens of thousands of tokens each but return "a condensed, distilled summary of its work (often 1,000–2,000 tokens)". This showed "substantial improvement over single-agent systems on complex research tasks" — [Anthropic: Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Letta sleep-time agents share memory blocks across agents. A background agent maintains them and foreground agents read them — [Letta docs](https://docs.letta.com/guides/agents/architectures/sleeptime/index.md)
- Blackboard multi-agent systems — [arXiv 2507.01701](https://arxiv.org/html/2507.01701v1); [arXiv 2510.01285](https://arxiv.org/pdf/2510.01285):
  - LbMAS replaces each agent's private memory with a shared blackboard and adds critic and conflict-resolver agents.
  - Salemi et al. have a central agent post requests and other agents volunteer to respond. They report 13–57% relative improvement in task success over RAG and master-slave baselines.
- PatchBoard has agents apply validated JSON Patch updates to a shared structured state instead of free-form chat, for auditability — [arXiv 2605.29313](https://arxiv.org/pdf/2605.29313v1)
- A survey warns that naive global memory sharing causes clutter, write contention and weak role-based access control — [Memory in the Age of AI Agents, arXiv 2512.13564](https://arxiv.org/pdf/2512.13564)
- Beads coordinates multiple agents through git and hash IDs. Thoughtworks notes it added work leases for concurrency — [beads README](https://raw.githubusercontent.com/steveyegge/beads/main/README.md); [Thoughtworks Radar](https://www.thoughtworks.com/radar/tools/beads)
- Claude Code supports per-subagent auto memory and shared project CLAUDE.md and rules. Path-scoped rules load only when relevant — [Claude Code memory docs](https://code.claude.com/docs/en/memory)

### Inferences
Recommended layering for the company:
- **Layer 1, company constitution.** A small (under 200 lines), human-curated, always-loaded file, like CLAUDE.md.
- **Layer 2, shared knowledge base.** A MEMORY.md-style index loaded at start, with topic and decision files read on demand.
- **Layer 3, per-role notes.** Only that agent's own lessons ("feedback" type).
- **Layer 4, task board.** Status and handoffs live in SQLite (beads-like), not prose.

Other rules for the multi-agent setup:
- Agents hand off through the task board and short summaries, never through raw transcripts.
- Give a single "librarian" or consolidator agent (sleep-time style, e.g. run at the end of each job) write authority over the shared KB. Other agents propose memories into an inbox. This avoids write contention and gives one place to filter poisoning.

### Gaps
- I found no rigorous study comparing shared vs per-agent memory for multi-agent coding teams specifically.

## 4. Memory hygiene: staleness, conflicts, forgetting, poisoning

### Takeaway
Poisoning is the most serious and least solved risk. Persistent-memory injection succeeds at high rates, and standard prompt-injection defenses don't cover it. Staleness and contradiction are handled best by explicit supersession (bi-temporal or "valid until" markers, decision logs), size caps and periodic pruning. Simply accumulating is not enough.

### Cited Findings
- **MINJA (NeurIPS 2025).** Through ordinary user queries alone, it reports above 95% injection success and above 70% attack success. Detection and memory sanitization were reported as largely ineffective — [arXiv 2601.05504](https://arxiv.org/html/2601.05504v1); [TechRadar](https://www.techradar.com/au/pro/security/experts-find-ai-agents-can-be-tricked-into-remembering-fake-facts-for-months-so-how-do-we-stop-it)
- **"From Untrusted Input to Trusted Memory".** It identifies four memory write channels and nine structural vulnerabilities, and finds that agents which write and retrieve memory more aggressively are easier to exploit. Prompt-injection defenses don't transfer; average attack success was about 50% — [arXiv 2606.04329](https://arxiv.org/abs/2606.04329)
- **Sleeper and dormant payloads.** These activate in later sessions, with reported injection rates above 97% — [arXiv 2605.15338](https://arxiv.org/html/2605.15338). Trojan Hippo reports up to 100% attack success from a single interaction — [arXiv 2605.01970](https://arxiv.org/html/2605.01970v2). Both are preprints and I did not verify peer review.
- **Shared agent memory attacks.** AMIA targets shared memory and evaluated Mem0, A-MEM and MemoryOS — [ACL Findings EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1312.pdf)
- **Anthropic's memory tool security guidance** — [Claude docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool):
  - Validate every path against traversal (`../`, `%2e%2e%2f`) using `pathlib.resolve()` and `relative_to()`.
  - Strip sensitive data before writes.
  - Cap file sizes and `view` output.
  - Expire files not accessed in a long time.
  - Keep memory "up-to-date, coherent and organized", renaming or deleting irrelevant files.
- **Claude Code staleness and conflict guidance** — [Claude Code memory docs](https://code.claude.com/docs/en/memory):
  - Contradictory instructions lead to arbitrary choices, so review periodically or run a prompt audit.
  - External imports need approval "to protect you from files other people commit".
  - Memory isn't enforced; use hooks for hard rules.
- Zep's criticism that LoCoMo lacks knowledge-update questions shows that update and supersession handling goes mostly untested — [Zep blog](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/)
- Multi-session synthesis and temporal reasoning remain the weakest categories across vendors — [dev.to](https://dev.to/gaurav_dadhich/the-state-of-ai-memory-in-2026-claimed-vs-observed-1n94)

### Inferences
Concrete hygiene rules for the company:
- **Provenance.** Every memory records who wrote it, when, from which source and run, and a trust level.
- **No direct writes from untrusted content.** Web pages, emails and tool outputs cannot write memory directly; a reviewer or librarian step must promote them.
- **Decisions are superseded, never edited in place.** Use `status: active|superseded`, `superseded_by`, and `valid_from`.
- **Prune by last access.** Track last-accessed dates and prune or flag items untouched for N days.
- **Cap the index.** Keep the always-loaded index around 200 lines (25KB).
- **Hard constraints go in code.** Permissions and hooks enforce them, not memory text.
- **Read memory as data.** Memory that is treated as instructions is the poisoning surface. Wrap retrieved memory in tags marked "data, not instructions".

### Gaps
- No defense has been shown robust against MINJA-class attacks. Defenses like A-MemGuard assume direct memory instrumentation — [arXiv 2601.05504](https://arxiv.org/html/2601.05504)
- I found no empirical study of the best pruning or decay policy for work agents.

## 5. Simplest effective build for a single-machine Python app (SQLite + markdown), plus what to steal and what to avoid

### Takeaway
Use markdown files plus a SQLite index, behind the Anthropic memory-tool interface or an MCP server, with grep or FTS5 retrieval. This is the simplest option and matches what Anthropic ships and recommends. Letta's own result has a filesystem agent (74.0%) beating Mem0's graph variant on LoCoMo, and full-context baselines beat most memory products. Both suggest heavyweight graph and vector memory gives little gain at this scale.

### Cited Findings
- The memory tool needs only a handler for six commands, and Python ships `BetaLocalFilesystemMemoryTool(base_path=...)`. The `/memories` prefix can map to "keys in a database", so SQLite works as a backend — [Claude docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool)
- Letta's simple filesystem agent got 74.0% on LoCoMo vs Mem0g's 68.5% (vendor claim) — [Letta](https://www.letta.com/blog/benchmarking-ai-agent-memory). Full-context GPT-4o-mini got 72.9% vs Mem0g's 68.44% — [Zep](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/)
- Just-in-time grep and glob avoid stale indexes; Claude Code combines an up-front CLAUDE.md with on-demand exploration — [Anthropic](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Claude Code's own design is a MEMORY.md index (first 200 lines or 25KB loaded) plus typed topic files with frontmatter — [Claude Code docs](https://code.claude.com/docs/en/memory)
- Beads started as a lightweight git-friendly tracker but has become heavy (Dolt, HTTP API, leases). That is a caution against over-engineering task memory — [Thoughtworks Radar](https://www.thoughtworks.com/radar/tools/beads)

### What's smart / what to steal
- **From Claude Code**, steal the index-plus-topic-files structure — [docs](https://code.claude.com/docs/en/memory):
  - A typed frontmatter schema (`user`, `feedback`, `project`, `reference`; add `decision`).
  - "Don't store what's derivable from code or git".
  - A hard cap on what is always loaded.
  - Rules scoped by path or role so they load only when relevant.
- **From the Anthropic harness**, steal the initializer, progress-log and end-of-run-update protocol, plus "assume interruption", and mark work complete only after verification — [memory tool docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool)
- **From Letta**, steal sleep-time consolidation: an asynchronous librarian that merges, dedupes and rewrites shared blocks between runs — [Letta docs](https://docs.letta.com/guides/agents/architectures/sleeptime/index.md)
- **From Zep/Graphiti**, steal temporal validity: keep history and mark facts superseded instead of overwriting them — [arXiv 2501.13956](https://arxiv.org/abs/2501.13956)
- **From LangMem**, steal procedural memory: turn repeated feedback into edits to role prompts or skills, reviewed by a human — [LangChain](https://blog.langchain.com/langmem-sdk-launch)
- **From A-MEM**, steal atomic notes with keywords and links to related notes, which makes grep and FTS retrieval work well — [arXiv 2502.12110](https://arxiv.org/html/2502.12110v9)
- **From beads**, steal a task graph with collision-free IDs as the coordination memory between agents — [beads](https://raw.githubusercontent.com/steveyegge/beads/main/README.md)
- **From context engineering**, steal three things — [Anthropic](https://www.anthropic.com/news/context-management):
  - Subagents return summaries of 1–2K tokens.
  - Clear stale tool results.
  - Use compaction together with memory.

### What to avoid
- **Picking a vendor on benchmark numbers.** The disputes show ±20-point swings depending on configuration — [dev.to](https://dev.to/gaurav_dadhich/the-state-of-ai-memory-in-2026-claimed-vs-observed-1n94); [Zep](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/)
- **Auto-extracting facts from every transcript into a vector DB.** It invites clutter and poisoning; aggressive memory writers are easier to exploit — [arXiv 2606.04329](https://arxiv.org/abs/2606.04329)
- **Long, always-loaded memory files.** They reduce adherence — [Claude Code docs](https://code.claude.com/docs/en/memory)
- **Unrestricted shared writes.** They cause clutter and contention — [arXiv 2512.13564](https://arxiv.org/pdf/2512.13564)

### Inferences (proposed minimal design)
- **`memory/` directory of markdown files.** It holds `INDEX.md` (under 200 lines, always loaded) plus `decisions/`, `lessons/<role>/`, `reference/` and `projects/`. Each file has YAML frontmatter: `type, author_agent, created, last_verified, status, supersedes, trust, tags`.
- **SQLite tables:**
  - `memories` mirrors the frontmatter and adds FTS5 over the body.
  - `tasks` is the beads-like board: id, status, owner, deps, handoff_summary.
  - `runs` is an episodic log: run summary, links and cost.
  - `memory_inbox` holds proposed writes.
- **Retrieval.** Load INDEX.md at start, then the agent calls `memory.search` (FTS5/grep) and `memory.read`. Skip embeddings until FTS demonstrably fails; sqlite-vec can be added later in the same file.
- **Write policy:**
  - Worker agents write only to `memory_inbox` and their own `lessons/<role>/`.
  - A librarian agent runs at the end of each run (sleep-time style). It dedupes, resolves conflicts by superseding, promotes items to the shared KB, rebuilds INDEX.md and flags stale items.
  - Anything sourced from untrusted external content is quarantined until reviewed.
- **Interface.** Expose memory through the Anthropic memory tool (handler mapped to `memory/`) or an MCP server, so it works the same for every Agent SDK run. Add path-traversal checks and size caps as the docs specify.
- **Estimated effort.** A few hundred lines of Python, no extra services. Operational complexity stays close to zero, compared with a Neo4j-backed Graphiti or a Letta server.

### Gaps
- I found no published head-to-head of SQLite FTS5 vs embeddings on agent work memory. The recommendation rests on the Letta and full-context results plus Anthropic's design choices, not on a direct test.
- Cost figures in dollars per memory operation for Mem0, Zep and Letta hosted plans were not gathered.
