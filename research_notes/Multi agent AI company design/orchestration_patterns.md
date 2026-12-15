# Coordination and Orchestration Patterns for Multi-Agent LLM Systems (for an AI company of Claude agents)

Research date: 2026-12-16. Sources are primary where possible (Anthropic, Cognition, LangChain, Google Research, OpenAI docs, A2A spec, arXiv).

## 1. Which coordination patterns work, and when?

### Takeaway
The evidence points the same way across sources: use a central orchestrator (lead) that hands out **read-heavy, parallel, independent** work to workers with clean contexts. Keep **write-heavy, tightly coupled** work (most coding) in one thread, or split it so each agent owns separate files, with a shared task board using claims or locks plus a strong automated verifier (tests/CI). Flat peer chat and unguided debate test worst. Independent agents with no checker multiply errors the most.

### Cited Findings

**Workflows vs agents, and the base patterns (Anthropic, Dec 19, 2024)**
- Anthropic defines workflows as "systems where LLMs and tools are orchestrated through predefined code paths". In agents, the LLM directs its own process and tool use. It advises finding "the simplest solution possible, and only increasing complexity when needed." — [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- Named patterns: prompt chaining (with programmatic checks between steps), routing, parallelization (sectioning or voting), orchestrator-workers (a central LLM splits the task when subtasks can't be predicted in advance), and evaluator-optimizer (a generate/critique loop, best when evaluation criteria are clear). — [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- Agents should check "ground truth" from the environment at each step, "pause for human feedback at checkpoints or when encountering blockers", and have stopping conditions such as a maximum iteration count. Test them in sandboxes. Three principles: keep the design simple, make planning visible, and design the agent-computer interface (tools and docs) carefully. Frameworks can hide prompts, so understand the underlying code. — [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)

**Orchestrator-worker / hierarchical (Anthropic Research system)**
- A lead agent (Opus 4) plans and spawns parallel subagents (Sonnet 4), each with its own context. The lead saves its plan to Memory because context beyond 200K tokens is truncated. A separate CitationAgent attributes sources at the end. — [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- It beat single-agent Opus 4 by 90.2% on an internal research eval. On BrowseComp, token usage alone explained 80% of the variance, and tokens, tool calls and model choice together explained 95%. "Multi-agent systems work mainly because they help spend enough tokens to solve the problem." — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Cost: agents use about 4x the tokens of chat, and multi-agent systems about 15x. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Effort-scaling rules written into prompts: simple fact-finding gets 1 agent with 3-10 tool calls; comparisons get 2-4 subagents with 10-15 calls each; complex research gets more than 10 subagents with divided responsibilities. Running 3-5 subagents in parallel, each making 3+ parallel tool calls, cut research time by up to 90%. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Delegation must spell out the objective, output format, tool/source guidance and task boundaries. Vague delegation caused duplicated work. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Anthropic says multi-agent is a poor fit for domains needing shared context or with many dependencies between agents, and for "most coding tasks". It adds that LLM agents are "not yet strong at real-time coordination and delegation". The synchronous lead is a bottleneck because it can't steer running subagents. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Subagents should return "a condensed, distilled summary of its work (often 1,000-2,000 tokens)" from a clean context. Multi-agent pays off most where "parallel exploration pays dividends". — [Anthropic: Effective context engineering (Sep 29, 2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

**The counter-argument: single-threaded agents (Cognition, Jun 12, 2025)**
- Principle 1: "Share context, and share full agent traces, not just individual messages." Principle 2: "Actions carry implicit decisions, and conflicting decisions carry bad results." — [Cognition: Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents)
- Flappy Bird example: two parallel subagents built a Super-Mario-style background and a mismatched bird, which a final agent then had to reconcile. Sharing context still left them with conflicting visual styles. — [Cognition](https://cognition.com/blog/dont-build-multi-agents)
- Recommendation: a single-threaded linear agent, plus a dedicated context-compression model for long tasks. Narrow read-only subagents (like Claude Code's question-answering subagent, "not writing any code") are acceptable. — [Cognition](https://cognition.com/blog/dont-build-multi-agents)

**Synthesis of the debate (LangChain, Jun 16, 2025)**
- Both camps agree that context engineering is the core problem and that **read tasks parallelize well while write tasks are risky**. Anthropic's system parallelizes research but has a single agent write the final report. — [LangChain: How and when to build multi-agent systems](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems)
- The post calls for durable execution (resume from failure, not restart), production tracing, and small evals (about 20 examples) with LLM-as-judge plus human review. — [LangChain](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems)

**Supervisor vs swarm / handoffs (LangChain benchmark, Jun 2025)**
- On Tau-bench with distractor domains, swarm (peer handoffs) slightly beat supervisor. LangChain traced the supervisor's deficit to a "telephone" translation step, because sub-agents could not reply to the user directly. Removing handoff messages and adding message forwarding improved the supervisor by nearly 50%. A single agent degraded and used more tokens as distractor domains were added. — [LangChain: Benchmarking multi-agent architectures](https://www.langchain.com/blog/benchmarking-multi-agent-architectures)

**Handoffs (OpenAI Agents SDK)**
- Handoffs are exposed to the model as tools (e.g. `transfer_to_refund_agent`). By default the receiving agent sees the full prior conversation. An `input_filter` can trim it, and an opt-in `nest_handoff_history` compacts it into a summary. The docs warn that this "does not redact sensitive data". — [OpenAI Agents SDK: Handoffs](https://openai.github.io/openai-agents-python/handoffs/)
- With `Agent.as_tool()`, the caller keeps control and the specialist gets structured input. A handoff transfers the whole conversation. Input guardrails run only on the first agent unless `run_handoff_input_guardrails=True` is set. Authorization checks belong in `on_handoff`. — [OpenAI Agents SDK: Handoffs](https://openai.github.io/openai-agents-python/handoffs/)

**Task board with claims/locks, no orchestrator (Anthropic C compiler, Feb 5, 2026)**
- 16 parallel Claude Opus 4.6 agents ran nearly 2,000 Claude Code sessions over about 2 weeks for just under $20,000. They produced a roughly 100K-line Rust C compiler that builds Linux 6.9 on x86/ARM/RISC-V. — [Anthropic: Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler)
- Coordination worked like this. Each agent claims a task by writing a lock file to `current_tasks/`. Git sync forces a loser to pick another task. Agents pull, merge, push and release the lock, resolving frequent merge conflicts themselves. "I don't use an orchestration agent." — [Anthropic C compiler](https://www.anthropic.com/engineering/building-c-compiler)
- Specialized standing roles ran alongside the feature workers: deduplication, performance, code-output quality, a Rust-design critic, and docs. — [Anthropic C compiler](https://www.anthropic.com/engineering/building-c-compiler)
- A third-party explainer notes that lock files don't stop *convergent* work, so agents can still duplicate effort on the same underlying problem. — [Claude C compiler explainer (secondary)](https://claude-code-c-compiler-explainer.netlify.app)

**Productized lead + shared task list + mailbox (Claude Code agent teams, experimental)**
- Components: a team lead, teammates (separate sessions with their own context), a shared task list (pending, in progress, completed, with dependencies; blocked tasks can't be self-claimed), and a mailbox for direct messages. "Task claiming uses file locking to prevent race conditions." — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- Guidance: "Start with 3-5 teammates for most workflows", with 5-6 tasks per teammate. "Three focused teammates often outperform five scattered ones." Token cost scales linearly. "Two teammates editing the same file leads to overwrites", so each teammate should own different files. Start with research and review before parallel implementation. — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- For sequential tasks, same-file edits or many dependencies, a single session or subagents are more effective. — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- Adversarial "competing hypotheses" debugging, where teammates try to disprove each other, is recommended to counter anchoring. Parallel review uses distinct lenses (security, performance, test coverage). — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)

**Quantitative scaling evidence (Google Research/MIT, Jan 28, 2026)**
- The study covered 180 configurations: five architectures (single, independent, centralized, decentralized, hybrid), four benchmarks, and three model families (GPT, Gemini, Claude). Centralized coordination gave +80.9% on Finance-Agent, a parallelizable task. **Every** multi-agent variant degraded sequential planning (PlanCraft) by 39-70%. — [Google Research blog](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)
- Errors were amplified 17.2x by independent agents and 4.4x by centralized ones; the orchestrator acts as a validation bottleneck. A predictive model chose the best architecture for 87% of unseen configurations, using task properties such as decomposability and tool count. Coordination overhead grows as tool count rises. — [Google Research blog](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/); [arXiv 2512.08296](https://arxiv.org/abs/2512.08296)
- Version caveat: the Google blog says 80.9% and the arXiv v2 abstract says 80.8%. — [arXiv 2512.08296v2](https://arxiv.org/html/2512.08296v2)

**Debate / critique**
- "Talk Isn't Always Cheap" finds that debate can *lower* group accuracy, especially with heterogeneous agents. It points to sycophancy and social conformity as causes. — [arXiv 2509.05396](https://arxiv.org/abs/2509.05396)
- Sycophancy collapses debates into premature consensus, and accuracy falls below single-agent baselines. — [arXiv 2509.23055 (Peacemaker or Troublemaker)](https://arxiv.org/abs/2509.23055v1)
- In homogeneous debate among small open-weight models, conformity pushed accuracy below baselines while inflating consensus to 90.1%. Isolated self-correction beat unguided debate. — [arXiv 2605.00914 (The Cost of Consensus)](https://arxiv.org/pdf/2605.00914)

**Interop protocols (A2A and MCP)**
- A2A is an open standard for agents to discover capabilities (via a signed, cacheable JSON Agent Card) and manage tasks "without needing access to each other's internal state, memory, or tools". Task states are submitted, working, input-required and auth-required (both interrupted states), and the terminal states completed, failed, canceled and rejected. Results go in Artifacts; "Messages SHOULD NOT be used to deliver task outputs." It supports streaming and webhook push, with JSON-RPC, gRPC and REST bindings. The latest version is 1.0.0, and a banner says "A2A joins the Agentic AI Foundation". — [A2A Specification](https://a2a-protocol.org/latest/specification/)

### Inferences
- **Recommended default for a software-building AI company:** a hierarchical lead/PM orchestrator. It owns the plan, stored in durable memory or files, not only in context. It runs a **task board** with explicit claims or leases, dependencies and per-task file ownership. Workers run in clean contexts and return condensed structured results.
- Parallelize the read-heavy roles freely: research, code exploration, security review, QA test design, and multi-lens review. Serialize or split writes by file/module ownership, with one integrator (as Anthropic does with a single writer for the final report).
- A2A's task lifecycle (with the input-required, auth-required and rejected states) is a useful ready-made state machine for internal task tickets. Its Message vs Artifact split maps well onto the difference between chatter and deliverables.
- Prefer agents-as-tools (the caller keeps control) over full handoffs for internal specialists. Full handoffs suit user-facing routing, and per LangChain they avoid the telephone effect there.
- Use debate only in structured form, with heterogeneous evidence and an adversarial mandate (competing hypotheses) plus a ground-truth check. Never treat consensus as evidence.

### Gaps
- No controlled study found that directly compares a kanban/lease task board with an orchestrator on software tasks. The evidence is case studies (C compiler, Claude Code docs).
- Pure blackboard and pub-sub message-bus architectures for LLM agents: no high-quality 2025-2026 empirical source was retrieved in this pass.
- A2A Appendix B (relationship to MCP) was not reached in the fetched portion. The common framing (MCP for agent-to-tool, A2A for agent-to-agent) is not verified here from the spec text.

## 2. What are the documented failure modes (MAST and others)?

### Takeaway
MAST (1,642 traces across 7 frameworks) shows most failures come from system design and verification, not raw model ability. The biggest single buckets are step repetition (loops), reasoning-action mismatch, unawareness of termination conditions, and disobeying the task spec. Verification failures (none, incomplete or incorrect) together make up about 23.5%.

### Cited Findings
- MAST has 14 failure modes in 3 categories, built from 150 traces and validated on 1,600+ (MAST-Data) with inter-annotator kappa = 0.88. It covers 7 frameworks and models including GPT-4, Claude 3, Qwen2.5 and CodeLlama, and ships with an LLM-as-judge annotator. — [arXiv 2503.13657](https://arxiv.org/abs/2503.13657)
- Prevalence across the 1,642 traces — [MAST full text](https://arxiv.org/html/2503.13657v3):
  - FC1 System design: FM-1.1 Disobey task spec 11.8%; FM-1.2 Disobey role spec 1.5% (role drift); FM-1.3 Step repetition 15.7% (loops); FM-1.4 Loss of conversation history 2.8%; FM-1.5 Unaware of termination conditions 12.4%.
  - FC2 Inter-agent misalignment: FM-2.1 Conversation reset 2.2%; FM-2.2 Fail to ask for clarification 6.8%; FM-2.3 Task derailment 7.4%; FM-2.4 Information withholding 0.85%; FM-2.5 Ignored other agent's input 1.9%; FM-2.6 Reasoning-action mismatch 13.2%.
  - FC3 Task verification: FM-3.1 Premature termination 6.2%; FM-3.2 No/incomplete verification 8.2%; FM-3.3 Incorrect verification 9.1%.
- Frameworks studied: MetaGPT (SOP assembly line), ChatDev (hierarchical company simulation), HyperAgent, AppWorld (star), AG2/AutoGen, Magentic-One (star), and OpenManus. — [MAST full text](https://arxiv.org/html/2503.13657v3)
- "many existing verifiers perform only superficial checks, despite being prompted to perform thorough verification". The authors cite high-reliability-organization research: "even organizations of sophisticated individuals can fail catastrophically". — [MAST full text](https://arxiv.org/html/2503.13657v3)
- Early failures in the Anthropic research system: spawning 50 subagents for simple queries, endlessly searching for nonexistent sources, subagents distracting each other with excessive updates (chatter), and duplicated work. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Source-selection bias: early agents preferred SEO content farms. Humans caught this, not the evals. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- C compiler failures: new features broke old ones; all 16 agents got stuck on the same monolithic bug (the Linux kernel build); verbose test output polluted context; and agents were "time blind", spending hours on test runs. Passing tests can falsely suggest the work is done. — [Anthropic C compiler](https://www.anthropic.com/engineering/building-c-compiler)
- Lost context and conflicting implicit decisions in parallel writers (the Flappy Bird case). — [Cognition](https://cognition.com/blog/dont-build-multi-agents)
- The supervisor "telephone game" loses fidelity when a supervisor paraphrases sub-agent output. — [LangChain benchmark](https://www.langchain.com/blog/benchmarking-multi-agent-architectures)
- Echo chambers and rubber-stamping: sycophancy and conformity in debate produce premature consensus and lower accuracy (consensus inflated to 90.1% while accuracy dropped). — [arXiv 2509.23055](https://arxiv.org/abs/2509.23055v1); [arXiv 2605.00914](https://arxiv.org/pdf/2605.00914)
- Error amplification: unchecked independent agents amplify errors 17.2x. — [Google Research](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)
- Cost blowups: multi-agent runs use about 15x chat tokens; the C compiler run cost about $20K. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system); [Anthropic C compiler](https://www.anthropic.com/engineering/building-c-compiler)
- Operational issues in Claude Code agent teams: task status can lag and block dependents; the lead may stop early, believing the work is finished; teammates stop on errors instead of recovering; the lead may start implementing instead of waiting; and same-file edits overwrite each other. — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- Errors compound in long-running stateful agents. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- For a software company, the most dangerous MAST classes are FC3 (verification) and FM-1.3/1.5 (loops and missing termination). Rubber-stamp LLM reviewers are the textbook instance of FM-3.2/3.3.
- Role drift (FM-1.2, 1.5%) is rarer than task-spec violations (11.8%). Investing in precise task specs and acceptance criteria likely pays more than elaborate persona prompts.

### Gaps
- MAST category-level totals are not stated in the text fetched. The per-mode percentages above sum to about 99.6%, consistent with a share of failures.
- No quantified source was found for "conflicting edits" rates in multi-agent coding beyond the qualitative reports.

## 3. Which mitigations are proven?

### Takeaway
The mitigations with real evidence behind them are: a top-level objective verification step (+15.6% in MAST's ChatDev study); better role and task specifications (+9.4%); executable, near-perfect verifiers (tests/CI) rather than LLM opinion; explicit effort and turn budgets; condensed structured handoffs; durable checkpoints; and quality gates enforced by hooks.

### Cited Findings
- In ChatDev, adding a high-level task-objective verification step gave +15.6% task success, the largest gain. Improved role specs (or a "CEO has final say" workflow change; the paper is inconsistent on which) gave +9.4%. Overall completion stayed low, so these are not full fixes. — [MAST full text](https://arxiv.org/html/2503.13657v3)
- "Write extremely high-quality tests". The verifier must be near-perfect or agents "solve the wrong problem". CI plus stricter enforcement stopped regressions. Using GCC as a known-good oracle split a monolithic task so agents could work in parallel. Minimal test output with grep-able error tags avoids context pollution, and a `--fast` sampling mode counters time blindness. — [Anthropic C compiler](https://www.anthropic.com/engineering/building-c-compiler)
- Explicit effort-scaling rules in the lead's prompt stopped the over-spawning seen earlier (50 subagents). Clear task boundaries reduce duplication. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- A tool-testing agent that rewrote flawed MCP tool descriptions cut task completion time by 40%. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Recovery and deployment practices: resume from checkpoints with retry logic, full production tracing, and rainbow deployments that don't break running agents. End-state evaluation beats per-turn judging. A single LLM judge call scoring 0.0-1.0 plus pass/fail aligned best with humans. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Stopping conditions (max iterations) and environment ground truth at each step. — [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- Context management: compaction, structured notes (NOTES.md or to-do files), just-in-time retrieval, and subagent summaries of 1-2K tokens. — [Anthropic context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Hook-based gates in Claude Code: `TaskCompleted` (exit code 2 blocks completion and sends feedback), `TaskCreated` (can block creation), and `TeammateIdle` (keeps a teammate working). Blocked tasks with dependencies can't be self-claimed. File-locked claiming. Plan-mode teammates submit a plan for approval before implementing. — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- Typed handoff inputs (`input_type`), authorization in `on_handoff`, history filters, and guardrails on each handoff destination. — [OpenAI Agents SDK: Handoffs](https://openai.github.io/openai-agents-python/handoffs/)
- The supervisor's "telephone" loss was fixed by forwarding worker messages verbatim instead of paraphrasing (nearly +50%). — [LangChain benchmark](https://www.langchain.com/blog/benchmarking-multi-agent-architectures)
- A centralized orchestrator acting as a validation checkpoint cuts error amplification from 17.2x to 4.4x. — [Google Research](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)
- Isolated self-correction outperformed unguided homogeneous debate. — [arXiv 2605.00914](https://arxiv.org/pdf/2605.00914)

### Inferences
- **Reviews:** gate merges on executable checks (tests, type-check, lint, SAST, reproduction scripts) and on reviewer outputs with a required structured schema (findings with file:line evidence, or an explicit "no findings" with what was checked). Give reviewers independent context and a distinct lens rather than the author's transcript, so they don't inherit its framing.
- **Loop breakers:** per-task turn, tool-call and token budgets. Repeated-action detection (FM-1.3). Explicit acceptance criteria as termination conditions (FM-1.5). Leases on claimed tasks that expire, so stuck agents release work.
- **Cost:** decide the number of agents by task type, with defaults of 1 agent for simple, 2-4 for comparisons and 3-5 teammates for team work. Only scale up when the work is breadth-first.

### Gaps
- Few rigorous measurements of LLM-reviewer accuracy were found in this pass (e.g., false-approval rate of AI code reviewers).
- No primary source was found quantifying the benefit of turn caps or loop detectors specifically. They are standard practice, but the evidence is indirect (MAST FM-1.3/1.5 prevalence).

## 4. How do you keep humans in control without making them a bottleneck?

### Takeaway
The pattern in the sources is asynchronous, risk-tiered human checkpoints. Pre-approve routine actions, route only high-risk actions and blockers to people, keep full traces for audit, and make every agent interruptible. Tooling supports this (hooks, plan approval, A2A's input-required/auth-required states, a stop control on each teammate), but published evidence on human-bottleneck tradeoffs is thin.

### Cited Findings
- Agents should "pause for human feedback at checkpoints or when encountering blockers", with stopping conditions "to maintain control" and sandboxed testing. — [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- Claude Code agent teams: teammate permission prompts bubble up to the lead, which creates friction. The docs recommend pre-approving common operations in permission settings. Humans can message or stop any teammate directly (press `x` to stop, Escape to interrupt). "Letting a team run unattended for too long increases the risk of wasted effort." — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- Security controls: a message from another agent "can't answer a permission prompt on your behalf". In auto mode, approval claims relayed between agents are treated as untrusted, and inter-agent messages are screened by a classifier. Caveat: plan approvals for spawned teammates are auto-approved by default unless the mode is changed, and teammates inherit the lead's permission mode, including bypass. — [Claude Code docs: Agent teams](https://code.claude.com/docs/en/agent-teams)
- A2A builds pausing for humans into the protocol through the `input-required` and `auth-required` interrupted states, plus `canceled`/`rejected`. Push notifications allow asynchronous approval flows. — [A2A Specification](https://a2a-protocol.org/latest/specification/)
- Anthropic debugs with full production tracing and monitoring of decision patterns, without reading individual conversation contents. — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Autonomous output still needs human verification, because passing tests can wrongly suggest the job is done. — [Anthropic C compiler](https://www.anthropic.com/engineering/building-c-compiler)
- Human testers caught failures that automated evals missed (content-farm bias). — [Anthropic multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- OpenAI published "Practices for Governing Agentic AI Systems" (Dec 14, 2023), "an initial set of practices for keeping agents' operations safe and accountable". The detailed practices (approval, monitoring, attributability, interruptibility) are in the PDF, which was not retrieved. — [OpenAI](https://openai.com/index/practices-for-governing-agentic-ai-systems/)

### Inferences
- **Approval queue design:** tier actions by reversibility and blast radius. Auto-allow reads, sandbox edits and branch pushes. Require a hook or verifier gate for merges to main. Require human approval for production deploys, secrets or permission changes, spending above a budget, external communications, and deleting data. Batch approvals into an async queue (A2A-style `input-required` tickets) so agents keep working on other tasks while they wait.
- **Kill switches:** a global pause flag that agents check between tool calls, per-agent stop, per-task cancel, and hard token/$ budgets per task and per day.
- **Audit:** append-only logs of task-board transitions, claims, tool calls, approvals (who/what/when) and artifacts. Use traces, not chat transcripts, as the system of record.
- Never let one agent's claim of approval stand in for a human's approval. Don't let spawned agents inherit bypass-level permissions by default.

### Gaps
- No empirical study was found measuring the human-bottleneck tradeoff (approval latency vs error rate) in multi-agent software teams.
- The OpenAI governance paper's specific recommendations, and any 2026 Anthropic guidance on agent autonomy oversight, were not retrieved in this pass (tool-call budget).
