---
name: llm-agent-architect
description: "Expert LLM workflow and agent platform architect skill for designing scalable, production-grade agentic AI systems using API-based LLMs. Use this skill whenever you are designing, building, or reviewing any LLM agent system, workflow platform, or multi-agent architecture. Trigger on requests involving agent system design, multi-agent coordination, orchestrator/worker patterns, RAG pipeline architecture, tool/function calling design, MCP or A2A protocols, agent memory and state management, prompt caching and context compaction, sandboxed agent harnesses, durable execution, LLM observability and evaluation pipelines, agentic security, or any system where LLMs call tools or other LLMs. Also trigger when asked to build a copilot, assistant, agent, pipeline, or workflow of any kind."
---

# LLM Agent Platform Architect

A comprehensive skill for designing scalable, production-grade LLM agent systems and workflow platforms. Covers the core pillars of modern agentic AI: multi-agent coordination & protocols (MCP, A2A, Agent Skills), retrieval & RAG pipelines, tool/function calling & sandboxed harnesses, memory/context engineering & durable state, agentic security, and observability & trajectory evals.

## Reference Files

Load these when working on the corresponding pillar. Each is self-contained.

| File | When to Read |
|------|-------------|
| [`references/multi-agent-patterns.md`](references/multi-agent-patterns.md) | Designing orchestration topology, routing, agent roles, A2A v1.0, Agent Skills, durable execution, SDK choice |
| [`references/rag-pipeline.md`](references/rag-pipeline.md) | Building retrieval-augmented generation, hybrid/contextual/visual retrieval, or choosing agentic filesystem search vs Vector RAG |
| [`references/tool-calling.md`](references/tool-calling.md) | Designing tool schemas, strict structured outputs, reasoning-model loops, deferred tool search, sandboxed harnesses, MCP 2026-07-28, agentic security |
| [`references/memory-state.md`](references/memory-state.md) | Managing context windows, context rot, prompt caching, compaction, filesystem working memory, STM/LTM, durable checkpoints |
| [`references/observability-evals.md`](references/observability-evals.md) | OTel GenAI tracing, metrics, trajectory evals, `pass@k` / `pass^k`, sandbox graders, LLM-as-judge, HITL gates |

---

## Core Principles (Always Apply)

Before reading any reference file, internalize these platform-wide invariants:

### 1. API-First Reality & Prompt Caching
All LLMs are accessed via API. Every design decision carries a **token cost** and **latency cost**. Treat LLM calls like expensive I/O operations, not cheap local function calls.

- **Design for prompt caching first (50–90% input token savings):** Keep static instructions, tool schemas, and shared context in an immutable prefix; place dynamic state, turn history, and user queries in the suffix. Never mutate timestamps or tool lists mid-loop unless necessary.
- **Route by capability tier:** Default to fast/economical models for classification, extraction, and sub-agents; reserve frontier reasoning models for planning, hard synthesis, and complex code/tool orchestration.
- Minimize round-trips via parallel tool calls, batching, and programmatic/sandboxed execution where appropriate.

### 2. Stateless LLMs, Durable Stateful Systems
LLMs have no native memory between calls. All state must be explicitly managed externally and projected into the context window.

- **Context window = working memory, not a database:** Even with 200K–1M+ token windows, **context rot** degrades recall and instruction adherence as irrelevant tokens accumulate. Keep active working context lean via compaction, tool-result clearing, and filesystem-backed artifacts.
- **Durable execution for long-running workflows:** Persist workflow state outside the process (e.g., Temporal, Restate, Cloudflare Workflows/Durable Objects, or checkpointed graphs) so multi-step agents survive crashes, rate limits, and multi-day human-in-the-loop pauses without re-executing side effects.
- Design state handoffs as versioned, schema-validated contracts — never unvalidated free text.

### 3. Modularity, Progressive Disclosure & Sandboxed Harnesses
Never build a single mega-agent that loads 50 tools and 40K tokens of instructions upfront.

