# Multi-agent "AI company / AI software team" frameworks: inspiration for a Claude-agent company (Marvel-named roles, terminal TUI, agents launched on demand via the Claude Agent SDK)

Research date: 2026-12-16. Sources were checked via web search and fetch where possible. Claims marked **[unverified-this-session]** come from the original papers' arXiv pages and the researcher's background knowledge, but their exact numbers were not re-fetched in this session. Check them before quoting.

---

## Q1. Framework-by-framework: role definition, communication/handoff, quality enforcement, results, weaknesses, cost, status, and what to steal or avoid

### Takeaway
The frameworks that last share three traits. They pass **structured artifacts** between roles rather than free chat (MetaGPT). They keep **one writer, with other agents adding intelligence** (Cognition/Devin, Anthropic's research system). They keep **work state in a ticket/task system with budgets and approvals** (Paperclip, 2026). The original "software company" role-plays (ChatDev 1.0, MetaGPT's company) are no longer actively developed in that form. ChatDev became a generic zero-code workflow builder. MetaGPT became the commercial product Atoms. AutoGen is in maintenance mode.

### Cited Findings

#### MetaGPT (DeepWisdom / FoundationAgents), arXiv 2308.00352, ICLR 2024
- **Roles:** Product Manager, Architect, Project Manager, Engineer, and QA Engineer. MetaGPT encodes human Standardized Operating Procedures (SOPs) into prompt sequences, and the paper describes the result as an "assembly line" — [arXiv 2308.00352](https://arxiv.org/abs/2308.00352) [unverified-this-session for role list wording; the paper is confirmed]
- **Handoff:** Roles exchange **structured documents** (PRD, system design, API/interface specs, task lists) rather than free dialogue. A shared **message pool with publish-subscribe** lets each role subscribe only to the message types it needs. The paper also adds an "executable feedback" loop in which the Engineer runs and debugs code — [MetaGPT paper HTML v7](https://arxiv.org/html/2308.00352v7) [unverified-this-session for mechanism detail]
- **Results (self-reported):** 85.9% Pass@1 on HumanEval with GPT-4. On the authors' SoftwareDev set, executability was 3.75 for MetaGPT vs 2.25 for ChatDev, and human revision cost was 0.83 vs 2.5. MetaGPT used more tokens in total (31,255 vs 19,292) but fewer tokens per line of code (about 124–127 vs about 249). There is an internal inconsistency on run time: the text says 503s, while the table gives 503s without feedback and 541s with it, against 762s for ChatDev — [arXiv 2308.00352 PDF](https://arxiv.org/pdf/2308.00352)
- **Independent replication is weaker:** The Co-Saving paper measured MetaGPT executability at 0.112 vs 0.368 for ChatDev, the reverse of the original ordering. This was a different setup — [Co-Saving, arXiv 2505.21898](https://arxiv.org/pdf/2505.21898)
- **Failure analysis:** MetaGPT is one of the 7 systems in the MAST failure study, which found failure rates of 41%–86.7% across the 7 systems — [MAST, arXiv 2503.13657](https://arxiv.org/html/2503.13657v3)
- **Status, late 2026:** DeepWisdom's commercial line runs MetaGPT, then MGX, then **Atoms**, rebranded on 13 Jan 2026. Atoms is positioned as a "virtual company" that goes beyond code to market research, Stripe payments, and deployment. No user or pricing data was found after early 2026 — [KrASIA](https://kr-asia.com/from-metagpt-to-atoms-deepwisdom-leads-chinas-push-into-vibe-coding); [DataLearner](https://www.datalearner.com/en/blog/metagpt-rebrands-atoms-ai-business-building); [atoms.dev/metagpt](https://atoms.dev/metagpt)

#### ChatDev (OpenBMB / Tsinghua), arXiv 2307.07924, ACL 2024
- **Roles and handoff:** A virtual software company (CEO, CTO, programmer, reviewer, tester, and others). A **chat chain** controls *what* gets communicated and in what order, across design, coding, and testing phases. Each phase is a multi-turn dialogue between an instructor and an assistant pair. **Communicative dehallucination** controls *how* agents communicate: the assistant asks for specifics before answering, which reduces hallucination. The paper found natural language helps design and code-as-language helps debugging. Paper versions run v1 (16 Jul 2023) to v5 (5 Jun 2024) — [arXiv 2307.07924](https://arxiv.org/abs/2307.07924)
- **Follow-ups:** Experiential Co-Learning, which mines shortcut "experiences" from past runs for reuse, is at [arXiv 2312.17025](https://arxiv.org/abs/2312.17025). Iterative Experience Refinement is at [arXiv 2405.04219](https://arxiv.org/abs/2405.04219). Co-Saving (resource-aware collaboration) is at [arXiv 2505.21898](https://arxiv.org/pdf/2505.21898). All three are [unverified-this-session] beyond their existence.
- **Quality under failure analysis:** ChatDev reached only about 33.3% correctness on the MAST "ProgramDev" benchmark. Two interventions helped with the same model (GPT-4o). Giving the CEO the final say before termination raised success by 9.4%. Adding a high-level task-objective verification step raised it by 15.6%. The authors conclude that tactical prompt fixes are not enough and structural redesign is needed — [MAST paper](https://arxiv.org/html/2503.13657v3); [search summary of the 33.33% figure](https://arxiv.org/abs/2503.13657v2)
- **Status:** **ChatDev 2.0 "DevAll"** was released on 7 Jan 2026. It pivots to a **zero-code, config-driven, general multi-agent platform** with a visual drag-and-drop canvas and a Python SDK. The original software-company version lives on the `chatdev1.0` branch. v2.1.0 adds OpenClaw integration and a Python SDK — [ChatDev README](https://raw.githubusercontent.com/OpenBMB/ChatDev/HEAD/README.md); [v2.0.0 release](https://newreleases.io/project/github/OpenBMB/ChatDev/release/v2.0.0); [GitHub](https://github.com/OpenBMB/ChatDev)

#### CrewAI
- **Roles:** Each agent has a `role`, a `goal`, and an optional `backstory`. The backstory adds persona and tone and improves prompt quality — [DataCamp guide](https://www.datacamp.com/tutorial/crew-ai). Agents support **structured outputs via Pydantic** — [CrewAI docs](https://docs.crewai.com/introduction)
- **Crews vs Flows:** "Flows are the backbone of your AI application, while Crews are the units of work within your Flow." Flows are event-driven and stateful. Tasks and Flows support guardrails, callbacks, and human-in-the-loop. Processes can be sequential, hierarchical, or hybrid — [CrewAI docs](https://docs.crewai.com/introduction); [v1.15 docs](https://docs.crewai.com/v1.15.52/en/introduction.md)
- **Hierarchical process:** An auto-created or custom manager delegates work and validates outcomes. A forum reply notes that workers are effectively treated as tools of the manager — [CrewAI hierarchical docs](https://docs.crewai.com/v1.15.52/en/learn/hierarchical-process.md)
- **Criticism:** Several community threads report problems with the hierarchical process:
  - the manager tries to call a delegation tool that doesn't exist — [forum](https://community.crewai.com/t/hierarchical-process-manager-cannot-delegate-issue-coworker-not-found/6302)
  - it routes work to the wrong agent — [forum](https://community.crewai.com/t/manager-agent-delegates-task-to-wrong-agent-in-a-hierarchical-process/3179)
  - giving the manager tools breaks it — [forum](https://community.crewai.com/t/crewai-hierarchical-process-can-manager-agents-have-tools-getting-orange-error-when-manager-agent-has-tools/7082)
  - one thread asks outright "does hierarchical process even work?" — [forum](https://community.crewai.com/t/does-hierarchical-process-even-work-your-experience-is-highly-appreciated/2690)
  - Towards Data Science published "Why CrewAI's manager-worker architecture fails and how to fix it", but it returned 403 and could not be read — [TDS](https://towardsdatascience.com/why-crewais-manager-worker-architecture-fails-and-how-to-fix-it/)
- **Status:** Active. Docs are versioned through at least v1.15.x — [docs](https://docs.crewai.com/v1.15.52/en/introduction.md)

#### AutoGen, AG2, and Microsoft Agent Framework
- **Design:** "Conversable agents" talk to each other. **GroupChat** uses a manager that picks the next speaker, either round-robin, by LLM selection, or via custom functions — [AutoGen paper arXiv 2308.08155](https://arxiv.org/abs/2308.08155) [unverified-this-session]. Magentic-One, a later Microsoft orchestrator, uses a star topology with an Orchestrator and specialist agents and is one of the 7 MAST-studied systems — [MAST](https://arxiv.org/html/2503.13657v3)
- **Status:** The AutoGen repo has been in **maintenance mode** since about Oct 2025. It gets no new features and is community-managed — [GitHub microsoft/autogen](https://github.com/microsoft/autogen). **Microsoft Agent Framework**, which merges AutoGen and Semantic Kernel, is the successor. It is reported to have reached 1.0 GA on 3 Apr 2026, a secondary source — [VentureBeat](https://venturebeat.com/ai/microsoft-retires-autogen-and-debuts-agent-framework-to-unify-and-govern); [agentmarketcap](https://agentmarketcap.ai/blog/2026/04/13/microsoft-autogen-maintenance-mode-agent-framework-sunset-2026). **AG2** is a separate community fork of AutoGen 0.2, led by Chi Wang and Qingyun Wu. The "original creators" framing is disputed — [DEV community thread](https://dev.to/maximsaplin/microsoft-autogen-has-split-in-2-wait-3-no-4-parts-2p58/comments)
- **Failure data:** AG2 (MathChat) is one of the MAST-studied systems. MAST tested interventions on it (structured prompts with a verification section, and a verifier agent), but the result numbers were in an appendix that was not retrieved — [MAST](https://arxiv.org/html/2503.13657v3)

#### CAMEL (camel-ai.org), arXiv 2303.17760, NeurIPS 2023
- **Design:** Two-agent **role-playing**: an AI user gives instructions and an AI assistant carries them out, with an optional task-specifier agent. **Inception prompting** is the system prompt that fixes each agent's role, forbids role flipping, and sets the format and termination rules. Known failure modes include role flipping, assistant repeating instructions, flake replies, and infinite loops — [arXiv 2303.17760](https://arxiv.org/abs/2303.17760) [unverified-this-session for failure-mode list]
- **Status:** CAMEL's newer orchestration layer is **Workforce**. OWL, a GAIA-focused agent, and **Eigent**, a local-first desktop multi-agent app on CAMEL Workforce (Jan 2026 post), build on it. OWL's README lists no updates after May 2025. No source says whether RolePlaying is deprecated — [OWL repo](https://github.com/camel-ai/owl); [CAMEL blog](https://www.camel-ai.org/blogs/whats-inside-the-best-open-source-general-ai-agent); [eigent-ai GitHub](https://github.com/eigent-ai)

#### AgentVerse (OpenBMB), arXiv 2308.10848
- **Design:** Dynamically adjusts group composition, a "greater-than-the-sum-of-its-parts system." Experiments show groups that outperform a single agent. The authors study emergent social behaviours, both positive and negative — [arXiv 2308.10848](https://arxiv.org/abs/2308.10848). The paper body describes 4 stages: expert recruitment, collaborative decision-making (horizontal/democratic vs vertical/solver-reviewer), action execution, and evaluation. The behaviours it names are volunteer, conformity, and destructive — [arXiv 2308.10848](https://arxiv.org/abs/2308.10848) [unverified-this-session; the abstract page does not list them]
- **Status:** The last paper version is Oct 2023. No evidence of active development was found — [arXiv](https://arxiv.org/abs/2308.10848)

#### OpenHands (formerly OpenDevin; All Hands AI)
- **Design:** Mostly a strong single agent (CodeAct). The **Software Agent SDK** (arXiv 2511.03690) offers delegation as a *tool*: sub-agents are independent conversations that inherit the parent's model config and workspace. The parent blocks while they run in parallel — [arXiv 2511.03690](https://arxiv.org/pdf/2511.03690). The parallel `DelegateTool` caps concurrency and returns one consolidated result — [docs](https://docs.openhands.dev/sdk/guides/agent-delegation). `TaskToolSet` runs sub-agents sequentially and can resume them by task ID — [docs](https://docs.openhands.dev/sdk/guides/task-tool-set.md). One paper says sub-agents are behind `enable_sub_agents` and off by default — [arXiv 2607.20709](https://arxiv.org/pdf/2607.20709)
- **Results:** The **OpenHands Index** (5 categories) lists claude-opus-4-8 on OpenHands v1.18.1 at an average of 71.88 — [HF dataset](https://huggingface.co/datasets/OpenHands/openhands-index). Third-party SWE-bench Verified figures conflict, ranging from about 67% to 77% — [andrew.ooo](https://andrew.ooo/posts/openhands-open-source-ai-software-engineer-review); [codesota](https://codesota.com/agentic/openhands-vs-swe-agent). Earlier, an inference-time scaling approach with a **critic model** reached SOTA on SWE-bench Verified — [All Hands blog](https://www.all-hands.dev/blog/sota-on-swe-bench-verified-with-inference-time-scaling-and-critic-model)
- **Status:** Active.

#### Devin / Cognition
- **"Don't Build Multi-Agents"** (Walden Yan, 12 Jun 2025) makes two principles: (1) share full context, including full agent traces, not just messages; (2) actions carry implicit decisions, so conflicting decisions from parallel agents give bad results. It recommends a single-threaded linear agent with context compression — [Cognition blog](https://cognition.ai/blog/dont-build-multi-agents)
- **"Multi-Agents: What's Actually Working"** (22 Apr 2026) covers what changed:
  - **What works:** multi-agent setups where **writes stay single-threaded** and extra agents add intelligence; a generator-verifier code-review loop (Devin + Devin Review) where the reviewer gets a **clean context that sees only the diff**; a "Smart Friend" cross-frontier escalation (Claude + GPT); and **manager Devins spawning child Devins** coordinated over an internal MCP ("map-reduce-and-manage").
  - **What doesn't:** unstructured swarms negotiating with each other ("mostly a distraction"), and a weak primary model that doesn't know when to escalate.
  - **Early manager-child failures:** managers too prescriptive, children assuming shared state that didn't exist, children not reporting back by default.
  - **Numbers:** Devin Review catches about 2 bugs per PR, about 58% of them severe. Enterprise usage grew about 8x in 6 months.
  - **Source:** [Cognition blog](https://cognition.com/blog/multi-agents-working)

#### Agentless (UIUC), arXiv 2407.01489
- **Design:** No agent loop. A fixed pipeline: hierarchical localization (file, then class/function, then edit location), repair (sample patches), and patch validation with reproduction tests. Scored 27.33% on SWE-bench Lite at **$0.34 per issue**, the best and cheapest among open-source agents at the time. v2 reached 32.00%, and a later update reached 40.7% and 50.8% with Claude 3.5 Sonnet — [arXiv 2407.01489](https://arxiv.org/abs/2407.01489); [v2 HTML](https://arxiv.org/html/2407.01489v2)
- **Status:** A 2024 research artifact. Its ideas, localization and test-based patch selection, were absorbed into mainstream agents. Its scores are outdated relative to 2026 models.

#### Newer 2025–2026 "AI company" projects
- **Paperclip** (paperclipai/paperclip, launched early Mar 2026, reportedly 43k+ stars per one Medium post):
  - **Org model:** an org chart of agents with "a boss, a title, and a job description", reporting lines, permissions, and budgets. Humans and agents share one org chart.
  - **Work:** flows through **tickets/issues** linked to projects, goals, and parent issues, with blocker dependencies, comments, documents, and attachments. A **single assignee plus execution locks** stop two runs from claiming the same task.
  - **Heartbeats:** agents wake on assigned work, follow-up messages, or schedules. A mention alone does not wake an agent.
  - **Budgets:** tracked per company, agent, project, goal, issue, provider, and model, with warning thresholds and hard stops. Enforcement uses recorded spend, so a stop can lag.
  - **Governance:** approval stages, task reviews that gate completion, versioned config with rollback, and pause/resume/terminate controls.
  - **Adapters:** Claude Code, Codex, Cursor, Gemini CLI, OpenCode, and others. Its tagline: "If it can receive a heartbeat, it's hired."
  - **Sources:** [Paperclip README](https://raw.githubusercontent.com/paperclipai/paperclip/master/README.md); [Medium](https://medium.com/neuralnotions/paperclip-ai-open-source-platform-focused-on-turning-ai-agents-into-a-company-de3ed4066edf); [Better Stack guide](https://betterstack.com/community/guides/ai/paperclip-multi-agent/)
- **Atoms (ex-MGX/MetaGPT):** a commercial "virtual company" covering research, payments, and deployment — [KrASIA](https://kr-asia.com/from-metagpt-to-atoms-deepwisdom-leads-chinas-push-into-vibe-coding)
- **Anthropic multi-agent Research system:** an orchestrator-worker design. A lead (Opus 4) spawns parallel subagents (Sonnet 4) and beat single-agent Opus 4 by **90.2%** on an internal research eval. Token usage alone explains **80% of performance variance**. "Multi-agent systems require tasks where the value of the task is high enough to pay for the increased performance" — [Anthropic engineering](https://www.anthropic.com/engineering/multi-agent-research-system). The same post says agents use about 4x the tokens of chat and multi-agent systems about **15x** [unverified-this-session; the 15x figure is confirmed only via secondary sources such as [ByteByteGo](https://blog.bytebytego.com/p/how-anthropic-built-a-multi-agent)]

### Inferences: what's smart, what to steal, what to avoid

| Framework | Smart / steal | Avoid |
|---|---|---|
| MetaGPT | Typed artifacts (PRD, design, API spec, task list) as handoff contracts. Publish-subscribe so each role reads only the message types it needs, which saves tokens. An executable feedback loop. | A fixed waterfall pipeline for every task. Self-reported benchmarks that didn't replicate ([Co-Saving](https://arxiv.org/pdf/2505.21898)). |
| ChatDev | A clarify-before-answer step (communicative dehallucination). A reusable experience store (Co-Learning). A final-say owner on termination (+9.4% in MAST). | Two-agent free-chat phases that burn tokens. Ending without a check against the task objective (a verification step gave +15.6%). |
| CrewAI | Role/goal/backstory as cheap persona config, which fits Marvel personas. Flows (deterministic state machine) wrapping crews (autonomy). Pydantic outputs and guardrails. | An LLM manager doing open-ended routing. Users widely report misrouting and broken delegation. |
| AutoGen/AG2/MAF | Pluggable speaker selection with deterministic routing when possible. | LLM-selected group chat as the default. Building on AutoGen proper, which is in maintenance mode. |
| CAMEL | An inception-style system prompt that pins the role, forbids role flipping, and sets explicit termination tokens. | Open-ended two-agent role-play with no external state. |
| AgentVerse | A recruiter that assembles a team for each task (on-demand launch). A solver-reviewer vertical structure. | Democratic discussion; the paper reports conformity and destructive behaviours. |
| OpenHands | Delegation as a tool. Sub-agents inherit workspace and config. A concurrency cap. Resumable task IDs. A critic model for picking among candidates. | — |
| Cognition/Devin | Single-threaded writes. A reviewer with fresh context that sees only the diff. A manager spawns children, but children must report back and siblings share discoveries. Shared plan/todo files. | Parallel writers. Swarms. Managers that over-prescribe. Children assuming shared state. |
| Agentless | A deterministic pipeline where possible. Reproduction tests as the arbiter. Very low cost. | — (narrow scope) |
| Paperclip | Very close to the target design. Tickets as the source of truth. Single assignee plus execution locks. Heartbeat wake-ups. Per-agent and per-ticket budgets with hard stops. Approval gates. Org chart. | Budget-stop lag. Its cost behaviour has not been independently evaluated. |

- For a Claude Agent SDK company, the evidence supports this shape: an orchestrator persona (e.g. "Nick Fury") that spawns on-demand specialists with typed artifact contracts; one writer per repo or branch at a time; a clean-context reviewer persona (e.g. "Vision"); a ticket board as shared state; and budgets enforced per agent and per ticket.

### Gaps
- MAST per-framework failure rates (Figure 1) and the AG2 intervention numbers were not readable. The appendix was truncated.
- No independent, cost-normalized evaluation of CrewAI, Paperclip, or Atoms was found.
- Microsoft Agent Framework's GA date comes from secondary sources. Its orchestration patterns (sequential, concurrent, handoff, group chat, Magentic) were not verified this session.
- AgentVerse's and CAMEL's detailed mechanisms come from background knowledge of the papers, not a re-fetch.
- No source gave real 2026 activity metrics for Atoms or ChatDev 2.0 adoption.

---

## Q2. Which systems showed measurable gains over a strong single agent, and which analyses document multi-agent failures?

### Takeaway
Gains over a single agent are real mainly for **breadth-heavy, parallelizable, read-only work**, such as Anthropic's research system (+90.2%, at much higher token cost), and for **generator plus independent-verifier loops**. Under **matched compute**, several 2026 studies find multi-agent structure gives little or no gain. MAST shows that most failures come from specification and verification design, not from model capability.

### Cited Findings
- **MAST** ("Why Do Multi-Agent LLM Systems Fail?", Cemri et al., UC Berkeley, NeurIPS 2025):
  - Studied 7 systems: MetaGPT, ChatDev, HyperAgent, AppWorld, AG2, Magentic-One, and OpenManus.
  - Dataset: 1,642 annotated traces. Inter-annotator agreement κ=0.88. An LLM judge (o1) reached 94% accuracy (κ=0.77).
  - Failure rates ranged from 41% to 86.7%.
  - Category FC1, system design: disobey task spec 11.8%, disobey role spec 1.5%, step repetition 15.7%, loss of history 2.8%, unaware of termination 12.4%.
  - Category FC2, inter-agent misalignment: conversation reset 2.2%, fail to ask clarification 6.8%, task derailment 7.4%, information withholding 0.85%, ignored other agent's input 1.9%, reasoning-action mismatch 13.2%.
  - Category FC3, task verification: premature termination 6.2%, no or incomplete verification 8.2%, incorrect verification 9.1%.
  - Conclusions: verifiers are often superficial, and multi-level verification is needed. The paper also cites prior work showing MAS often give minimal gains over single agents or best-of-N.
  - Sources: [arXiv 2503.13657v3](https://arxiv.org/html/2503.13657v3); [NeurIPS poster](https://neurips.cc/virtual/2025/poster/121528)
- **Gain (+90.2%):** Anthropic's multi-agent research system with an Opus 4 lead and Sonnet 4 subagents beat single Opus 4 by 90.2% on an internal eval. Token usage explains 80% of the variance. The approach suits only high-value tasks — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- **Matched-budget null results:**
  - Tran & Kiela (Stanford, Apr 2026): single agents match or beat MAS on multi-hop reasoning at equal thinking-token budgets. MAS become competitive only when single-agent context use is degraded or more compute is spent — [arXiv 2604.02460](https://arxiv.org/abs/2604.02460); [VentureBeat](https://venturebeat.com/orchestration/are-you-paying-an-ai-swarm-tax-why-single-agents-often-beat-complex-systems). Criticism: Sanjeev Arora argued on X that the 10K-token cap fits within a single call, so the test may miss large-scale regimes. This is an opinion, cited via VentureBeat.
  - "Do More Agents Help?": under controlled conditions, at most 1 of 6 MAS beat the matched single-agent anchor — [arXiv 2606.05670](https://arxiv.org/abs/2606.05670)
  - "At Equal Inference Cost, Multi-Agent Structure Does Not Beat a Single Frozen Agent": the difference is within noise — [arXiv 2609.04217](https://arxiv.org/pdf/2609.04217)
- **Cognition:** parallel-writer swarms see little adoption. Gains come from verifier loops and escalation to a stronger model — [Cognition 2026](https://cognition.com/blog/multi-agents-working); [Cognition 2025](https://cognition.ai/blog/dont-build-multi-agents)
- **Agentless:** a non-agent pipeline beat all open-source agents on SWE-bench Lite in 2024, at $0.34 per issue — [arXiv 2407.01489](https://arxiv.org/abs/2407.01489)
- **MetaGPT and AgentVerse** both reported gains over single agents or ChatDev in their own papers. The MetaGPT ordering did not replicate in Co-Saving — [MetaGPT](https://arxiv.org/pdf/2308.00352); [Co-Saving](https://arxiv.org/pdf/2505.21898); [AgentVerse](https://arxiv.org/abs/2308.10848)
- **Practitioner debate:** LangChain argues that domains where all agents need the same context, or with many inter-agent dependencies, are a poor fit for multi-agent setups — [LangChain blog](https://blog.langchain.com/how-and-when-to-build-multi-agent-systems)

### Inferences
- The "company" metaphor should be an **organizing and UI layer** (personas, tickets, an org chart in the TUI), not a reason to put several agents on one task. Spawn a second agent only for: (a) parallel read-only research or exploration, (b) independent review or verification with clean context, or (c) truly separable work streams with separate write scopes.
- The MAST top failure modes map directly to cheap guardrails: step repetition → loop detection; unaware of termination → explicit done-criteria in each ticket; reasoning-action mismatch and weak verification → a separate verifier persona that runs tests.
- Expect 4–15x token multipliers. The TUI should show cost per agent and per ticket.

### Gaps
- No rigorous benchmark compares a "full AI company" (5 or more roles) against a single Claude agent on end-to-end software tasks at matched cost.
- The 15x figure has not been verified against Anthropic's primary text in this session.

---

## Q3. Which structured artifacts between roles proved most valuable?

### Takeaway
Evidence favours **typed, schema-constrained documents** (PRD → design/API spec → task list → tests or reproduction cases) and **diff-only review inputs** over conversational handoff. Separately, a **shared plan/todo file** and a **ticket record** (owner, dependencies, status, done-criteria) are what make multi-agent coordination work in production systems.

### Cited Findings
- MetaGPT credits its lower human revision cost (0.83 vs 2.5) and higher executability over ChatDev to structured SOP outputs (PRD, design, interface specs, task lists) and executable feedback — [MetaGPT paper](https://arxiv.org/pdf/2308.00352)
- ChatDev: natural language works better for design-phase artifacts, code works better for debugging communication. Clarify-before-answer reduced hallucination — [ChatDev](https://arxiv.org/abs/2307.07924)
- MAST: adding a high-level task-objective verification step gave +15.6%. Unclear termination and task specs are leading failure causes — [MAST](https://arxiv.org/html/2503.13657v3)
- Cognition: shared todo/plan files and the same information sources for cooperating agents. The reviewer sees only the diff. Children must report back, and discoveries must reach siblings — [Cognition](https://cognition.com/blog/multi-agents-working)
- Anthropic: the lead gives each subagent an objective, an output format, tool guidance, and task boundaries. Vague delegation caused duplicated work [unverified-this-session] — [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system)
- Paperclip: tickets with goal links, parent issues, blocker dependencies, attached documents, a single assignee, and review gates — [Paperclip README](https://raw.githubusercontent.com/paperclipai/paperclip/master/README.md)
- CrewAI: Pydantic structured outputs and task guardrails — [CrewAI docs](https://docs.crewai.com/introduction)
- Agentless: reproduction tests as the artifact used to choose a patch — [Agentless](https://arxiv.org/abs/2407.01489)

### Inferences
- Recommended artifact set for the Marvel company:
  1. **Ticket**: goal, acceptance criteria, owner, write scope (files/branch), dependencies, budget, status.
  2. **PRD/brief**: written for user-facing features only.
  3. **Design/API spec**: for tasks that touch multiple modules.
  4. **Task brief to the sub-agent**: objective, output schema, tools, boundaries, done-criteria.
  5. **Diff plus test results**: handed to the reviewer.
  6. **Report-back**: a structured summary with discoveries, broadcast to sibling tickets.

  Validate each artifact against a JSON/Pydantic-style schema before it is passed on.
- Skip PRD/design documents for small tasks, because waterfall overhead hurts. MetaGPT's fixed pipeline is the cautionary example.

### Gaps
- No ablation found that isolates *which* artifact (PRD vs design doc vs task list) adds the most value. MetaGPT's ablations cover roles and executable feedback, not individual documents [unverified-this-session].
