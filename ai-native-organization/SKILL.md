---
name: ai-native-organization
description: >-
  Full-lifecycle AI-Native Organization architecture, engineering, and
  transformation skill. Use when the user wants to assess an organization's AI
  maturity (beyond seat counts), design an AI-native operating model or org
  topology (CoE, Hub-and-Spoke, Forward-Deployed Engineers, flat pods), build an
  AI-native engineering harness (AGENTS.md, BrainLifts, Skills, MCP, Compound
  Engineering, closed-loop self-verification, background agents, ADLC evals),
  redesign workflows for Process Power, create a 30/60/90-day AI transformation
  roadmap, establish Default-Yes governance and system-level agent security
  (OIDC, sandboxes, OWASP Agentic, ISO 42001/EU AI Act/NIST AI RMF), manage AI
  FinOps and token unit economics, design AI-native hiring/leveling rubrics and
  junior mentorship, set outcome-aligned metrics (DORA + SPACE + code survival),
  or benchmark decisions against 25+ real-world company playbooks and cautionary
  tales.
---

# AI-Native Organization

Architect, transform, and operate an **AI-Native Organization** — one where
human judgment, software harnesses, shared context, and autonomous agents are
designed together from first principles so that velocity, quality, and business
outcomes **compound** rather than decay into slop or theater.

Being AI-native is **not** buying chat/autocomplete seats, running isolated
pilots, or issuing fear-based mandates. Its operational test is concrete:
**does every cycle of work permanently upgrade the organization's shared
context, verification harnesses, and end-to-end workflows — and show up in
durable business outcomes rather than vanity adoption metrics?**

---

## Operating Modes

Identify which mode the user needs (or combine modes when asked for an
end-to-end strategy):

1. **ASSESS (Maturity Audit & Anti-Pattern Diagnosis)**
   - Diagnose where an org or engineering team sits on the **5-Step AI Adoption
     Maturity Ladder** by *observed behavior*, never by license counts.
   - Surface hidden bottlenecks (review capacity, weak CI, context evaporation,
     wizard towers, prompt-only guardrails, vanity metrics).
   - Read `./references/org-design-culture-and-talent.md` and
     `./references/governance-finops-and-metrics.md`.
   - Output using `./assets/maturity-assessment-template.md`.

2. **ARCHITECT (Engineering Harness, Software Factory & Context Layer)**
   - Design repo/platform harnesses: concise `AGENTS.md`/`CLAUDE.md` maps,
     versioned `BrainLifts`, Skills, permissioned MCP servers, centralized LLM
     proxy, closed-loop self-verification, parallel `git worktrees`,
     deterministic blueprints for unattended background agents, and ADLC
     regression loops.
   - Read `./references/engineering-and-harness-playbook.md` and
     `./references/governance-finops-and-metrics.md`.
   - Output concrete architecture specs and/or the harness checklist from
     `./assets/governance-and-hiring-templates.md`.

3. **TRANSFORM (Operating Model, Process Power & 30/60/90-Day Roadmap)**
   - Select the right org topology (Centralized CoE, Hub-and-Spoke, Embedded
     Forward-Deployed Engineers, or Flat Pods), separate **Phase 1 (Adoption)**
     from **Phase 2 (Process Power Transformation)**, design hybrid human-AI
     workflows, and build an executable rollout plan.
   - Read `./references/org-design-culture-and-talent.md`,
     `./references/engineering-and-harness-playbook.md`, and
     `./references/company-case-studies.md`.
   - Output using `./assets/transformation-roadmap-template.md`.

4. **GOVERN, FUND & MEASURE (Security, FinOps, Compliance & KPIs)**
   - Establish Default-Yes legal/ZDR policies, hard system-level agent
     isolation (OIDC identity, dev/prod separation, OWASP LLM & Agentic Top 10),
     regulatory mapping (EU AI Act, ISO/IEC 42001, NIST AI RMF), bifurcated AI
     FinOps (generous dev leverage vs. tiered production unit economics), and
     DORA + SPACE + code survival + P&L metrics.
   - Read `./references/governance-finops-and-metrics.md`.
   - Output using `./assets/governance-and-hiring-templates.md`.

5. **HIRE, LEVEL & BENCHMARK (Talent Strategy & Executive Advisory)**
   - Rewrite hiring loops to test the "trust gap" (verification, eval design,
     systems judgment, cost awareness), restructure junior onboarding against
     review starvation, or brief executives/boards with real-world company
     precedents and cautionary tales.
   - Read `./references/org-design-culture-and-talent.md` and
     `./references/company-case-studies.md`.
   - Output using `./assets/governance-and-hiring-templates.md` or a structured
     executive memo citing specific company precedents.

---

## Seven Non-Negotiable Principles

