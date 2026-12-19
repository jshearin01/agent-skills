---
name: product-strategy-philosophy
description: >-
  Full-lifecycle Product Strategy Philosophy (PSP) skill. Use when the user wants
  to create a deeply opinionated Product Strategy Philosophy document or
  repository (North Star, Anti-Goals, Users/JTBD, Even-Over Trade-offs,
  Concrete Taste & Interaction Standards, Triage Rubric, Assumptions Register,
  and Product Decision Records), evolve or audit an existing PSP for platitudes,
  contradictions, or drift, OR apply an existing PSP to triage customer feature
  requests, elevate symptoms to root causes (avoiding bandaids), make In/Out
  decisions, shape designs, or brainstorm aligned roadmap features. Designed so
  coding agents, engineers, and APMs can consume the PSP autonomously.
---

# Product Strategy Philosophy (PSP)

Build, maintain, and apply a **Product Strategy Philosophy (PSP)** — an
uncompromising, decision-grade source of truth that aligns founders, product
managers, engineers, and coding agents on **what the product exists to do, what
it refuses to be, how it must feel, and how to turn raw requests into systemic
solutions rather than bandaids**.

A PSP is **not** marketing copy, a feature wish list, or a collection of
platitudes. Its test of quality is operational: **given a tempting, ambiguous
customer request, can an engineer, APM, or coding agent read the PSP and make
the right In/Out/Reframe call and design trade-off without guessing?**

---

## Operating Modes

Identify which mode the user needs (or ask if ambiguous):

1. **CREATE** — Author a new PSP document or modular repository from scratch.
   - Read `./references/discovery-and-interview.md` and
     `./references/frameworks-and-taste.md`.
   - Choose structure adaptively (default: modular directory/repo; single-file
     `PSP.md` for early-stage or compact products) using
     `./assets/modular-psp-templates.md` or
     `./assets/single-file-psp-template.md`.
   - Before declaring completion, execute the full 4-stage validation in
     `./references/audit-and-validation.md`.
2. **APPLY (Triage, Root-Cause Elevation & Ideation)** — Use an existing PSP to
   evaluate a feature request, bug-as-feature, PR/RFC, or roadmap idea, OR to
   brainstorm/research new high-leverage features aligned with the North Star.
   - Read the target PSP's `INDEX.md` (or `PSP.md`) first, then pull only the
     relevant PSP sub-files.
   - Follow `./references/triage-and-ideation.md` and output using
     `./assets/triage-report-template.md`.
3. **EVOLVE & AUDIT** — Update an existing PSP when strategy shifts, record new
   Product Decision Records (PDRs), update assumption confidence tags, or audit
   an existing PSP against shipped reality for drift, platitudes, and
   contradictions.
   - Read `./references/audit-and-validation.md`.

---

## Non-Negotiable Principles (All Modes)

### 1. Act as a Rigorous Sparring Partner
Never rubber-stamp vague strategy. Actively challenge platitudes, expose hidden
trade-offs, and refuse to accept goals without matching Anti-Goals.
- **The Opposite Test**: If a principle's opposite is something no sane company
  would endorse (e.g., *"fast, intuitive, reliable, clean UI, empowers users"*),
  reject it and force a sharp, falsifiable replacement.
