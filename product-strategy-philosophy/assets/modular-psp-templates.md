# Modular PSP Directory Templates

Use these templates when generating a modular Product Strategy Philosophy
repository or directory (e.g., `docs/psp/`, `psp/`, or a standalone repo).

## Target Directory Layout

```text
<psp-root>/
├── INDEX.md                        # Agent Quick-Reference & Routing Guide (READ FIRST)
├── 01-north-star.md                # North Star, Working Backwards, Moment of Magic
├── 02-anti-goals.md                # What We Are NOT, Anti-Personas, Guardrails, Traps
├── 03-users-and-jtbd.md            # Personas, JTBD, Switching Forces, Workarounds, Pains
├── 04-principles-and-tradeoffs.md  # Even-Over Principles, Priority Stack, Root-Cause Rules
├── 05-taste-and-interaction.md     # This-Not-That, References, Craft Bars, Smell Tests
├── 06-triage-and-roadmap.md        # 5-Way Verdict Playbook, Escalation Rules, Ideation
├── 07-assumptions-register.md      # Epistemic Status Tracker & Open Strategic Questions
└── decisions/
    ├── PDR-000-template.md         # Product Decision Record template
    └── PDR-001-<slug>.md           # Seeded historical precedents
```

Replace all `{{placeholders}}` with concrete, product-specific content. Delete
any unfilled instructional comments before finalizing.

---

## File: `INDEX.md` (Agent Quick-Reference & Routing Guide)

````markdown
# {{Product Name}} — Product Strategy Philosophy (PSP)

> **For Coding Agents, Engineers & APMs**: Read this file FIRST (~2 min). Do
> not load every file blindly — use the **Routing Table** below to open only
> the deep sections needed for your task.
>
> **Last Updated**: {{YYYY-MM-DD}} | **Owner**: {{Name / Role}} | **Stage**: {{Pre-PMF / Growth / Scale}}

## 1. North Star (One Breath)
{{2–3 crisp sentences: who we serve, the core transformation we deliver, and
the North Star outcome metric.}} `[{{Validated | Conviction / Bet | Hypothesis}}]`

## 2. Top 5 Anti-Goals (Instant `REJECT` Boundaries)
1. **We are NOT {{Anti-Goal 1}}** — {{1-line rationale}}.
2. **We are NOT {{Anti-Goal 2}}** — {{1-line rationale}}.
3. **We are NOT {{Anti-Goal 3}}** — {{1-line rationale}}.
4. **We are NOT {{Anti-Goal 4}}** — {{1-line rationale}}.
5. **We are NOT {{Anti-Goal 5}}** — {{1-line rationale}}.

## 3. Core "Even-Over" Trade-Offs (Tie-Breakers)
- **{{Priority A}}** *even over* **{{Valuable Priority B}}**
- **{{Priority A}}** *even over* **{{Valuable Priority B}}**
- **{{Priority A}}** *even over* **{{Valuable Priority B}}**
- **{{Priority A}}** *even over* **{{Valuable Priority B}}**

## 4. Non-Negotiable Guardrails & UX Smell Tests
- **Never ship if**: {{Hard guardrail 1}}
- **Never ship if**: {{Hard guardrail 2}}
- **Stop & rethink if**: {{Top UX/bandaid smell test}}

## 5. Routing Table (Which File to Read When)

| If You Are Doing This... | Read These Files |
| :--- | :--- |
| **Triaging a customer feature request or bug-as-feature** | `02-anti-goals.md`, `03-users-and-jtbd.md`, `04-principles-and-tradeoffs.md`, `06-triage-and-roadmap.md`, `decisions/` |
| **Designing UI, copy, flows, or reviewing a frontend PR** | `05-taste-and-interaction.md`, `04-principles-and-tradeoffs.md` |
| **Scoping architecture or checking if a fix is a bandaid** | `04-principles-and-tradeoffs.md`, `02-anti-goals.md`, `01-north-star.md` |
| **Brainstorming or prioritizing next roadmap bets** | `01-north-star.md`, `03-users-and-jtbd.md`, `07-assumptions-register.md`, `06-triage-and-roadmap.md` |
| **Checking whether a claim is proven or a guess** | `07-assumptions-register.md` |
| **Checking past Yes/No/Reframe rulings** | `decisions/` (see index below) |