### 1. Measure Behaviors and Outcomes, Never Seats or Vanity Activity
95% license adoption produces 0% organizational velocity when teams only bolt
autocomplete onto legacy workflows. Never celebrate prompt counts, token
leaderboards, or custom-bot counts in isolation. Track **production code
survival rate**, **change failure / revert rate**, **cycle time**, **p95/p99
tail resolution quality**, and **direct business/P&L outcomes**.

### 2. Redesign for Process Power, Not 20% Faster Legacy Steps
Speeding up an unchanged workflow is a floor raiser. When drafting, research,
synthesis, or integration becomes 10–100× cheaper and faster, **reorder the
workflow itself** — move work earlier in the funnel, parallelize previously
serial steps, and design explicitly for **Hybrid Human-AI strengths** (automate
repetitive toil; keep humans where empathy, taste, trust, and high-stakes
judgment create the moat).

### 3. Harness Engineering & Closed-Loop Verification Beat Raw Prompting
LLMs are the first engineering material with variance. Never stop at "output
generated." Give every agent a **closed verification loop** (types, linters,
unit/integration tests, browser/API E2E checks, golden evals), a **concise
repo map** (`AGENTS.md` ~100 lines pointing to versioned `docs/`), and
**mechanical boundary enforcement** whose errors teach the agent how to fix
violations.

### 4. Compound Every Lesson Into Permanent Organizational Memory
Ad-hoc chat prompting evaporates when the tab closes. Practice **Compound
Engineering (`Plan → Work → Review → Compound`)** and the **Agent Development
Life Cycle (`ADLC: no fix without a test`)**: every bug, bad production
transcript, or PR review correction becomes a permanent regression test,
linter rule, `BrainLift` entry, or shared Skill. Remember the boundary:
**`AGENTS.md` onboards, Skills describe repeatable workflows, MCP tools act.**

### 5. Enforce Safety at the System Layer, Never the Prompt Layer
Never rely on polite prompt instructions ("please do not touch production") to
protect data or systems. Security and compliance must be enforced by **hard
infrastructure boundaries**: isolated sandboxes, separate dev/prod databases,
short-lived **OIDC agent identities** with least-privilege scopes, zero
production-write secrets in coding environments, read-only plan modes, and
deterministic approval gates for irreversible actions.

### 6. Bifurcate AI FinOps: Fund Developer Leverage, Engineer Runtime Economics
There is a ~4,500× price spread between the cheapest production models and
frontier reasoning models. Treat the two spend pools oppositely:
- **Developer/Builder Tokens:** Invest generously; penny-pinching $500–$1,000/mo
  per engineer to save peanuts while capping a 20–100%+ lift is false economy.
- **Production Runtime Tokens:** Ruthlessly engineer unit economics — default to
  deterministic code ($0) → calibrated classifiers/small models → fast LLMs →
  frontier fallbacks, paired with prompt caching, structured I/O, and per-outcome
  cost metering.

### 7. Enablement + Clarity Beat Fear Mandates — Pull Wizards Into the Town Square
Fear-driven shock mandates and clumsy "AI replaces people" framing destroy
trust, trigger performative compliance, and bleed institutional knowledge.
Pair unmistakable executive clarity with **Default-Yes legal/tooling**,
**Jevons Paradox growth framing** (faster experts clear backlogs and unlock new
markets rather than merely shrinking), all-hands hackathons, and systematically
moving top-5% AI power users out of the **"wizard tower"** into the **"town
square"** via shared templates and skills.

---

## 5-Step AI Adoption Maturity Ladder (Behavioral Quick-Ref)

| Step | Stage | Agent Scale | Human Role | Primary Bottleneck | Unlock Lever |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **0** | **Gated (Legacy)** | 0 agents | Manual executor | Legal/security defaults to "no"; no approved proxy; token penny-pinching. | Default-Yes ZDR policy + centralized LLM proxy + funded builder token budgets. |
| **1** | **Assisted** | ~1 agent | Pair programmer | Human attention reading every line; ephemeral chat prompts that evaporate. | Plan Mode first + concise `AGENTS.md` map + automated lint/type/test self-verification. |
| **2** | **Parallel Orchestrator** | 5–10 agents | Tech Director | PR review throughput; cross-stream coherence; junior judgment starvation. | `git worktrees` isolation + diff-bounded PRs + unresolved-assumptions checklists + automated pre-review. |
| **3** | **Supervised Autonomy** | 50–100 loops | Factory Architect | Trust, silent semantic bugs passing weak CI, eval coverage, gate throughput. | Deterministic blueprints + isolated sandboxes + max 2 CI rounds + ADLC golden evals + Compound Skills + GC agents. |
| **4** | **Full AI-Native Org** | Org-wide Company Brain | Intent & Taste Leader | Product taste, Process Power redesign, cross-org governance & unit economics. | Unified internal MCP harness + ontology/permissions layer so Engineering, Product, GTM, and Ops co-build safely. |

