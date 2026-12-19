# AI-Native Organization Maturity Assessment

> **Organization:** `[Organization / Team Name]`  
> **Assessment Date:** `[YYYY-MM-DD]`  
> **Scope:** `[Whole Company / Engineering / Product & GTM / Specific BU]`  
> **Rule:** Score strictly by *observed daily behaviors and verified production
> outcomes* — never by software licenses purchased or stated executive intent.

---

## 1. Executive Summary

- **Overall Behavioral Maturity Step:** `[Step 0 / Step 1 / Step 2 / Step 3 / Step 4]`
- **Primary Binding Bottleneck:** `[e.g., Legal/Proxy Gating | Weak CI/Self-Verification | PR Review Overload | Wizard Tower | Unbounded Token Spend | Legacy Workflow Order]`
- **Highest-Leverage Next Unlock (30-Day Priority):** `[Single concrete unlock]`
- **Biggest Risk If Left Unaddressed:** `[e.g., Silent semantic bugs passing weak CI | Senior reviewer burnout | Shadow AI leaks]`

---

## 2. Eight-Dimension Behavioral Scorecard (0–4 Scale)

Score each dimension from **0 (Legacy/Gated)** to **4 (Full AI-Native)**:

| Dimension | Score (0–4) | Observed Evidence (What Actually Happens Today) | Bottleneck Preventing Next Step |
| :--- | :---: | :--- | :--- |
| **1. Access, Legal & AI Gateway** | `[ ]` | `[Approved ZDR LLM proxy? Uncapped dev tokens? Default-Yes vs. Shadow AI?]` | `[ ]` |
| **2. Repo Context & Memory** | `[ ]` | `[Concise ~100-line AGENTS.md map? Versioned docs/BrainLifts? Shared Skills?]` | `[ ]` |
| **3. Verification & Evals (ADLC)** | `[ ]` | `[<5s local lints/types? Mocked integration tests? Golden CI evals? "No fix without test"?]` | `[ ]` |
| **4. Multi-Agent & Background Scale** | `[ ]` | `[git worktrees? Background Slack/ticket → PR agents? Max 2 CI rounds? GC agents?]` | `[ ]` |
| **5. Security & System Guardrails** | `[ ]` | `[Isolated sandboxes? OIDC agent identities? Zero prod-write creds in dev? OWASP Agentic checks?]` | `[ ]` |
| **6. Process Power & Hybrid UX** | `[ ]` | `[Workflows reordered around 100× cheaper steps? Clear human escape hatch?]` | `[ ]` |
| **7. Culture, Diffusion & Talent** | `[ ]` | `[Top-5% wizards sharing into town square? Hiring tests trust gap? Junior pairing?]` | `[ ]` |
| **8. FinOps & Outcome Metrics** | `[ ]` | `[Cost per outcome tracked? Tiered runtime cascade? Code survival + p95/p99 tail CSAT tracked?]` | `[ ]` |

### Scoring Anchor Guide
- **0 (Gated):** Blocked by legal/procurement, unapproved shadow AI, or zero shared tooling.
- **1 (Assisted):** Individuals use chat/autocomplete ad-hoc; context evaporates; manual line-by-line review.
- **2 (Parallel Orchestrator):** Shared `AGENTS.md` + local self-verification + parallel worktrees + diff-bounded PRs with unresolved assumptions.
- **3 (Supervised Autonomy):** Deterministic blueprints, isolated sandboxes, background agents, ADLC golden evals, Compound Engineering skills, mechanical layer lints, automated GC.
- **4 (Full AI-Native Org):** Unified internal MCP/ontology harness used safely across Engineering, Product, GTM, and Ops; core business motions redesigned for Process Power; P&L and code survival tracked continuously.

---

## 3. Anti-Pattern Red-Flag Checklist

Check every trap currently active in the organization:

- [ ] **Mandate Without Enablement:** Top-down pressure without approved proxy, training, or growth framing.
- [ ] **Assistant Theater (95% Adoption, 0% Velocity):** High seat utilization, flat lead time/cycle time.
- [ ] **Vibe Coding Into Production:** AI-generated code shipping without typed contracts, semantic tests, or evals.
- [ ] **Klarna Over-Correction:** Average CSAT hides degraded p95/p99 complex escalations; humans cut too aggressively.
- [ ] **Review Overload & Junior Starvation:** Seniors drowned in massive AI PRs; juniors rubber-stamping code they cannot explain.
- [ ] **Context Evaporation / Bloated Rules:** Lessons lost in closed chats or buried in stale 1,000-line rule files.
- [ ] **Prompt-Only Guardrails:** Production safety relies on system prompt instructions instead of IAM/sandbox isolation.
- [ ] **Vanity Metrics & Wizard Tower:** Leadership tracks prompts/GPTs/tokens while top 5% hoard workflows in isolation.

---

## 4. Sequenced Unlock Plan

| Horizon | Target Step | Concrete Deliverable | Owner | Success Metric (Non-Vanity) |
| :--- | :---: | :--- | :--- | :--- |
| **Days 1–30** | `[Step X → Y]` | `[Remove binding bottleneck #1]` | `[Role/Name]` | `[e.g., <5s local verify; 80%+ weekly behavioral adoption]` |
| **Days 31–60** | `[Step Y → Z]` | `[Ship Process Power pilot + ADLC evals]` | `[Role/Name]` | `[e.g., Cycle time -50%; code survival >85%]` |
| **Days 61–90** | `[Step Z+]` | `[Compound skills + town-square diffusion]` | `[Role/Name]` | `[e.g., Median eng lift matches top quartile; P&L KPI]` |
