# Multi-Agent Coordination Patterns

Reference file for `llm-agent-architect` skill. Read this when designing orchestration topology, agent roles, routing logic, and inter-agent communication.

---

## Pattern Overview

| Pattern | Control | Best For | Token Cost |
|---------|---------|----------|-----------|
| Orchestrator-Worker | Centralized | Complex multi-domain tasks with oversight | Medium |
| Hierarchical | Multi-level | Enterprise workflows, nested delegation | Medium-High |
| Sequential Chain | Linear | Pipeline tasks with clear step ordering | Low |
| Parallel Fan-Out | Distributed | Independent subtasks needing speed | Medium |
| Swarm (Decentralized) | Emergent | Open-ended research, creative tasks | High |
| Handoff / Routing | Dynamic | Domain routing, triage, specialization | Low-Medium |

---

## Pattern 1: Orchestrator-Worker (Recommended Default)

The orchestrator receives the top-level task, decomposes it, delegates to specialized workers, and synthesizes results.

**Structure:**
```
User Request
    │
    ▼
Orchestrator Agent
├── Decomposes task into subtasks
├── Delegates to Worker A (parallel) ──→ Result A
├── Delegates to Worker B (parallel) ──→ Result B
├── Delegates to Worker C (sequential after A) ──→ Result C
└── Synthesizes final output
```

**Design Rules:**
- The orchestrator should NOT execute tasks itself — only plan and synthesize.
- Workers should be given explicit scope: objective, output format, tool access, and boundaries.
- Scale effort to task complexity: embed scaling rules in the orchestrator's system prompt.
- Teach the orchestrator to detect task overlap and prevent duplicate work across workers.

**When workers should write to shared storage instead of returning to orchestrator:**
- Large outputs (>2K tokens) — bypass orchestrator to avoid context bloat
- File artifacts (reports, code) — write directly to a shared filesystem or store
- The orchestrator reads the reference, not the full content

**System prompt template for orchestrator:**
```
You are the orchestrating agent for [DOMAIN]. Your job is to:
1. Analyze the user's request and decompose it into discrete subtasks
2. Assign each subtask to the appropriate specialist agent
3. For independent subtasks, dispatch workers in parallel
4. For dependent subtasks, enforce sequential ordering
5. Validate worker outputs meet quality criteria before synthesis
6. Synthesize a final, coherent response

Worker agents available: [LIST WITH CAPABILITIES]
Output format for worker invocation: [SCHEMA]
```

---

## Pattern 2: Hierarchical Multi-Level

Extends orchestrator-worker with multiple delegation levels. A root orchestrator delegates to sub-orchestrators, who further delegate to leaf workers.

**Use when:**
- Tasks span multiple distinct domains, each complex enough to need sub-orchestration
- You need clear audit trails across organizational boundaries
- Tasks have both strategic planning and tactical execution phases

**Pitfall:** Deep hierarchies amplify latency and cost exponentially. Limit to 2–3 levels maximum. Prefer flat orchestrator-worker over deep hierarchies unless complexity demands it.

---

## Pattern 3: Sequential Chain (Pipeline)

Each agent's output becomes the next agent's input. No parallel execution.

```
Input → Agent A → Agent B → Agent C → Output
```

**Use when:** Steps have strict data dependencies and ordering is deterministic.

**Implementation:**
```python
# Pseudo-code for sequential chain
context = {"task": user_input}
for agent in [research_agent, outline_agent, writer_agent, critic_agent]:
    result = agent.run(context)
    context = merge(context, result)  # Accumulate state
final_output = context["final_draft"]
```

**Key concern:** Context accumulates. After step 3–4, you may hit context limits. Use summarization or selective context passing between steps.

---

## Pattern 4: Parallel Fan-Out + Merge

Dispatch multiple workers simultaneously for independent subtasks, then merge results.

```
                    ┌→ Worker A (domain 1) ─┐
Orchestrator ──── ──├→ Worker B (domain 2) ─┼──→ Merge Agent → Output
                    └→ Worker C (domain 3) ─┘
```

**When to parallelize:** Tasks span independent domains with no data dependency between them.

**When NOT to parallelize:** Tasks where Worker B needs Worker A's output first; tasks so small that coordination overhead dominates.