---

## Quick Decision Routing

Use this matrix before recommending an intervention:

| Organization Signal / Symptom | Diagnose As | Primary Reference to Load |
| :--- | :--- | :--- |
| High seat adoption, flat shipping velocity | Assistant Theater (Step 1 stall) | `engineering-and-harness-playbook.md` |
| PR backlog exploding; seniors burned out reviewing | Review Bottleneck & Bifurcation | `org-design-culture-and-talent.md` |
| AI PRs pass CI yet cause subtle prod incidents | Weak Verification / Semantic Bug Gap | `engineering-and-harness-playbook.md` |
| AI bill exploding without clear ROI | Unmanaged Token Spread / No FinOps | `governance-finops-and-metrics.md` |
| Legal/Infosec blocking every AI initiative | Step 0 Gating / Missing System Guardrails | `governance-finops-and-metrics.md` |
| Only 5% of team gets huge gains; 95% stuck | Wizard Tower Syndrome | `org-design-culture-and-talent.md` |
| Pilots look cool in demos, never reach prod | Last-Mile / Missing FDE + Ontology | `org-design-culture-and-talent.md` & `company-case-studies.md` |
| Executives debating mandates vs. culture / layoffs | Change Management & Hybrid Design | `company-case-studies.md` & `org-design-culture-and-talent.md` |
| Codebase drifting into bloated duplicate abstractions | Missing Harness Lints & GC Agents | `engineering-and-harness-playbook.md` |

---

## Working Protocol (All Modes)

1. **Gather Ground Truth First:** Before prescribing playbooks, inspect any
   available workspace artifacts (org chart, `AGENTS.md`, CI config, ADRs,
   metrics, policies) or ask 4–6 targeted diagnostic questions:
   - Org size, industry, and regulatory constraints (SOC 2, HIPAA, PCI, EU AI Act, etc.)
   - Current maturity signals (how code/work actually ships today, not seat counts)
   - Primary bottleneck (adoption, review, quality, cost, security/legal, or workflow redesign)
   - Target business outcome (cycle time, margin, conversion, resolution rate, revenue/employee)
2. **Name Trade-Offs Explicitly:** Challenge vanity goals, "dark factory" hype
   without verification, and "replace all humans" cost-cutting. Highlight where
   taste, customer learning, and human judgment must stay in the loop.
3. **Anchor Advice in Concrete Mechanisms & Precedents:** Pair every strategic
   recommendation with (a) an executable artifact/ritual, (b) a failure mode it
   prevents, and (c) at least one real-world company precedent (success or
   cautionary tale) from `./references/company-case-studies.md`.
4. **Separate Horizon 1 from Horizon 2:** Never recommend Step 3–4 autonomous
   fleets to a Step 0–1 org. Sequence unlocks strictly by bottleneck.

---

## Bundled Resources

Load only what the current mode requires:

- **Engineering & Harness Mechanics:** [`./references/engineering-and-harness-playbook.md`](./references/engineering-and-harness-playbook.md) — The 12 universal techniques, Harness Engineering, Compound Engineering, 11 Software Factory primitives, ADLC, deterministic blueprints, and Process Power workflow redesign.
- **Org Design, Culture & Talent:** [`./references/org-design-culture-and-talent.md`](./references/org-design-culture-and-talent.md) — Org topologies (CoE, Hub-and-Spoke, FDE, Flat Pods), change management, hiring/leveling rubrics, junior-to-senior pipeline, and the 8 AI-native anti-patterns.
- **Governance, FinOps & Metrics:** [`./references/governance-finops-and-metrics.md`](./references/governance-finops-and-metrics.md) — Bifurcated AI FinOps & unit economics, system-level agent security (OIDC, sandboxes, OWASP LLM & Agentic Top 10), regulatory compliance (EU AI Act, ISO 42001, NIST AI RMF), and DORA + SPACE + code survival metrics.
- **Real-World Precedents:** [`./references/company-case-studies.md`](./references/company-case-studies.md) — 25 distilled 2025–2026 company playbooks and cautionary tales indexed by pattern, plus 18 primary founder/engineering sources.
- **Templates & Scorecards:**
  - [`./assets/maturity-assessment-template.md`](./assets/maturity-assessment-template.md) — Behavioral maturity audit scorecard & bottleneck tree.
  - [`./assets/transformation-roadmap-template.md`](./assets/transformation-roadmap-template.md) — 30/60/90-day & 6–12 month transformation plan + Process Power canvas.
  - [`./assets/governance-and-hiring-templates.md`](./assets/governance-and-hiring-templates.md) — Default-Yes AI policy charter, agent security checklist, hiring/leveling rubric, and repo harness starter checklist.
