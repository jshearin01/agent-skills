# Governance, Security, AI FinOps & Outcome Metrics

Scaling AI from individual experiments to an AI-native organization requires
**hard system-level guardrails**, **Default-Yes compliance**, **bifurcated AI
FinOps**, and **outcome-aligned telemetry** that replaces vanity adoption
theater.

---

## 1. Bifurcated AI FinOps & Token Unit Economics

AI spending has shifted from an experimental line item into a top-five cloud
cost. Two structural dynamics explain why most organizations blow their AI
budgets:
1. **~4,500× Token Price Spread:** Cheapest production models run fractions of
   a dime per million tokens while frontier reasoning models can exceed $100+
   per million tokens. Defaulting every prompt to "the best model" burns margin.
2. **1,000× Agentic Consumption Multiplier:** Multi-step autonomous coding and
   research agents consume orders of magnitude more tokens than simple chat —
   and **most agent token spend is I/O (raw grepping, huge tool payloads,
   repeated context), not reasoning**.

### The Bifurcation Rule: Treat Build-Time and Runtime Oppositely

| Spend Pool | Philosophy | Key Controls |
| :--- | :--- | :--- |
| **Developer & Builder Leverage** (Coding agents, internal research, prototyping) | **Fund Generously / Don't Penny-Pinch.** Spending $500–$1,000+/mo per engineer to unlock 20–100%+ productivity lift is overwhelmingly positive ROI. | Centralized LLM proxy for visibility, ZDR, and runaway-loop circuit breakers — never artificial daily caps that starve builders. |
| **Production Runtime Inference** (Customer-facing features, background pipelines, voice/chat agents) | **Engineer Unit Economics Ruthlessly.** Budget and optimize by **cost per successful business outcome**, never raw token volume. | Tiered model cascade, prompt caching, structured narrow I/O, token/step ceilings, batch APIs, and golden-eval-gated model downgrades. |

### The 5-Tier Production Inference Cascade
Route every production workload to the cheapest tier that passes your golden
eval bar:
1. **Tier 0 — Deterministic Code & Rules (`$0`):** Math, pricing, validation,
   schema transforms, RBAC/AuthZ, workflow state machines. Never ask an LLM to
   do deterministic arithmetic or authorization.
2. **Tier 1 — Classical / Calibrated ML Models (Micro-dollars):** Routing,
   classification, anomaly detection, tabular scoring, ranking.
3. **Tier 2 — Fast / Small LLMs & On-Device SLMs:** Extraction, formatting,
   summarization, structured triage, high-volume classification.
4. **Tier 3 — Standard Frontier LLMs:** Complex synthesis, multi-step tool
   orchestration, customer-facing nuance.
5. **Tier 4 — Deep Reasoning / Fallback Models:** Hard edge-case escalations,
   adversarial review, complex planning — invoked selectively with bounded
   reasoning budgets.

### Five High-Leverage Runtime Cost Optimizations
1. **Prompt Caching Architecture (50–90% Input Savings):** Keep static prefixes
   (system instructions, tool definitions, domain schemas, few-shot examples)
   byte-identical and place dynamic user/session data strictly at the suffix.
   Never inject volatile timestamps at the top of a system prompt.
2. **Structured Tooling & Pre-Hydration (Up to 90% Agent I/O Reduction):** Give
   agents narrow, filtered APIs/CLIs and deterministically pre-fetch referenced
   tickets/docs rather than letting agents read raw megabyte logs or grep entire
   repos.
3. **Cap Loops & CI Retries:** Enforce hard max-step, max-token, max-dollar,
   and max-2-CI-round limits per run with graceful escalation.
4. **Attribution & Chargeback via Central Proxy:** Tag every LLM request by
   `team`, `workflow`, `customer/tenant`, and `outcome_id` so FinOps, Finance,
   and Engineering see **cost per resolved ticket / per quote / per merged PR**.
5. **Semantic Caching & Async Batch APIs:** Cache deterministic/high-frequency
   queries and route non-real-time workloads (evals, nightly classification,
   document backfills) to 50%-discounted batch endpoints.

---

## 2. System-Level Agent Security & Guardrails

**Hard Rule (The Replit & Vercel Supply-Chain Lesson):** *Never rely on prompt
instructions ("please do not modify production" or "do not leak secrets") as a
security boundary.* Enforce every invariant in infrastructure.

### Six Non-Negotiable Technical Guardrails
1. **First-Class Agent Identity (OIDC, Never Shared God-Mode Keys):** Issue
   every agent/background worker its own short-lived, verifiable OIDC workload
   identity scoped strictly to its task permissions — never borrow a human
   engineer's static API key or wildcard OAuth token.
2. **Hard Environment & Credential Isolation:** Run coding and workflow agents
   in ephemeral isolated sandboxes/devboxes with **zero production network
   access and zero production write credentials**. Separate dev/staging/prod
   databases physically and at IAM level; enforce automated snapshots and
   reversible migrations.
3. **Read-Only Plan Modes & Deterministic Write Gates:** Default agents to
   read-only tools during investigation and planning. Gate irreversible or
   high-impact actions (funds movement, policy bind, prod deploys, destructive
   deletes, external sends) behind deterministic policy engines and explicit
   human approval.
4. **Curated, Scoped MCP Registries:** Never allow arbitrary unvetted third-party
   MCP servers in corporate environments. Pin server versions/digests, scan tool
   descriptions for hidden prompt-injection ("tool poisoning" / rug pulls),
   restrict tool subsets per workflow, and redact PII at the gateway layer.
