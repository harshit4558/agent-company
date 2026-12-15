# Token and Cost Control for a Multi-Agent Claude Company (Agent SDK, on-demand agents)

Research date: 2026-12-16. All prices were checked against official Anthropic docs on that date, not taken from memory. The prices in the worked arithmetic (the "Inferences" bullets) come from the cited pricing table. The token sizes in those examples (context sizes, requests per run) are assumptions, labeled as such.

---

## 1. Current Claude model pricing and how prompt caching works

### Takeaway
On current models, a cache read costs very little: $0.20/MTok on Opus 5.5 and $0.10/MTok on Sonnet 5.5 (0.05x of input), and $0.01/MTok on Haiku 5.5 for prompts up to 100k tokens. A cache *miss* costs far more, because the whole prefix is re-written at 1.25x (5-minute TTL) or 2x (1-hour TTL) the input price. Writes use the full context size, and reads are paid on every request. So cost depends on context size, times the number of requests, times how often the cache misses.

### Cited Findings
**Per-model prices (USD per million tokens; columns are base input / 5m cache write / 1h cache write / cache hit / output)** — [Anthropic Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)
- Claude Fable 5.2: $8 / $10 / $16 / $0.20 / $40. Mythos 5.2 is the same but has limited availability.
- Claude Fable 5.1: $10 / $12.50 / $20 / $0.25 / $50.
- Claude Opus 5.5: $4 / $5 / $8 / $0.20 / $20.
- Claude Opus 5, 4.8, 4.7, 4.6, 4.5: $5 / $6.25 / $10 / $0.50 / $25.
- Claude Sonnet 5.5: $2 / $2.50 / $4 / $0.10 / $10.
- Claude Sonnet 5: $2 / $2.50 / $4 / $0.20 / $10. This was announced as introductory pricing and is now the standard price. The planned increase to $3/$15 on 2026-09-01 "will not occur".
- Claude Sonnet 4.6: $3 / $3.75 / $6 / $0.30 / $15.
- Claude Haiku 5.5, prompts up to 100k tokens: $0.10 / $0.125 / $0.20 / $0.01 / $0.50.
- Claude Haiku 5.5, prompts over 100k tokens: $0.50 / $0.625 / $1 / $0.05 / $2.50. Each request is priced on its own total prompt length, cache reads included.
- Claude Haiku 4.5: $1 / $1.25 / $2 / $0.10 / $5.

**Caching multipliers** — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)
- A 5-minute cache write costs 1.25x the base input price. A 1-hour write costs 2x.
- A cache hit costs 0.1x on most models, 0.05x on Opus 5.5 and Sonnet 5.5, and 0.025x on Fable/Mythos 5.1 and 5.2.
- Break-even: a 5-minute write pays off after one read, and a 1-hour write after two reads.
- The caching multipliers stack with the Batch discount and with data residency pricing.

**Other price modifiers** — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)
- The Batch API gives 50% off both input and output. Examples: Opus 5.5 batch is $2/$10, Sonnet 5.5 is $1/$5, Haiku 5.5 (100k tokens or less) is $0.05/$0.25.
- Fast mode costs about 2x the standard rate. Opus 5.5 fast is $8 in / $40 out. Fast mode is not available with Batch.
- US-only inference (`inference_geo: "us"`) applies a 1.1x multiplier.
- Claude 4.6+ models, except Haiku 5.5, get the full 1M context window at standard per-token pricing.
- Claude 4.7+ models use a newer tokenizer that produces about 30% more tokens for the same text.

**Tool overhead** — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)
- Every request with tools carries a tool-use system prompt. This is 286 tokens on Opus 5.5, Sonnet 5.5 and Haiku 5.5.
- The bash tool adds 325 tokens and the text editor tool adds 974 tokens (Claude 4.7+).
- Web search costs $10 per 1,000 searches, plus the result tokens, which "count as input tokens ... in later conversation turns".
- Web fetch has no extra fee beyond tokens. Examples: about 2,500 tokens for an average page, and about 125,000 tokens for a research paper PDF. Use `max_content_tokens` to cap it.

**Managed Agents** — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)
- Billed as tokens plus $0.08 per session-hour, counted only while the status is `running`.
- The Batch discount does not apply.