## 6. Key Precedents (Product Decision Records)
- [`PDR-001`](./decisions/PDR-001-{{slug}}.md): {{Verdict}} — {{1-line summary}}
- [`PDR-002`](./decisions/PDR-002-{{slug}}.md): {{Verdict}} — {{1-line summary}}
- [`PDR-003`](./decisions/PDR-003-{{slug}}.md): {{Verdict}} — {{1-line summary}}

## 7. Escalation Triggers (Stop & Ask Product Lead)
Escalate instead of guessing when a task:
- Reverses or bends an explicit Anti-Goal or Guardrail
- Introduces a new top-level navigation item, core data model entity, or pricing boundary
- Hits a direct clash between two Even-Over principles with no governing PDR
- Requires >{{timebox, e.g., 2 days}} of engineering on an unvalidated `[Hypothesis]`
````

---

## File: `01-north-star.md`

````markdown
# 01 — North Star & Product Goal

## The Core Thesis (Our Unfair Truth)
{{What fundamental truth about this problem space do we believe that
incumbents miss, ignore, or cannot act on without cannibalizing themselves?}}
`[{{Validated | Conviction / Bet | Hypothesis}}]`

## Working Backwards: The 3-Year Future
{{2–3 vivid paragraphs written from the perspective of a dream user 2–3 years
from now. Describe what ugly old workflow disappeared, what changed in their
day-to-day life, and why losing this product would feel unacceptable.}}

## The Moment of Magic
- **Trigger**: {{What brings the user into the product at that moment}}
- **User Action**: {{What minimal action they take}}
- **System Response**: {{What the product does that feels effortless/magical}}
- **Emotional Shift**: {{From [old pain/anxiety] -> to [new clarity/relief/mastery]}}

## Success & Counter-Metrics
| Metric Type | Metric Definition | Why It Matters | Status |
| :--- | :--- | :--- | :--- |
| **North Star Outcome** | {{Observable user value delivered}} | {{Proves real job completion}} | `[{{Tag}}]` |
| **Counter-Metric 1** | {{Quality / trust / craft guardrail}} | {{Prevents gaming the North Star}} | `[{{Tag}}]` |
| **Counter-Metric 2** | {{Complexity / latency / retention guardrail}} | {{Protects long-term health}} | `[{{Tag}}]` |
| **Explicit Vanity Metrics (Ignore)** | {{Metrics we refuse to optimize for}} | {{Why they mislead us}} | — |

## Strategic Bets (Next 12–24 Months)
1. **Bet 1 — {{Name}}** `[{{Tag}}]`: {{What we are betting on and why it compounds toward the North Star.}}
2. **Bet 2 — {{Name}}** `[{{Tag}}]`: {{...}}
3. **Bet 3 — {{Name}}** `[{{Tag}}]`: {{...}}
````

---

## File: `02-anti-goals.md`

````markdown
# 02 — Anti-Goals, Guardrails & Temptation Traps

Strategy is defined by what we **refuse** to build. Every item here represents
a **plausible, tempting** direction we intentionally reject.

## What {{Product Name}} Is NOT
1. **We are NOT {{Anti-Goal 1}}**
   - *Why people will ask for it*: {{Realistic user/sales trigger}}
   - *Why we say NO*: {{How it dilutes the North Star or harms primary users}}
   - *What we recommend instead*: {{Partner tool, workflow, or clean handoff}}
2. **We are NOT {{Anti-Goal 2}}**
   - *Why people will ask for it*: {{...}}
   - *Why we say NO*: {{...}}
   - *What we recommend instead*: {{...}}
*(List 5–7 crisp, realistic Anti-Goals.)*