- **Even-Over Discipline**: Express strategic priorities as painful choices
  between two *good* things: **`[X] even over [Y]`** (e.g., *"Zero-config
  defaults even over deep power-user configurability"*).

### 2. Move Up Levels — Solutions, Not Bandaids
Customers and stakeholders usually report **solutions** (*"Add a CSV export
button"*) or **local symptoms**, not root causes. Always run **Abstraction
Laddering** before accepting or rejecting a request:
- **Level 0 (Ask)**: What did they literally ask for?
- **Level 1 (Friction)**: What workflow breakdown or pain triggered the ask?
- **Level 2 (Core Job)**: What underlying Job-to-be-Done (functional, emotional,
  social) are they trying to accomplish?
- **Level 3 (Systemic Resolution)**: Does solving Level 2 belong inside our
  North Star? If yes, what systemic capability eliminates the whole class of
  pain instead of bolting on a bandaid? If no, which Anti-Goal rules it out?

### 3. Epistemic Honesty (Separate Truth from Conviction from Guess)
Never present unvalidated founder assumptions as proven user research. Tag
every major strategic, user, and market claim with one of three statuses:
- **`[Validated]`** — Backed by observed user behavior, interviews, tickets,
  telemetry, or shipped experiments (cite the source).
- **`[Conviction / Bet]`** — Deliberate founder/product taste or strategic bet
  held without proof yet; treat as binding for execution unless revisited.
- **`[Hypothesis]`** — Unproven belief that needs discovery before committing
  major engineering investment.

Track all `[Conviction / Bet]` and `[Hypothesis]` items in the **Assumptions
Register** (`07-assumptions-register.md` or the corresponding section of
`PSP.md`) with clear falsification signals.

### 4. Make Taste Executable
Coding agents and junior engineers cannot execute adjectives like *"delightful"*
or *"premium."* Every taste principle must be anchored by concrete mechanisms:
- **"This, Not That"** UI/copy/workflow contrast pairs.
- **Reference & Anti-Reference products** (specifically *what* to emulate or
  avoid and *why*).
- **Quantified craft bars** (latency targets, step/click ceilings, empty/error
  state mandates, progressive disclosure rules).
- **Emotional & sensory targets** at key moments (first 60 seconds, core loop,
  error recovery, power-user flow).
- **UX & product smell tests** (explicit red flags that trigger a design stop).

### 5. Optimize for Agent & Human Consumability
A massive monolithic prose doc causes context bloat and gets ignored.
- Every modular PSP **must** include an `INDEX.md` (Agent Quick-Reference &
  Routing Guide, kept concise) summarizing the North Star, top Anti-Goals,
  core Even-Over trade-offs, hard guardrails, and a **"Read This File When..."**
  routing table.
- Offer to add a lightweight pointer snippet to the repo's `AGENTS.md`,
  `CLAUDE.md`, or `GEMINI.md` so coding agents automatically consult the PSP
  during triage, architecture, and UI work.

---

## Mode 1: CREATE Workflow (Summary)

Follow `./references/discovery-and-interview.md` in sequence:

1. **Context & Structure Alignment**
   - Determine target location (inside an existing product repo like `docs/psp/`,
     or a dedicated PSP repository) and format:
     - **Modular Directory (Default)**: `INDEX.md`, `01-north-star.md` through
       `07-assumptions-register.md`, plus `decisions/PDR-000-template.md` and
       initial PDRs.
     - **Single-File (`PSP.md`)**: For early-stage or tightly scoped products,
       preserving all pillars + Quick-Ref header + Precedents table.
   - Identify product domain (B2B SaaS, Dev Tools/Infra, Consumer/High-Craft,
     AI-Native, or Hybrid) to select adaptive interview probes.
2. **Evidence-First Discovery (Before Asking What Already Exists)**
   - Inspect available workspace files (codebase, README, docs, architecture,
     issue backlogs).
   - Ingest any user-provided feedback (support tickets, interview notes,
     feature request lists, PRDs).
   - Optionally research competitors and category norms to clarify deliberate
     differentiation vs. table stakes.
   - Present a crisp **Discovery Brief** summarizing what you observed, what
     looks contradictory, and where the biggest gaps are.
3. **Phased Sparring Interview (6 Focused Rounds)**
   - Never dump all questions at once. Conduct focused phases (see
     `./references/discovery-and-interview.md`), synthesizing after each round
     and pushing back on platitudes or dodged trade-offs:
     1. North Star, Working Backwards & Moment of Magic
     2. Deep User Dossier (Personas, Anti-Personas, JTBD, Workarounds, Pains,
        Aspirations)
     3. Anti-Goals, Guardrails & Temptation Traps
     4. Even-Over Trade-Offs & Root-Cause Philosophy
     5. Concrete Taste, Interaction Bars & Smell Tests
     6. Decision Precedents (Real Past Yes/No/Reframe Calls) & Triage Rules
4. **Draft the PSP Artifacts**
   - Generate files from `./assets/modular-psp-templates.md` (or
     `./assets/single-file-psp-template.md`).
   - Populate epistemic tags (`[Validated]`, `[Conviction / Bet]`,
     `[Hypothesis]`) and the Assumptions Register.
   - Seed 3–5 real Product Decision Records (`decisions/PDR-001-...`) from the
     user's actual history.
5. **Mandatory 4-Stage Validation & Calibration**
   - Execute every stage in `./references/audit-and-validation.md`:
     1. **Platitude & Contradiction Audit**
     2. **Precedent Calibration (PDR Check)**
     3. **Trap Feature Stress-Test** (3–5 realistic, tempting borderline asks)
     4. **Cold-Read Agent/APM Handoff Simulation**
   - Patch every ambiguity exposed during stress-testing before finalizing.

---

## Mode 2: APPLY Workflow (Summary)

Follow `./references/triage-and-ideation.md` whenever evaluating a request,
reviewing a design/PR, or brainstorming roadmap items:

1. **Load Context Selectively**: Read `INDEX.md` (or `PSP.md`) first, then load
   only the PSP files relevant to the task (typically Anti-Goals, Users/JTBD,
   Principles/Trade-offs, Taste, and related PDRs).
2. **Ladder Up the Problem**: Deconstruct the request from Level 0 (Ask) to
   Level 3 (Systemic Resolution) using Opportunity-before-Solution discipline.
3. **Run Boundary & Taste Checks**: Check Anti-Goals, Anti-Personas, Even-Over
   trade-offs, existing PDR precedents, and UX Smell Tests.
4. **Issue a Crisp 5-Way Verdict** (using `./assets/triage-report-template.md`):
   - `REJECT (Anti-Goal)`
   - `REFRAME (Bandaid -> Root Cause)`
   - `DEFER (Aligned, Not Now)`
   - `ACCEPT & SHAPE (Aligned + Constraints)`
   - `NEEDS DISCOVERY (Unvalidated Assumption)`
5. **Deliver Actionable Engineering/Design Guidance**: Include higher-leverage
   alternatives, concrete Taste/Interaction guardrails, explicit Out-of-Scope
   boundaries, and whether this decision should be immortalized as a new PDR.

---

## Mode 3: EVOLVE & AUDIT Workflow (Summary)

Follow `./references/audit-and-validation.md` when maintaining an existing PSP:

- **Record a New PDR**: Whenever a non-obvious In/Out/Reframe call is made,
  append a `PDR-NNN` so future agents inherit the precedent.
- **Update Epistemic Tags**: Promote `[Hypothesis]` -> `[Validated]` (or mark
  `[Invalidated]` and trigger strategic review of dependent sections).
- **Quarterly / Milestone Drift Audit**: Compare the PSP against recent commits,
  shipped features, open issues, and customer complaints to surface silent
  scope creep, bandaid accumulation, or outdated convictions.

---

## Bundled References & Templates

Read these on demand rather than all at once:

- `./references/discovery-and-interview.md` — Evidence-first discovery
  checklist, 6-phase sparring interview guide, anti-platitude pushback tactics,
  and domain-adaptive probes (B2B, Dev Tools, Consumer, AI-Native).
- `./references/frameworks-and-taste.md` — Detailed guides for Working
  Backwards, JTBD & Switching Forces, Even-Over Trade-offs, Abstraction
  Laddering, Opportunity Solution Trees, and Executable Taste frameworks.
- `./references/triage-and-ideation.md` — Operational playbook for Mode 2:
  5-way verdict criteria, bandaid detection, feature brainstorming/research
  against the PSP, and coding-agent escalation rules.
- `./references/audit-and-validation.md` — The 4-stage validation gate for new
  PSPs plus Mode 3 evolution, PDR governance, and codebase drift audits.
- `./assets/modular-psp-templates.md` — Ready-to-instantiate templates for the
  modular PSP directory (`INDEX.md`, `01`–`07`, `PDR-000-template.md`, and
  `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` pointer snippet).
- `./assets/single-file-psp-template.md` — Compact single-file `PSP.md`
  template for smaller or early-stage products.
- `./assets/triage-report-template.md` — Structured decision memo template for
  triage, root-cause elevation, and shaping.