**How caching works** — [Prompt caching docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- *Prefix order:* the cache covers the prefix in the order `tools` → `system` → `messages`, up to the block marked with `cache_control`.
- *Invalidation:* a change at any level invalidates that level and everything after it. Changing tool definitions invalidates the entire cache.
- *Default TTL:* 5 minutes, refreshed at no cost on each hit. The lifetime is measured from the *start* of the request. If a response takes 4 minutes to stream, the next request has about 1 minute left to hit the cache.
- *Breakpoints:*
  - You can set up to 4 breakpoints.
  - Writes happen only at breakpoints.
  - On reads, the system walks back at most 20 blocks to find a prior write. If a conversation adds 20 or more blocks past the last write, the cache misses unless a second breakpoint is placed earlier.
  - A breakpoint on content that changes every request (for example a timestamp) means "you pay for a fresh cache write on every request and never get a read".
- *Automatic caching:* one top-level `cache_control` field moves the breakpoint forward as the conversation grows.
- *Minimum cacheable length:* 512 tokens on Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable 5.x. 1,024 tokens on Sonnet 5, Sonnet 4.6 and Opus 4.8. 4,096 tokens on Haiku 4.5 and Opus 4.5/4.6. Shorter prefixes are silently not cached.
- *Isolation:* caches are isolated per organization and, on the Claude API, per **workspace**.
- *Other invalidators:* changing the thinking or effort settings, or switching speed (fast/standard), can invalidate the cache.
- *Safe mid-conversation changes:* on Opus 5.5, Sonnet 5.5, Haiku 5.5 and others, you can add a `role: "system"` message mid-conversation without invalidating the cache. With a beta header, you can also add tools with `tool_addition` blocks without breaking the cache.

**Agent SDK caching** — [Agent SDK cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)
- The SDK caches prompts automatically.
- With an API key, your own turns default to a **5-minute TTL**. If many short sessions share the same system prompt and gaps exceed 5 minutes, "each new session pays full input price".
- `ENABLE_PROMPT_CACHING_1H` switches to a 1h TTL. `CLAUDE_CODE_PROMPT_CACHE_TTL` and `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL` set the main conversation and subagent TTLs separately.
- On a subscription, within the included usage, your own turns get a 1h TTL automatically.

### Inferences
- **Cache read cost per request = context size × read price.**
  - Example: a 150k-token context on Opus 5.5 costs 150,000 × $0.20/M = **$0.03 per request** in cache reads.
  - An agent "wake" usually involves several requests (one per tool call). Ten tool calls means about $0.30 just to re-read the context.
  - On Opus 4.5–4.8 or Opus 5, reads cost $0.50/M, so the same wake costs about $0.75. On Sonnet 4.6 ($0.30/M) it costs about $0.45.
- **A cache miss re-writes the whole prefix.**
  - At 150k tokens on Opus 5.5, a miss costs 150,000 × $5/M = **$0.75** (5m TTL) or **$1.20** (1h TTL), for one request.
  - An always-on agent that wakes more than 5 minutes apart on a 5m TTL pays this every wake. That is 25x the cost of a hit on Opus 5.5 ($0.75 vs $0.03).
- **Growing context makes total reads grow with the square of the turn count.**
  - If context grows by g tokens per request over N requests, total cache reads ≈ g·N²/2.
  - Example: 100 requests that each add 2k tokens give about 10M read tokens. That is $2 on Opus 5.5, or $5 on Opus 4.x.
- **Keep the stable prefix (tools + system + role brief) byte-identical across all agents of the same role, and run them in one workspace.** They then share cache entries, because caches are isolated per workspace.

### Gaps
- The subscription-plan "cost" of cache reads (how plan limits weigh cached tokens) is not published. The docs only say long sessions "re-read that history at the cached token rate" ([Claude Code costs](https://code.claude.com/docs/en/costs)).

---

## 2. Why long-running sessions get expensive, and fresh runs vs resuming

### Takeaway
Every request resends the full conversation. Cost per request therefore grows with context size, and idle agents still pay on every wake, check-in or scheduled tick. On-demand fresh runs with a compact brief keep context small and bounded. Resuming a long session pays to re-read (or, after the TTL expires, re-write) all of its accumulated history.

### Cited Findings
- **How Anthropic explains it:** "Claude Code sends your full conversation with every request, and each time Claude uses tools it sends another request carrying that batch of tool results ... a one-line question in a session that has been open all day still draws usage for the whole conversation." — [Claude Code: Manage costs](https://code.claude.com/docs/en/costs)
- **Named reasons usage climbs in long sessions** — [Claude Code costs](https://code.claude.com/docs/en/costs):
  - cache misses after breaks longer than the TTL ("reprocesses your full context")
  - scheduled tasks firing while idle ("sending your full context each time")
  - background command check-ins
  - cross-session messages delivered as new turns
  - goal check-ins
  - subagents
  - active teammates ("keeps consuming tokens until it exits")
  - compaction itself ("compacting a large context is itself a large request")
  - In contrast, "`/clear` costs nothing."
- **Background tokens:** session recap and idle compaction can use tokens while idle. Prompt suggestions send an extra request, mostly cache reads, after each response. — [Claude Code costs](https://code.claude.com/docs/en/costs)
- **Agent teams:** they use "approximately 7x more tokens than standard sessions when teammates run in plan mode". Token usage is "roughly proportional to team size". Anthropic's advice: shut teammates down when they are done, and use Sonnet for teammates. — [Claude Code costs](https://code.claude.com/docs/en/costs)
- **The context window never resets within a session:** "It does not reset between turns within a session. Everything accumulates: the system prompt, tool definitions, conversation history, tool inputs, and tool outputs." — [Agent SDK: agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- **Resuming restores everything:** "When you resume, the full context from previous turns is restored." — [Agent SDK: agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- **Cost reporting on resume:** a resumed call's `total_cost_usd` includes the session's earlier spend. `max_budget_usd` counts only the call's own spend. — [Agent SDK cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)
- **Reference spend:** enterprise Claude Code use averages about $13 per developer per active day and $150–250 per developer per month. 90% of users stay under $30 per active day. — [Claude Code costs](https://code.claude.com/docs/en/costs)

### Inferences
These are worked examples using Opus 5.5 list prices. The token sizes are assumptions.
- **Resumed long session.** Assume 150k context, 10 requests per wake, and a gap since the last wake longer than the TTL.
  - First request misses and re-writes the cache: $0.75.
  - The other 9 requests read about 150k each: 9 × $0.03 = $0.27.
  - Total ≈ **$1.02 per wake** before output and new-token writes.
  - 12 agents waking hourly: 12 × 24 × $1.02 ≈ **$294/day**.
  - On Opus 4.x prices ($6.25 write, $0.50 read): about $0.94 + $0.68 ≈ $1.61 per wake, or about **$465/day**.
  - This matches the user's symptom of high cached-token spend.
- **Fresh on-demand run.** Assume a 20k fixed prefix (tools + system + brief), growing to about 40k over 10 requests.
  - Writes: about 40k × $5/M ≈ $0.20.
  - Reads: about 10 × 30k average × $0.20/M ≈ $0.06.
  - Total ≈ **$0.26 per run** before output. That is about 4x cheaper than the resumed wake, and the bound does not grow over time.
  - If the 20k shared prefix is identical across agents of a role and runs fall within its TTL, the prefix write is mostly a cache hit.
- **Rule of thumb:** resume only when the accumulated context is *small* and the wake falls *within the TTL*. Otherwise, start fresh with a brief of a few thousand tokens plus pointers to files or artifacts.
- **Avoid "idle agents".** Under Anthropic's pricing an idle agent costs nothing only if it is not running anything: no loops, check-ins or recaps. An event-driven launcher (spawn on demand, exit on completion) removes every background-token source listed above.

### Gaps
- The token size of the Agent SDK / Claude Code default system prompt plus built-in tool definitions is not published. The 20k figure above is an assumption. Measure it from `usage` on a trivial query, or with the token counting endpoint.

---

## 3. Cost-control techniques

### Takeaway
The biggest levers, roughly in order:
1. don't keep agents alive
2. route each task to the cheapest adequate model and effort level
3. keep the context small (subagent isolation, trimmed tool output, small system prompt and CLAUDE.md, deferred tools)
4. keep the prefix cache-stable
5. enforce hard caps (`max_turns`, `max_budget_usd`, spawn depth and concurrency limits, workspace spend limits)
6. use Batch for anything asynchronous

### Cited Findings
**Model tiering and effort**
- Anthropic's suggested approach: "Start with Claude Opus 5.5 for most workloads. Then, try a lower effort level, Claude Sonnet 5.5, or Claude Haiku 5.5, and compare cost per completed task." — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)
- Each `AgentDefinition` accepts its own `model` (`'haiku'`, `'sonnet'`, `'opus'`, `'fable'`, `'inherit'`, or a full model ID) and its own `effort` (`low` through `max`). — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- "Lower effort levels use fewer tokens per turn and reduce cost." Use `low` for file lookups and directory listings. — [Agent SDK agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Thinking tokens are billed as output. The default budget "can be tens of thousands of tokens per request". Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable always think, so lower `effort` instead of turning thinking off. — [Claude Code costs](https://code.claude.com/docs/en/costs)
- Relative prices: Haiku 5.5 (100k tokens or less) costs 1/40 of Opus 5.5 on input ($0.10 vs $4) and on output ($0.50 vs $20). Sonnet 5.5 costs half of Opus 5.5. — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)

**Context isolation through subagents**
- "Intermediate tool calls and results stay inside the subagent; only its final message returns to the parent." — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- A non-fork subagent starts fresh. It does *not* get the parent's history or system prompt. "The only content you pass from parent to subagent is the Agent tool's prompt string." — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- A fork (`subagent_type: "fork"`) copies the whole parent conversation, which is expensive. It can be blocked with `disallowed_tools=["Agent(fork)"]`. — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- The `omitClaudeMd` agent option (TypeScript) leaves CLAUDE.md files out of a subagent's context. — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- Subagents still spend tokens. Choose a smaller model for them. — [Claude Code costs](https://code.claude.com/docs/en/costs)

**Hard caps and circuit breakers (Agent SDK)**
- `max_turns` / `maxTurns` and `max_budget_usd` / `maxBudgetUsd` both default to no limit. Hitting them returns `error_max_turns` or `error_max_budget_usd`. "Setting a budget is a good default for production agents." — [Agent SDK agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- The budget cap includes subagents. At the cap, new spawns fail with `Budget limit reached` and background subagents are stopped. The cap is checked after each response, so spend can overshoot by one response plus any still-running subagents. "Leave headroom." — [Agent SDK agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` defaults to 3 layers; set it to 1 to stop nested spawning. `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` defaults to at least 20. — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- "Claude Opus 5 delegates to subagents more readily than earlier models", so these limits "matter most" on Opus 5. — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- A per-`AgentDefinition` `maxTurns` returns partial output when it is reached. — [Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)
- `total_cost_usd` is a **client-side estimate**, "not authoritative billing data". Use `modelUsage` / `model_usage` to account for the whole agent tree, because `usage` excludes subagents. — [Agent SDK cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)
- For org-level hard caps, give each project its own Console workspace and set that workspace's spend limit. Usage paid with credits still counts toward the org's monthly spend cap. — [API credits doc](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers), [Claude Code costs](https://code.claude.com/docs/en/costs)

**Compaction and context editing (Messages API level)**
- Server-side compaction is "the primary strategy" for long conversations. The SDK auto-compacts near the auto-compact window and emits `compact_boundary`. — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing), [Agent SDK agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- **Tool result clearing** (`clear_tool_uses_20250919`, beta header `context-management-2025-06-27`) — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing):
  - Defaults: `trigger` at 100,000 input tokens, `keep` the 3 most recent tool uses. Optional `clear_at_least`, `exclude_tools` and `clear_tool_inputs`.
  - Clearing *invalidates the cache*, so use `clear_at_least` to make each clearing worth the cache re-write.
- **Thinking clearing** (`clear_thinking_20251015`): keeping thinking blocks preserves the cache, and clearing them invalidates it. — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)
- The token counting endpoint previews the token count after context editing (`original_input_tokens` vs `input_tokens`). — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)
- Compaction or clearing can be combined with the memory tool: Claude gets a warning before content is cleared and can save essentials to memory files first. — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)
- Example from Anthropic's client-side compaction docs: about 100k tokens of history became about 2–3k tokens of structured summary (task overview, current state, discoveries, next steps, context to preserve). — [Context editing docs](https://platform.claude.com/docs/en/build-with-claude/context-editing)

**Small prompts, tools and tool output**
- "Every tool definition takes context space." Use `tools` on `AgentDefinition` to give each agent the minimum set. MCP tool schemas are deferred by default through tool search; if tool search is off, every MCP server adds all of its schemas to every request. — [Agent SDK agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Prefer CLI tools (`gh`, `aws`, …) over MCP servers, and disable unused servers. — [Claude Code costs](https://code.claude.com/docs/en/costs)
- Keep CLAUDE.md under about 200 lines. Move workflow-specific instructions into skills, which load on demand. — [Claude Code costs](https://code.claude.com/docs/en/costs)
- Use hooks to preprocess tool output, for example grepping a 10,000-line log for `ERROR`, "reducing context from tens of thousands of tokens to hundreds". The docs give a `PreToolUse` hook example that pipes test output through `tail -n 100`. Hooks run outside the context window. — [Claude Code costs](https://code.claude.com/docs/en/costs), [Agent SDK agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)
- Specific prompts beat vague ones: "Vague requests like 'improve this codebase' trigger broad scanning." — [Claude Code costs](https://code.claude.com/docs/en/costs)

**Structured handoffs and avoiding chatter**
- Anthropic's research system: subagents "store their work in external systems, then pass lightweight references back to the coordinator". This avoids information loss and the token cost of copying large outputs through conversation history. — [Anthropic: multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Cross-session messages and teammate messages each start a full-context turn. — [Claude Code costs](https://code.claude.com/docs/en/costs)
- "Keep spawn prompts focused ... everything in the spawn prompt adds to their context from the start." — [Claude Code costs](https://code.claude.com/docs/en/costs)

**Batch API**
- 50% off input and output. This stacks with caching. It is not available for Managed Agents sessions or fast mode. — [Pricing docs](https://platform.claude.com/docs/en/about-claude/pricing)

### Inferences
- **Every inter-agent message costs a full context re-read for the receiver.** Prefer a coordinator that reads a short file-based status board over agents messaging each other. Have agents return file paths and short structured summaries (for example a JSON schema of status, artifacts and open questions) instead of prose transcripts.
- **Suggested starting defaults per agent run:**
  - `max_turns` of 20–40
  - `max_budget_usd` sized to the role, for example $0.50 for Haiku workers and $3–5 for an Opus lead, with headroom
  - `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`
  - a low concurrency cap, around 3–5
  - an org-level daily spend circuit breaker that sums `model_usage`, with Console workspace spend limits as the backstop

  The numeric values are judgment calls, not Anthropic figures.
- **Routing:** Haiku 5.5 for triage, classification and lookup; Sonnet 5.5 for most workers; Opus 5.5 only for lead/planning or hard reviews. Watch the Haiku 5.5 price jump above 100k-token prompts (5x on every column), which is another reason to keep worker contexts small.

### Gaps
- No official number was found for how much quality drops when downgrading from Opus to Sonnet or Haiku for specific agent roles. Anthropic recommends measuring "cost per completed task".
- Whether the token counting endpoint is free and what rate limits it has was not checked in this pass.

---

## 4. What Anthropic reported about multi-agent token usage, and when multi-agent is worth it

### Takeaway
In Anthropic's research system, multi-agent runs used about 15x the tokens of a chat (single agents about 4x). The setup paid off only on high-value, parallelizable, breadth-first tasks. It is a poor fit when agents must share context or have many dependencies between them, which covers most coding.

### Cited Findings
All from [Anthropic Engineering: How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system):
- **Token multiples:** "agents typically use about 4× more tokens than chat interactions, and multi-agent systems use about 15× more tokens than chats."
- **Token usage drives results:** token usage alone explained 80% of the performance variance on BrowseComp. Token usage, number of tool calls and model choice together explained 95%.
- **Performance gain:** the multi-agent setup (Opus 4 lead, Sonnet 4 subagents) beat single-agent Opus 4 by 90.2% on Anthropic's internal research eval.
- **When it is worth it:** "multi-agent systems require tasks where the value of the task is high enough to pay for the increased performance."
- **Poor fits:** domains where all agents need the same context, or with many dependencies between agents. Most coding tasks have fewer parallelizable parts than research.
- **Effort scaling rules embedded in prompts:**
  - simple fact-finding: 1 agent with 3–10 tool calls
  - direct comparisons: 2–4 subagents with 10–15 calls each
  - complex research: more than 10 subagents
  - Early versions made the mistake of "spawning 50 subagents for simple queries".
- **Parallelism:** 3–5 subagents in parallel, each using 3+ tools in parallel, cut research time by up to 90% on complex queries.
- **Long tasks:** the lead saves its plan to memory because context beyond 200k tokens gets truncated. Agents summarize completed phases to external memory and spawn fresh subagents with clean contexts when nearing limits.

**Related Claude Code figure:** agent teams use about 7x the tokens of a standard session in plan mode. — [Claude Code costs](https://code.claude.com/docs/en/costs)

### Inferences
- For an "AI company", a hierarchy with a single lead that spins up short-lived workers on demand matches Anthropic's design.
  - Shared context should live in files, not conversations.
  - Effort-scaling rules belong in the lead's prompt so it does not over-spawn.
- **Default to one agent with a good brief.** Fan out only for independent, parallelizable subtasks whose value justifies roughly 4x (or more) the tokens.

### Gaps
- The 15x and 90.2% figures come from Claude 4-era models on research tasks. No updated multiplier for Claude 5.x models was found.

---

## 5. Subscription plans vs API billing for running an agent team, and Agent SDK auth rules

### Takeaway
Subscriptions (Pro, Max, Ultra) meter usage in rolling 5-hour and weekly windows shared across Claude, Claude Code and Cowork. Ultra has no 5-hour limit for verified accounts. The Agent SDK is meant to run on **API-key billing**. Max and Ultra plans include $100 and $200/month of API credits that *do* cover the Agent SDK, but those credits do not raise Claude Code plan limits.

### Cited Findings
**Plans** — [claude.com/pricing](https://claude.com/pricing)
- Pro: $20/month ($17/month billed annually).
- Max: $100/month, "5x Pro usage" every 5 hours and every week, plus $100/month in API credits.
- Ultra: $200/month, "No 5-hour limit" for verified accounts and "10x Pro usage" every week, plus $200/month in API credits.
- Team: Standard seat $25/month monthly ($20 annually). Premium seat $125/month monthly ($100 annually), with "5x more usage than standard seats" and up to $500/month in pooled API credits.
- Enterprise: $20/seat plus usage billed at API rates, with a 20-seat minimum.

**Windows** — [Claude Code costs](https://code.claude.com/docs/en/costs)
- Team and Enterprise seat allowances reset on "a rolling five-hour window and a weekly window", shared with Claude chat and Cowork.
- Hitting a session or weekly limit blocks every model. Model-specific limits ("You've hit your Opus limit") can be worked around by switching model family.
- Usage credits (extra usage) let you continue past plan limits.

**API credits for subscribers** — [API credits for Max, Ultra, and Team plans](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers)
- Amounts: $100 (Max), $200 (Ultra), up to $500 pooled (Team: $20 per Standard seat, $100 per Premium seat).
- Covers: "Claude API, Claude Managed Agents, the Claude Agent SDK, and playground".
- Does **not** cover: Claude Code or extra usage in the apps.
- Credits expire each cycle with no rollover. New subscribers can claim them after 7 days.
- Linking a plan moves the org to at least the Start tier, or the Build tier if credits exceed $200.
- "Credits don't change your usage limits in Claude or Claude Code."

**Agent SDK auth policy** — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)
- "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK. Use the API key authentication methods described in the Quickstart instead."
- SDK use falls under Anthropic's Commercial Terms of Service.

**TTL difference** — [Agent SDK cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)
- Subscription sessions get the 1h cache TTL by default within included usage. API-key sessions default to 5 minutes.

**Unofficial secondary sources (treat as provisional)**
- Weekly limits for Pro and Max started 2025-08-28. — [TechCrunch](https://techcrunch.com/2025/07/28/anthropic-unveils-new-rate-limits-to-curb-claude-code-power-users/)
- Some guides report that 5-hour limits doubled in May 2026, and that Fable models have a separate weekly sub-limit on Max. — [DataCamp guide](https://www.datacamp.com/tutorial/claude-code-usage-limits), [The New Stack on Ultra](https://thenewstack.io/claude-ultra-session-limit/)
- The official Max support article URL (support.claude.com/en/articles/11014257) returned 404 on 2026-12-16, so these details could not be verified at the primary source.

### Inferences
- For an on-demand Agent SDK company, **bill through an API key**, with per-project workspaces and spend limits. If you already pay for Max or Ultra, link a Console org to receive the $100–200/month credits, which cover the Agent SDK.
- Running a 12-agent team off a personal Max login by driving Claude Code sessions would be bounded by the 5-hour and weekly windows. Productizing that login is disallowed under the SDK policy quoted above, unless previously approved.
- Rough budget check: $100/month of credits ≈ 380 fresh Opus 5.5 runs at about $0.26 each (from section 2, before output tokens), or many more on Sonnet or Haiku. The per-run cost is an illustrative assumption.

### Gaps
- The docs found do not say explicitly whether an individual may run the Agent SDK *for their own internal use* authenticated with their own Pro/Max login (as opposed to offering that login to third parties). The quoted note covers third-party products. Confirm in the Commercial or Consumer Terms before relying on subscription auth.
- Exact token or message allowances per 5-hour window are not published as numbers. Only multipliers (5x, 10x Pro) are published.