**Routing rules (embed in the orchestrator's system prompt or repo `AGENTS.md` instructions):**
```
## Parallel Dispatch Rules
- Dispatch parallel agents when subtasks are domain-independent
- Domains: [frontend, backend, database] → always parallel
- Sequential when: Output of step N is input to step N+1
- Group micro-tasks: Don't spawn 10 agents for 10 small tasks; group by domain
```

---

## Pattern 5: Swarm (Decentralized)

No central controller. Agents communicate via shared memory/message space. Intelligence emerges from collective interaction.

**Use when:** Open-ended research, creative tasks, adversarial debate, diverse perspectives needed.

**Caution:** Hard to debug, high token cost, unpredictable depth. Use timeout controls. Only consider when centralized orchestration demonstrably fails.

**Implementation checklist:**
- [ ] Shared memory store (vector DB or key-value) accessible to all agents
- [ ] Convergence criteria defined (when does the swarm stop?)
- [ ] Timeout controls to prevent infinite loops
- [ ] Output aggregation strategy (voting, merge, summarization)

---

## Pattern 6: Handoff / Routing

A triage agent (or the orchestrator) routes tasks to the most appropriate specialist based on content analysis. Only one agent at a time owns the task.

**Use when:**
- The right agent depends on the content of the request (not known upfront)
- Tasks require domain specialization that emerges mid-workflow
- You want to prevent infinite handoff loops (enforce max handoff depth)

**Routing strategies:**
```
Strategy A: LLM-based routing (flexible, slower)
  → Triage agent reads request, decides which specialist owns it
  → Best when routing logic is complex/ambiguous

Strategy B: Classifier-based routing (fast, cheaper)
  → Small classifier model or embedding similarity decides routing
  → Best for high-volume, well-defined routing decisions

Strategy C: Rule-based routing (deterministic, cheapest)
  → If request contains [keywords/patterns] → route to [agent]
  → Best for known, stable task types
```

**Combining patterns:** A triage agent can hand off to a specialist, and that specialist can use sub-agents as tools for narrow subtasks. This is the recommended pattern for customer-facing agent systems.

---

## Cross-Boundary Agent Protocols & Progressive Disclosure

Modern multi-agent systems standardize three distinct interfaces instead of reinventing bespoke glue code:

| Layer | Standard | Purpose |
|-------|----------|---------|
| **Agent ↔ Tools & Data** | **MCP (`2026-07-28`)** | Connects an agent to external APIs, databases, and resources (see `references/tool-calling.md`) |
| **Agent ↔ Agent (Cross-Service / Cross-Org)** | **A2A v1.0** | Discovers and delegates tasks to remote, opaque agents across teams, runtimes, or organizations |
| **Agent ↔ Reusable Instructions** | **Agent Skills (`SKILL.md`)** | Progressively loads domain workflows, scripts, and references only when relevant |

### A2A v1.0 (Agent2Agent Protocol)
Governed under **Linux Foundation AI & Data** (incorporating IBM's former ACP effort), **A2A v1.0** standardizes peer-to-peer and orchestrator-to-remote-agent delegation without exposing internal prompts, memory, or tool implementations.

- **Discovery via Agent Cards:** Remote agents publish a machine-readable `/.well-known/agent-card.json` describing capabilities, supported input/output modalities, streaming/push support, and authentication schemes (OAuth 2.1, mTLS, API keys).
- **Task lifecycle:** Clients submit tasks and track durable states (`submitted`, `working`, `input-required`, `completed`, `failed`, `canceled`) over HTTP/JSON-RPC, gRPC, or SSE streaming / webhook push notifications for long-running work.
- **When to use A2A vs. in-process sub-agents:**
  - Use **in-process sub-agents / SDK handoffs** when all agents live in the same repo, trust boundary, and runtime (lower latency, shared prompt caching).
  - Use **A2A v1.0** when delegating across organizational boundaries, separate microservices, polyglot stacks, or third-party vendor agents where internals must stay opaque.

### Agent Skills (`SKILL.md`) — Progressive Disclosure
Instead of spawning a separate agent for every specialty or bloating the system prompt with every SOP, package procedural expertise as **Agent Skills**:
1. **Discovery (always loaded, tiny):** Only each skill's YAML frontmatter (`name` + `description`) sits in the base prompt (~50–100 tokens/skill).
2. **Activation (on demand):** When a task matches, the agent reads the skill's `SKILL.md` instructions.
3. **Deep execution (on demand):** Supporting `references/`, `scripts/`, and `assets/` are read or executed only when needed.

This often replaces a sprawling multi-agent hierarchy with a single well-tooled agent plus modular skills.

---

## Durable Execution for Multi-Agent Workflows

In-memory `for` loops lose progress on crashes, deployments, rate limits, or multi-hour human approvals. Wrap multi-agent orchestration in a **durable execution engine** when workflows span multiple minutes, external writes, or HITL pauses:

| Runtime | Strength | Best Fit |
|---------|----------|----------|
| **Temporal** | Mature deterministic replay, signals/queries, polyglot SDKs | Enterprise multi-step workflows, long-running HITL approvals |
| **Restate** | Lightweight durable RPC, virtual objects, built-in state & sagas | Low-latency stateful agents, microservices, TypeScript/Python/Rust |
| **Cloudflare Workflows / Durable Objects** | Edge-native durable steps + per-session stateful actors | Serverless multi-tenant web/agent backends at global edge |
| **LangGraph Checkpointers** | Graph state snapshots + interrupt/resume primitives | Python/TS agent graphs already built on LangGraph |

**Rule:** Make each LLM call and external tool call a discrete durable step/activity with explicit retry policies and idempotency keys, so replays never duplicate LLM spend or write side effects.

---

## Modern Agent SDK Selection

Choose the lightest framework that gives you typed tools, tracing, and handoffs without hiding the prompt:

| SDK | Core Strengths | Best Fit |
|-----|---------------|----------|
| **Claude Agent SDK** | Built-in agentic loop, sandboxed file/bash tools, sub-agents, hooks, MCP & Agent Skills support | Autonomous coding, research, and computer/filesystem workflows |
| **OpenAI Agents SDK** | Minimalist primitives (Agents, Handoffs, Guardrails, Sessions), native Responses API & tracing | Multi-agent triage/handoff apps in Python/TypeScript |
| **Google ADK (Agent Development Kit)** | Code-first modular orchestration (sequential/parallel/loop), native A2A & MCP, built-in evals | Polyglot enterprise & Google Cloud / Gemini-centered systems |
| **PydanticAI** | Strict type safety, dependency injection, model-agnostic structured outputs, OTel native | Production Python backends needing strong schema guarantees |
| **LangGraph** | Explicit cyclic state machines, time-travel checkpointing, fine-grained HITL interrupts | Complex stateful workflow graphs with deterministic control flow |
| **Raw Provider SDKs** | Zero abstraction overhead, full control over prompt cache layout & compaction | High-scale, latency/cost-sensitive production loops |

---

## Inter-Agent Communication: Schema Standards

Free-text handoffs are the #1 source of context loss and bugs. Treat agent-to-agent communication like a versioned API.

**Handoff payload schema (required fields):**
```json
{
  "schemaVersion": "1.0.0",
  "traceId": "uuid-here",
  "taskId": "task-identifier",
  "role": "AgentName",
  "objective": "Clear statement of what this agent should accomplish",
  "outputFormat": "Description or JSON schema of expected output",
  "context": {
    "relevant_prior_work": "Summary only, not full history",
    "artifact_refs": ["s3://bucket/run-123/analysis.md"],
    "tool_state": {},
    "constraints": []
  },
  "outputContract": {
    "requiredFields": ["field1", "field2"],
    "qualityThreshold": {}
  }
}
```

**Validation rules:**
1. Validate incoming payload schema before processing (fail fast)
2. On validation failure: retry with repair prompt OR escalate to human review
3. Log both invalid payloads and validator errors for forensic analysis
4. Use Pydantic or JSON Schema for runtime validation

---

## Context Window Management in Multi-Agent Systems

Modern frontier models offer **200K–1M+ token** windows, but **effective context** degrades well before the raw ceiling due to context rot. Multi-agent architectures remain valuable primarily for **context isolation** and **privilege separation**.

**The "game of telephone" problem:** Each handoff risks compressing, losing, or distorting information. Mitigate by:
- Having sub-agents write large outputs directly to shared files or object storage; pass a reference + concise summary, not the raw blob
- Compacting completed phases before spawning new agents
- Maintaining a structured `plan.md` or machine-readable task-state file that any agent can read directly

**Effective working-context budget (per worker on 200K–1M+ models):**
```
Static cached prefix (system + tools): ~3,000–8,000 tokens (cached across turns)
Task handoff + artifact pointers:      ~1,000–3,000 tokens
Relevant memory / retrieved slices:    ~4,000–12,000 tokens
Active tool outputs (prune old ones):  ~10,000–30,000 tokens
Reasoning + output headroom:           ~8,000–32,000 tokens
─────────────────────────────────────────────────────────────
Target working set:                    ~25K–85K tokens (compact before quality drops)
Raw model window:                      200K–1M+ tokens
```

**Context isolation & overflow strategy:**
- Spawn fresh sub-agents with clean context windows for noisy exploration or independent review (avoids same-context confirmation bias)
- Clear stale tool results before resorting to lossy summarization
- Store full artifacts and history externally; retrieve or read specific slices on demand

---

## Anti-Patterns to Avoid

| Anti-Pattern | Problem | Fix |
|-------------|---------|-----|
| Mega-agent with 30+ upfront tools | Poor tool selection, bloated prompt, cache churn | Scope per role, use deferred tool search, or use a sandboxed harness + Agent Skills |
| Unnecessary multi-agent splits | High latency, token overhead, game-of-telephone loss | Start with one agent + skills; split only for context isolation, parallelism, or security |
| Free-text handoffs | Context loss, parsing errors | Use validated JSON schemas + artifact references |
| Unlimited handoff depth | Infinite loops, runaway cost | Enforce `max_depth`, token budget, and wall-clock timeout |
| All-sequential pipelines | Slow, wastes wall-clock time | Identify and parallelize independent tasks |
| Orchestrator executing heavy subtasks | Context rot in planner | Orchestrator plans/synthesizes; workers execute in isolated contexts |
| Same-context self-review | Confirmation bias misses subtle defects | Use a fresh-context reviewer sub-agent |
| Fragile in-memory loops for long workflows | Crashes lose progress or repeat side effects | Use durable execution (Temporal/Restate/Workflows) + idempotency keys |