5. **Least-Privilege RAG & Ontology Authorization:** Enforce document-level
   user permissions (RBAC/ReBAC) *inside the retrieval query before context
   reaches the LLM* — never filter unauthorized chunks in the prompt.
6. **Immutable Audit Trails:** Log agent identity, delegating human principal,
   prompt/tool version hash, tool inputs/outputs, approval gates, and diffs to
   tamper-evident audit logs.

### OWASP AI & Agentic Threat Checklist (2026 Baseline)
Map every production AI system against both **OWASP Top 10 for LLM Applications
(2026)** and **OWASP Top 10 for Agentic Applications (2026)**:
- **Prompt Injection & Agent Goal Hijack (`ASI01`):** Isolate untrusted external
  text (emails, web pages, uploaded PDFs, RAG chunks) from system instructions;
  validate all downstream actions deterministically.
- **Tool Misuse & Excessive Agency (`LLM03` / `ASI02`):** Strict JSON Schema
  argument validation, allowlisted commands/domains, read-only defaults, and
  per-action authorization checks independent of the LLM.
- **Agent Identity & Privilege Abuse (`ASI03`):** OIDC per-agent identity,
  delegation-chain auditing, no confused-deputy privilege escalation.
- **AI & Agentic Supply Chain (`LLM04` / `ASI04`):** Vet third-party models,
  MCP servers, skills, and OAuth integrations; scan for **slopsquatting**
  (AI-hallucinated package names) and secrets sprawl in MCP configs.
- **Data & Model Poisoning / Memory Contamination (`LLM05`):** Validate data
  written into persistent agent memory, `BrainLifts`, and RAG corpora.
- **Unbounded Consumption / Denial-of-Wallet (`LLM06`):** Hard per-request,
  per-user, and per-agent token/tool-call/spend rate limits at the AI Gateway.

---

## 3. Default-Yes Legal & Regulatory Governance

Legal and InfoSec must shift from **"Default-No" gatekeepers** (which drive
shadow AI on personal credit cards) to **"Default-Yes with Guardrails"**:
1. **Approved Path Day 1:** Sign Zero Data Retention (ZDR) / no-training
   enterprise agreements behind the central LLM proxy and classify data tiers
   (Public / Internal / Confidential / Restricted PII-PHI-PCI) with clear rules
   for what each tier may invoke.
2. **Living AI System Inventory:** Maintain a centralized registry of every
   production AI workflow, model provider, data classification, owner, risk
   tier, eval suite, and kill switch.
3. **Map Once Across Global Frameworks** (avoid duplicate compliance work):
   - **ISO/IEC 42001 (Certifiable AIMS):** The operational management system
     backbone — policies, lifecycle controls, risk assessments, internal audits,
     and continuous improvement.
   - **NIST AI RMF (and draft SI RMF 2.0):** Voluntary risk lifecycle
     (`Govern → Map → Measure → Manage`) for red-teaming, bias/fairness,
     evaluation, and incident response.
   - **EU AI Act (Binding Law):** AI literacy obligations (in force), prohibited
     practices, transparency disclosures, and high-risk system requirements
     (risk management, data governance, human oversight, logging, conformity).
   - **Sector Regulations:** Align with domain rules (e.g., SOC 2, HIPAA, PCI
     DSS, financial/insurance fair-lending & anti-discrimination laws like
     Colorado SB21-169) by keeping auditable deterministic rules at the decision
     boundary.

---

## 4. Outcome-Aligned Metrics (DORA + SPACE + AI Layer)

Never run an AI transformation on **vanity activity metrics** (seats purchased,
prompts/day, custom GPT count, raw lines of AI code, or uncontextualized token
leaderboards). High token burn paired with high revert rates is negative value.

### The Three-Layer Measurement Stack

| Layer | What It Measures | Core Metrics | Anti-Vanity Check |
| :--- | :--- | :--- | :--- |
| **1. Delivery & Durability (DORA + AI)** | Whether AI speeds up *sustainable* software delivery | Deployment frequency, lead time for changes, change failure rate, failed deployment recovery time, **Production Code Survival Rate** (AI-authored lines surviving untouched after 14–30 days), PR review cycle time, revert/rework rate. | Reject PR count or LOC without survival rate and defect rate. |
| **2. Developer Experience & Harness Health (SPACE + AI)** | Whether the harness reduces friction across the *whole* org (not just the top 5%) | Median vs. p90 adoption by *behavior* (not seats), CI first-pass rate, local verification speed (`<5s` target), % of PRs with unresolved-assumptions & automated pre-review, review load balance, developer satisfaction/burnout signals. | Compare median engineer lift against top-5% "wizard" lift to measure town-square diffusion. |
| **3. Business & Product Outcomes (P&L + Tail Quality)** | Whether AI creates real customer & financial value | Revenue / ARR per employee, workflow cycle time (e.g., 60 min → 15 min), autonomous resolution rate, **p95/p99 complex-case CSAT/NPS** (never average alone!), gross margin / **cost per durable business outcome**, customer retention. | Always pair average CSAT/speed with tail escalation quality (prevents the Klarna blind spot). |

### DORA AI Capabilities Foundation
Research across hundreds of thousands of engineers confirms **AI is an
amplifier of existing engineering foundations**: strong version control, fast
automated testing, small batch sizes, modular architectures, and healthy
platform engineering multiply AI gains, whereas weak foundations amplify
instability and rework.