## Anti-Personas (Who We Explicitly Do NOT Optimize For)
| Anti-Persona | What They Demand | Why Serving Them Hurts Our Primary User | Policy |
| :--- | :--- | :--- | :--- |
| **{{Archetype 1}}** | {{Features/controls}} | {{Complexity/speed/taste conflict}} | Politely decline / let churn |
| **{{Archetype 2}}** | {{...}} | {{...}} | {{...}} |

## Temptation Traps (Trojan Horses)
Features that look small and reasonable in isolation but trigger irreversible
product rot:
- **Trap 1: {{e.g., "Just add a checkbox in Settings"}}** — {{Why it compounds into unmaintainable configuration debt.}}
- **Trap 2: {{e.g., "Just add custom fields / generic reporting"}}** — {{Why it turns an opinionated product into a mediocre spreadsheet.}}

## Non-Negotiable Guardrails
Lines we do not cross for short-term revenue, growth hacks, or convenience:
- **{{Guardrail 1}}**: {{Specific boundary}}
- **{{Guardrail 2}}**: {{Specific boundary}}

## "Hell Yes / Hell No" 30-Second Boundary Tests
- **Instant `HELL NO`**: {{Binary litmus question 1}}
- **Instant `HELL NO`**: {{Binary litmus question 2}}
- **Instant `HELL YES`**: {{Binary litmus question 3}}
````

---

## File: `03-users-and-jtbd.md`

````markdown
# 03 — Users, Jobs-to-be-Done & Pains

## Primary Persona: {{Persona Name / Archetype}} `[{{Tag}}]`
- **Context & Reality**: {{Role, daily environment, tools open on screen, time pressure, incentives (what gets them praised vs. blamed).}}
- **Mental Model**: {{How they naturally conceptualize their work — vocabulary they use vs. jargon they hate.}}
- **Deepest Pains**:
  1. {{Pain 1 + frequency/severity}} `[{{Tag}}]`
  2. {{Pain 2 + frequency/severity}} `[{{Tag}}]`
- **Aspirations**: {{Who they want to become; what "great at my job / life" looks like to them.}}

### Current Hacks & Workarounds (Our Real Competition)
{{Describe the exact duct-tape stack they use today — e.g., spreadsheets +
Slack messages + manual copy-paste — and the exact moment it breaks.}}

### Jobs-to-be-Done (JTBD)
- **Functional Jobs**:
  - When {{situation}}, I want to {{action/capability}}, so I can {{concrete outcome}}. `[{{Tag}}]`
- **Emotional Jobs**:
  - Eliminate: {{anxiety / tedium / fear of looking foolish / overwhelm}}. `[{{Tag}}]`
  - Feel: {{calm / mastery / confidence / momentum}}. `[{{Tag}}]`
- **Social Jobs**:
  - Be seen by {{peers/boss/clients}} as {{desired perception}}. `[{{Tag}}]`

### Switching Forces
- **Push (Breaking Point)**: {{What makes status quo finally intolerable}} `[{{Tag}}]`
- **Pull (Magnetic Draw)**: {{What draws them toward us}} `[{{Tag}}]`
- **Anxiety (Friction to Adopt)**: {{What scares them about switching}} `[{{Tag}}]`
- **Habit (Status Quo Gravity)**: {{What reflexive behavior keeps them stuck}} `[{{Tag}}]`

## Secondary Persona(s) (Served Only When Aligned with Primary)
- **{{Persona}}**: {{Role, needs, and explicit rule: whenever Secondary conflicts with Primary, Primary wins.}}

## Verbatim Evidence & Quotes
> "{{Real user quote from interview, ticket, or feedback}}" — *{{Source / Context}}* `[Validated]`
````

---

## File: `04-principles-and-tradeoffs.md`

````markdown
# 04 — Strategic Principles, Even-Over Trade-Offs & Root-Cause Discipline

Every principle here passes the **Opposite Test** — a smart company could
reasonably choose the exact opposite, which is what makes our choice real.

## Core "Even-Over" Trade-Offs