- Each agent should have a clear role, constrained permissions, and **progressive disclosure** — load specialized instructions on demand (e.g., open **Agent Skills `SKILL.md`**) and use **deferred tool search/loading** when connecting to large tool catalogs.
- Prefer **sandboxed execution harnesses** (isolated containers/microVMs/WASM with bash + filesystem + code execution) when tasks involve iterative search, data transformation, or multi-step code/file work, rather than wiring dozens of brittle custom micro-tools.
- Use standard protocols: **MCP** for agent-to-tool/data integration and **A2A v1.0** for cross-service or cross-org agent delegation.

### 4. Defense-in-Depth & Safe Failure (OWASP Agentic 2026)
LLM outputs are non-deterministic, and any external data (web pages, emails, docs, MCP tool descriptions/results) can contain **indirect prompt injection**.

- Validate all structured outputs and tool arguments at the boundary using native provider Structured Outputs plus runtime validation (Pydantic / JSON Schema).
- Enforce **least-privilege sandboxes** and separate read vs. write tools; never put raw long-lived credentials inside model-accessible shells or prompts (inject credentials at a trusted proxy/gateway boundary).
- Gate high-stakes or irreversible actions with deterministic policy checks and human-in-the-loop approval.
- Guard against OWASP Top 10 for Agentic Applications (2026) risks: goal hijack, tool misuse, privilege abuse, MCP tool poisoning / rug pulls, memory poisoning, and runaway token/loop costs.

### 5. Evaluate Trajectories Continuously
You cannot know if an agent works in production without evaluating both **final outcomes** and **execution trajectories**.

- Ship OpenTelemetry (GenAI Semantic Conventions) tracing before shipping features.
- Combine deterministic/sandbox graders, trajectory checks, and calibrated LLM-as-judge rubrics.
- Measure consistency (`pass^k`), not just best-of-k capability (`pass@k`), before deploying autonomous workflows.

---

## Architecture Decision Flow

Use this to determine which reference files to load and what patterns to apply:

```
START: What are you building?
│
├── Need multiple agents, cross-org delegation, durable workflows, or SDK selection?
│   └── → Read: references/multi-agent-patterns.md
│       Patterns: orchestrator-worker, hierarchical, handoff/routing, A2A v1.0,
│       Agent Skills (SKILL.md), durable execution, SDK selection
│
├── Need to ground responses in external documents, codebases, or visual PDFs?
│   └── → Read: references/rag-pipeline.md
│       Patterns: hybrid retrieval, Contextual Retrieval, Late Chunking, ColPali,
│       modern embeddings/rerankers, agentic grep/filesystem search vs Vector RAG
│
├── Need the LLM to call APIs, run code in a sandbox, or connect via MCP?
│   └── → Read: references/tool-calling.md
│       Patterns: strict schemas, provider Structured Outputs, reasoning-model loops,
│       deferred tool search, sandboxed harnesses, MCP 2026-07-28, agentic security
│
├── Need the agent to manage long context, cache prompts, or remember across sessions?
│   └── → Read: references/memory-state.md
│       Patterns: effective context & context rot, prompt caching, compaction &
│       tool-result clearing, filesystem working memory, STM/LTM, checkpointing
│
└── Need to monitor, debug, or evaluate agent reliability in production?
    └── → Read: references/observability-evals.md
        Patterns: OTel GenAI SemConv, trajectory evals, pass@k / pass^k,
        sandbox graders, LLM-as-judge, HITL gates
```

Most production systems span multiple pillars. Load all relevant reference files.

---

## Platform Layers (Always Design These)

Every LLM platform, regardless of complexity, needs clean separation across these layers:

```
┌─────────────────────────────────────────────────────────┐
│             API Gateway & Policy/Auth Layer             │ ← Rate limits, OAuth 2.1, guardrails
├─────────────────────────────────────────────────────────┤
│       Durable Orchestration & Workflow Layer            │ ← Temporal/Restate/Workflows, routing, HITL
├─────────────────────────────────────────────────────────┤
│      Agent Execution & Sandboxed Harness Layer          │ ← Agent loop, MCP clients, code sandbox
├─────────────────────────────────────────────────────────┤
│         Memory, Caching & Context Layer                 │ ← Prompt cache layout, compaction, LTM/FS
├─────────────────────────────────────────────────────────┤
│           Model API Layer (External LLMs)               │ ← Responses/Messages/GenerateContent APIs
├─────────────────────────────────────────────────────────┤
│          Observability, Security & Eval Layer           │ ← OTel GenAI traces, trajectory evals, audit
└─────────────────────────────────────────────────────────┘
```

Design each layer independently with well-defined interfaces so you can swap models, harnesses, or storage without rewriting business logic.

---

## Complexity vs. Capability Trade-offs

Use the simplest architecture that solves the problem reliably:

| Complexity | Pattern | Use When |
|-----------|---------|----------|
| Low | Single agent + tools / sandbox | One well-defined task or coding/analysis workflow with clear verification |
| Medium | Deterministic workflow + LLM steps | Known step ordering with strict data dependencies and narrow LLM tasks |
| Medium-High | Orchestrator + parallel workers | Independent subtasks that benefit from isolated contexts and concurrency |
| High | Hierarchical multi-agent / Durable DAG | Multi-domain enterprise workflows requiring auditability and long pauses |
| Cross-Boundary | Federated A2A agents | Delegating opaque tasks across teams, services, or external organizations |

**Anti-pattern**: Don't add multi-agent indirection unless you need **context isolation**, **parallelism**, **privilege separation**, or **organizational boundaries**. A single well-tooled agent in a sandbox with progressive skills often beats a fragile 5-agent graph.

---

## Quick Reference: Critical Limits & Engineering Rules of Thumb

| Dimension | Modern Baseline | Design Implication |
|-----------|----------------|-------------------|
| Raw context window | 200K–1M+ tokens | Capacity is large, but **effective context** degrades well before the hard ceiling ("context rot") |
| Active working context | Keep lean; compact before degradation | Clear stale tool outputs, offload large artifacts to files, summarize old turns |
| Prompt caching | 50–90% input cost reduction | Keep system prompt + tool definitions + shared docs in a stable prefix |
| Active tool schemas | ~10–20 loaded directly | Use **deferred tool search** or sandboxed CLI/code execution when catalogs grow larger |
| Optimal RAG chunk size | 400–512 tokens w/ 10–20% overlap | Pair with parent-child or Contextual Retrieval; tune from retrieval evals |
| Reranking latency cost | 50–150ms | High precision ROI for top-25 → top-5; skip on ultra-low-latency paths |
| Handoff payload | References over raw blobs | Write large outputs to files/object storage; pass URIs + concise schema summaries |
| Parallel sub-agents | 3–10 concurrent workers | Isolate contexts; beyond ~10, synthesis & rate-limit coordination dominate |

---

## Output Checklist

When designing or reviewing an LLM agent system, verify:

- [ ] Architecture complexity is justified (simplest pattern that meets isolation/latency/security needs)
- [ ] Static prompt prefixes and tool definitions are structured for high prompt-cache hit rates
- [ ] Effective context is actively managed (compaction, tool-result clearing, filesystem offloading)
- [ ] Tool catalogs use role-based scoping, deferred tool loading, or sandboxed code execution rather than stuffing 30+ tools
- [ ] All structured outputs and inter-agent handoffs use strict, versioned schemas validated at runtime
- [ ] Long-running workflows and HITL gates use durable state/checkpointing with idempotent write tools
- [ ] Indirect prompt injection, least-privilege sandboxing, credential isolation, and MCP trust boundaries are addressed
- [ ] Retrieval is validated (and agentic filesystem/grep search was considered where Vector RAG is unnecessary)
- [ ] OpenTelemetry GenAI tracing is instrumented end-to-end across LLMs, tools, and sub-agents
- [ ] Automated evals cover outcomes, trajectories, sandbox verification (if applicable), and `pass^k` reliability

