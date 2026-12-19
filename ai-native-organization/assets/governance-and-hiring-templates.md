# Governance, Security, Hiring & Repo Harness Starter Templates

Use these ready-to-customize operational templates when establishing
Default-Yes AI governance, auditing agent security, rewriting engineering
hiring/leveling, or bootstrapping an AI-native repository harness.

---

## Template 1: Default-Yes AI Policy & Agent Security Charter

### 1. Approved Data Tiers & Model Routing
| Data Tier | Examples | Permitted Endpoints | Mandatory Controls |
| :--- | :--- | :--- | :--- |
| **Tier 1: Public** | Marketing copy, OSS docs | Approved central LLM proxy | Standard logging |
| **Tier 2: Internal** | Source code, ADRs, internal wikis | ZDR enterprise endpoints via central proxy | SSO, no model training, audit trail |
| **Tier 3: Confidential** | Customer contracts, financial metrics | ZDR enterprise endpoints + VPC/private link | Per-user RBAC/ReBAC before retrieval |
| **Tier 4: Restricted** | PII, PHI, PCI, credentials, signing keys | Deterministically redacted gateway or isolated private deployment | PII redaction, zero raw secrets in prompts, explicit compliance sign-off |

### 2. Hard System-Level Agent Security Checklist (Never Prompt-Only)
- [ ] **OIDC Agent Identity:** Every background/runtime agent authenticates with its own short-lived scoped OIDC identity (zero shared human keys).
- [ ] **Sandbox & Prod Isolation:** Coding agents run in ephemeral isolated devboxes with zero production DB credentials and zero unrestricted internet egress.
- [ ] **Read-Only Default:** Investigation/planning tools are read-only; irreversible writes (deploys, payments, deletes, external sends) require deterministic policy checks + human approval gates.
- [ ] **Curated MCP Registry:** Only vetted, version-pinned MCP servers allowed; tool descriptions audited against tool poisoning; narrow per-task tool subsets enforced.
- [ ] **Pre-Retrieval AuthZ:** RAG/search enforces user ACLs inside the database/index query *before* returning context to the model.
- [ ] **FinOps Circuit Breakers:** Hard per-run caps on tokens, tool calls, wall-clock time, dollar spend, and CI retry rounds (max 2).
- [ ] **Supply Chain Hygiene:** Automated scanning for slopsquatting (hallucinated packages), secrets in MCP configs, and OAuth token over-scoping.
- [ ] **Kill Switch & Audit Log:** Every production agent has an instant disable switch and immutable logs of principal, version, inputs, tool calls, and diffs.

---

## Template 2: AI-Native Engineering Hiring & Leveling Rubric

Evaluate candidates on the **right side of the trust gap** (ability to specify,
verify, constrain, and debug AI systems under real production constraints).

### Interview Loop (4 Core Blocks)
1. **AI-Enabled Build & Debug (60 min):** Real repo + candidate's preferred
   coding agent. Evaluate planning discipline, context scoping, verification
   loop setup, and root-cause debugging.
2. **Adversarial PR Review — "Spot the Slop" (45 min):** Realistic AI-authored
   PR with 4 seeded defects (authz gap, concurrency/race bug, weakened test
   assertion, unbounded cost/N+1).
3. **Systems, Evals & Cost Design (45 min):** Design a production AI workflow
   with deterministic/probabilistic boundaries, golden evals (ADLC), tiered
   cost routing, and OWASP Agentic guardrails.
4. **Product Taste, Agency & Mentorship (45 min):** Probe deleting bad
   prototypes, frontline user discovery, saying no to bloat, and coaching
   juniors.

### Leveling Signals (Junior → Staff)

| Competency | Junior / Early-Career | Mid-Level | Senior | Staff / Lead |
| :--- | :--- | :--- | :--- | :--- |
| **Verification & Code Ownership** | Explains every line & assumption in own AI-assisted PRs; writes deterministic tests; never rubber-stamps. | Builds self-verifying harnesses (`<5s` checks) for feature work; catches subtle edge cases in reviews. | Designs domain invariant tests, ADLC golden evals, and CI quality gates; prevents Failure Mode #3. | Establishes org-wide harness architecture, mechanical layer lints, and automated GC systems. |
| **Context & Compounding** | Follows `AGENTS.md` and shared Skills; updates fixtures after bug fixes. | Contributes clean docs, fixtures, and reusable prompts after every incident. | Authors shared Skills, `BrainLifts`, and templates that raise the whole squad ("town square"). | Architects company-wide ontology, MCP boundaries, and swappable factory primitives. |
| **Architecture & Economics** | Keeps PRs small and diff-bounded; respects existing layer boundaries. | Separates deterministic logic from LLM calls; uses structured outputs & caching. | Designs tiered model cascades, OIDC security isolation, and resilient fallback paths. | Drives Process Power workflow redesigns tied directly to P&L, margin, and p95/p99 quality. |
| **Judgment & Leverage** | Escalates ambiguity early; learns rapidly from senior pair-reviews. | Runs 2–3 parallel worktrees safely without sacrificing clarity. | Multiplies juniors via pair-review; enforces craft and pushes back on high-velocity slop. | Sets technical taste, eliminates wizard towers, and aligns leadership on outcome metrics. |

---

## Template 3: Living `AGENTS.md` & Repo Harness Starter Checklist

Keep root `AGENTS.md` (and tool-specific pointers if used) to **~80–120 lines**
acting as a **Map, Not a Manual**:

````markdown
# AGENTS.md — Repository Map

## 1. Mission & Non-Negotiables
- System purpose: [1–2 sentences]
- Architectural layers (strict forward-only): `schemas -> adapters -> services -> api`
- Hard safety rules: Never touch prod credentials; deterministic code for math & AuthZ.

## 2. Where Ground Truth Lives (Read Before Editing)
- Architecture & invariants: `docs/ARCHITECTURE.md`
- Domain quirks & postmortems (append-only): `docs/brainlift.md`
- Active execution plans & ADRs: `docs/decisions/`
- Repeatable workflows (Skills): `.agents/skills/`

## 3. Fast Local Verification Loop (Run Until Green Before Opening PR)
- Format & lint: `[command, target <5s]`
- Typecheck: `[command]`
- Fast unit + mocked integration tests: `[command]`
- Golden evals (when touching prompts/tools/routing): `[command]`

## 4. PR & Compounding Contract
- Start non-trivial changes in Plan Mode; lock schemas/interfaces before coding.
- Keep PRs small and diff-bounded; include an **Unresolved Assumptions** section.
- **Compound rule:** Every bug fix or review correction must add a regression test,
  linter rule, or `docs/brainlift.md` entry so the failure cannot recur.
````

### Repo Harness Readiness Checklist
- [ ] Root `AGENTS.md` is concise (<120 lines) and links to versioned `docs/`.
- [ ] App boots cleanly in isolated `git worktrees` with mocked external dependencies.
- [ ] Local lint/type/unit loop executes in `<10s` and is wired to agent hooks.
- [ ] Custom architecture linter enforces module boundaries with actionable fix messages.
- [ ] PR template mandates an **Unresolved Assumptions & Decisions** checklist.
- [ ] CI caps automated agent retries at **2 rounds** and gates on semantic invariant tests.
- [ ] Scheduled doc-gardening / code-GC job flags drift and dead abstractions weekly.