### 1. {{Priority A}} *even over* {{Valuable Priority B}} `[{{Tag}}]`
- **In practice**: {{Concrete engineering/product behavior}}
- **What we willingly sacrifice**: {{Painful cost we accept}}
- **Revisit boundary**: {{Condition under which we'd re-examine this}}

### 2. {{Priority A}} *even over* {{Valuable Priority B}} `[{{Tag}}]`
- **In practice**: {{...}}
- **What we willingly sacrifice**: {{...}}
- **Revisit boundary**: {{...}}

*(Define 5–8 sharp Even-Over principles.)*

## Rank-Ordered Tie-Breaker Stack (Under Deadline Pressure)
When forces collide, resolve in this order:
1. **{{Rank 1, e.g., Data Integrity & Trust}}**
2. **{{Rank 2, e.g., Core Loop Speed & Craft}}**
3. **{{Rank 3, e.g., Opinionated Simplicity}}**
4. **{{Rank 4, e.g., Feature Breadth / Edge-Case Coverage}}**

## Moving Up Levels: Solutions, Not Bandaids
Never implement a Level 0 feature request as asked without climbing the ladder:
- **Level 0 (Ask)**: Literal feature/UI request
- **Level 1 (Friction)**: Broken workflow or symptom
- **Level 2 (Core Job)**: Underlying Opportunity in `03-users-and-jtbd.md`
- **Level 3 (Systemic Resolution)**: Product-level capability that kills the entire class of friction (or proves it belongs outside our scope)

### Our Domain's Bandaid Hall of Shame
| Common Bandaid Request | Why It's a Trap Here | Our Preferred Systemic Pattern |
| :--- | :--- | :--- |
| {{e.g., Export to CSV}} | {{Pushes core workflow back into spreadsheets}} | {{Fix the missing native view/shareable summary}} |
| {{e.g., Per-user config toggle}} | {{Multiplies test matrix & hides weak defaults}} | {{Make the default smart or infer from context}} |
````

---

## File: `05-taste-and-interaction.md`

````markdown
# 05 — Executable Taste, Craft & Interaction Standards

Taste is not a vibe — it is a set of checkable standards that engineers,
designers, and coding agents verify before shipping.

## "This, Not That" Contrast Pairs
| Area | THIS (Our Taste) | NOT THAT (Off-Brand / Sloppy) |
| :--- | :--- | :--- |
| **{{Actions / Destructive UX}}** | {{e.g., Instant action + undo toast}} | {{e.g., "Are you sure?" modal for reversible actions}} |
| **{{Defaults & Forms}}** | {{...}} | {{...}} |
| **{{Empty States}}** | {{...}} | {{...}} |
| **{{Copy & Errors}}** | {{...}} | {{...}} |
| **{{Navigation & Hierarchy}}** | {{...}} | {{...}} |

## Reference & Anti-Reference Products
### Emulate (And Specifically Why)
- **{{Product A}}** -> *Specifically*: {{exact mechanic/flow}} -> *Why*: {{principle it proves}}.
- **{{Product B}}** -> *Specifically*: {{...}} -> *Why*: {{...}}.

### Anti-References (Never Drift Toward)
- **{{Product X}}** -> *Specifically*: {{exact anti-pattern}} -> *Why*: {{rot it causes}}.
- **{{Product Y}}** -> *Specifically*: {{...}} -> *Why*: {{...}}.

## Quantified Craft & Interaction Bars
- **Latency & Perceived Speed**:
  - Local UI feedback: {{e.g., < 50ms / optimistic update}}
  - Primary view render: {{e.g., < 300ms p95}}
  - Long-running/AI tasks: {{e.g., stream partial progress within 500ms; always cancellable}}
- **Step & Cognitive Load Ceilings**:
  - Core daily action: {{e.g., <= 2 clicks or 1 keyboard shortcut}}
  - Progressive disclosure: {{e.g., <= 3 primary controls visible; secondary actions tucked behind contextual menus}}
- **Mandatory 5-State Completeness**: Every shipped view MUST handle:
  1. Ideal state
  2. Empty state (actionable, never dead text)
  3. Loading state (layout-stable skeleton/optimistic, no jarring flicker)
  4. Edge/Scale state (0 items, 10,000 items, long strings, narrow viewport)
  5. Error/Recovery state (blame-free message + preserved user input + clear retry/fix)
- **Voice & Microcopy**: {{3–4 concrete writing rules with examples.}}

## Emotional & Sensory Targets at Key Moments
| Moment | Target Feeling | Concrete Product Behavior Required |
| :--- | :--- | :--- |
| **First 60 Seconds** | {{e.g., Immediate orientation & momentum}} | {{e.g., Real value before settings/invite walls}} |
| **Core Daily Loop** | {{e.g., Quiet flow, effortless speed}} | {{e.g., Keyboard-first, zero modal interruptions}} |
| **Error / Failure** | {{e.g., Calm confidence, zero data loss}} | {{e.g., Plain explanation + 1-click recovery}} |
| **Power-User Flow** | {{e.g., Mastery & leverage}} | {{e.g., Discoverable shortcuts/batching without visual clutter}} |

## UX & Product Smell Tests (Stop-the-Line Red Flags)
Pause and redesign if a PR, mockup, or spec triggers ANY of these:
- [ ] Requires a tooltip, coachmark, or doc link to explain a core control
- [ ] Adds a settings toggle because the team couldn't pick a default
- [ ] Adds a new top-level navigation item for a secondary workflow
- [ ] Forces the user to copy/remember context across two screens
- [ ] Leaks internal database/architecture terminology into UI copy
- [ ] {{Product-specific smell test 1}}
- [ ] {{Product-specific smell test 2}}
````

---

## File: `06-triage-and-roadmap.md`

````markdown
# 06 — Triage, Prioritization & Roadmap Playbook

Operational runbook for coding agents, engineers, and APMs when evaluating
requests or shaping upcoming work.

## Step-by-Step Evaluation Protocol
1. **Ladder Up (Levels 0 -> 3)**: Translate the literal ask into friction, core
   JTBD, and systemic solution space before judging.
2. **Check Boundaries**: Test against `02-anti-goals.md` and `decisions/PDR-*`.
3. **Check Trade-Offs**: Test against `04-principles-and-tradeoffs.md`.
4. **Check Evidence**: Verify if the pain is `[Validated]` or `[Hypothesis]` in
   `07-assumptions-register.md`.
5. **Compare 2–3 Alternatives**: Always include a **subtractive/default**
   option and a **systemic** option before accepting a feature addition.
6. **Issue One Crisp Verdict**:
   - **`REJECT (Anti-Goal)`** — Out of bounds; explain clearly, do not backlog.
   - **`REFRAME (Bandaid -> Root Cause)`** — Pain is real, literal ask is wrong;
     propose systemic alternatives.
   - **`DEFER (Aligned, Not Now)`** — Fits philosophy, lower leverage right now;
     define an explicit **Revisit Trigger**.
   - **`ACCEPT & SHAPE`** — High leverage now; produce Shaping Brief with
     explicit Out-of-Scope boundaries and Taste guardrails from
     `05-taste-and-interaction.md`.
   - **`NEEDS DISCOVERY`** — Unvalidated assumption; define exact discovery
     check and timebox.

## Autonomy vs. Escalation Matrix
| Decision Type | Engineer / APM / Coding Agent Authority |
| :--- | :--- |
| Clear Anti-Goal / existing PDR match | Issue `REJECT` directly and cite PDR/Anti-Goal |
| Bandaid ask with obvious systemic reframe | Draft `REFRAME` + options for quick async approval |
| UI/UX polish or bug fix within Taste bars | Execute autonomously against `05-taste-and-interaction.md` |
| Bending an Anti-Goal or changing core data model | **STOP & ESCALATE** to Product Lead / Founder |
| Two Even-Over principles collide with no PDR | **STOP & ESCALATE** and propose a new PDR once resolved |
| Engineering effort >{{threshold}} on a `[Hypothesis]` | **STOP & ESCALATE** for discovery approval first |
````

---

## File: `07-assumptions-register.md`

````markdown
# 07 — Assumptions Register & Epistemic Tracker

Separates proven user truth from founder conviction and open hypotheses so
engineers and agents never mistake guesses for validated facts.

## Epistemic Legend
- **`[Validated]`**: Proven by observed behavior, interviews, telemetry, or
  shipped tests (source cited).
- **`[Conviction / Bet]`**: Deliberate strategic/taste bet held without proof
  yet — binding for execution until explicitly overturned via PDR.
- **`[Hypothesis]`**: Unproven assumption requiring lightweight validation
  before major engineering investment.
- **`[Invalidated]`**: Disproven by reality — kept here briefly to prevent
  re-running dead ideas.

## Active Register

| ID | Claim / Belief | Where Cited | Status | Evidence / Source | Falsification Signal (What Would Prove Us Wrong) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `A-01` | {{Claim}} | `01-north-star.md` | `[Validated]` | {{Interviews / metrics}} | {{Signal}} |
| `A-02` | {{Claim}} | `03-users-and-jtbd.md` | `[Conviction / Bet]` | Founder conviction | {{What evidence would force a rethink}} |
| `A-03` | {{Claim}} | `01-north-star.md` | `[Hypothesis]` | None yet | {{Cheap test + threshold}} |

## Open Strategic Questions
1. **{{Question 1}}** — *Impact if wrong*: {{...}} | *Next validation step*: {{...}}
2. **{{Question 2}}** — *Impact if wrong*: {{...}} | *Next validation step*: {{...}}
````

---

## File: `decisions/PDR-000-template.md`

````markdown
# PDR-{{NNN}}: {{Short Title of Decision}}

- **Date**: {{YYYY-MM-DD}}
- **Verdict**: `REJECT (Anti-Goal)` | `REFRAME (Bandaid -> Root Cause)` | `DEFER (Aligned, Not Now)` | `ACCEPT & SHAPE` | `NEEDS DISCOVERY` | `AMENDMENT`
- **Status**: `Active` | `Superseded by PDR-XXX`
- **Trigger / Request**: {{What customer ask, internal pitch, or market event prompted this?}}

## Abstraction Ladder
- **Level 0 (Literal Ask)**: {{...}}
- **Level 1 (Workflow Friction)**: {{...}}
- **Level 2 (Core Job)**: {{...}}
- **Level 3 (Systemic Assessment)**: {{...}}

## Decision & Rationale
{{Clear statement of what we decided to do — and what we explicitly refused to
do. Cite the exact PSP sections: Anti-Goals, Even-Over Trade-Offs, Users/JTBD,
and Taste bars.}}

## Alternatives Considered
1. **{{Option 1}}**: {{Why rejected}}
2. **{{Option 2}}**: {{Why chosen or rejected}}

## Precedent Rule (For Future Agents & Engineers)
> **Rule of thumb**: Whenever future requests look like {{pattern}}, apply
> {{this decision/reframe}} unless {{explicit revisit condition}}.
````

---

## Optional: `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` Integration Snippet

Offer to add this lightweight pointer to the product repository's `AGENTS.md`,
`CLAUDE.md`, or `GEMINI.md` so coding agents automatically consult the PSP:

````markdown
## Product Strategy Philosophy (PSP)
Before proposing features, triaging issues, changing UX flows, or adding
settings/configuration, read [`{{path/to/psp}}/INDEX.md`]({{path/to/psp}}/INDEX.md)
and follow its routing table.
- Never implement a Level 0 feature request blindly as a bandaid — ladder up to
  the root cause first.
- Enforce the Anti-Goals, Even-Over trade-offs, Taste standards, and UX Smell
  Tests documented in the PSP.
- Escalate if a task conflicts with an Anti-Goal, introduces a new top-level
  concept, or invests heavy effort in an unvalidated `[Hypothesis]`.
````
