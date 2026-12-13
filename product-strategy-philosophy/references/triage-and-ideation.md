# Triage, Root-Cause Elevation & Ideation Playbook (Mode 2)

Use this playbook whenever an engineer, APM, PM, or coding agent invokes this
skill to:
- Triage an incoming customer feature request, support escalation, or bug-as-
  feature
- Prioritize or filter roadmap candidates
- Review a PRD, RFC, UI mockup, or PR for strategic & taste alignment
- Brainstorm, research, or shape high-leverage new features from user pains

---

## Step 1: Context Loading (Avoid Context Bloat)

1. Read the PSP's **`INDEX.md`** (or top Quick-Ref of **`PSP.md`**) FIRST.
2. Follow its routing table to load only the files needed for this evaluation:
   - Always load: `02-anti-goals.md`, `04-principles-and-tradeoffs.md`, and
     relevant `decisions/PDR-*.md` files.
   - For feature triage & ideation: also load `01-north-star.md`,
     `03-users-and-jtbd.md`, and `07-assumptions-register.md`.
   - For UX/design/PR review or shaping: also load `05-taste-and-interaction.md`
     and `06-triage-and-roadmap.md`.
3. If the PSP is missing or too vague to make a clean call, **say so
   explicitly** — flag the gap in the PSP rather than inventing strategy out of
   thin air.

---

## Step 2: Feature Request Triage & Root-Cause Protocol

Run every incoming request through these 5 sequential gates before writing a
verdict:

### Gate 1: Abstraction Laddering (Escape the Bandaid)
Never evaluate a Level 0 ask at face value. Climb all four levels:
- **Level 0 (Literal Ask)**: Quote or summarize exactly what was requested.
- **Level 1 (Workflow Friction)**: What broke, slowed down, or forced a manual
  hack?
- **Level 2 (Core Job / Opportunity)**: Which Functional, Emotional, or Social
  job in `03-users-and-jtbd.md` does this map to? Which persona (or
  Anti-Persona) is asking?
- **Level 3 (Systemic Resolution)**: If we stepped back and solved Level 2 from
  first principles, what would the true systemic solution look like — vs. the
  requested bandaid?

### Gate 2: Boundary & Anti-Goal Check
- Does the requester match an **Anti-Persona**?
- Does fulfilling Level 0 (or even Level 2) violate an explicit **Anti-Goal**,
  **Non-Negotiable Guardrail**, or **Temptation Trap** in `02-anti-goals.md`?
- Does a prior **Product Decision Record (`decisions/PDR-*`)** already govern
  this exact pattern? Cite the PDR ID directly.

### Gate 3: Even-Over Trade-Off & North Star Alignment
- Does solving Level 2 materially advance the **North Star Outcome Metric** (or
  protect a Counter-Metric)?
- Check every relevant **Even-Over Principle** in
  `04-principles-and-tradeoffs.md`. If the request pulls *against* an Even-Over
  principle (e.g., adds configuration complexity where we chose zero-config
  defaults), call out the clash explicitly.

### Gate 4: Epistemic & Evidence Check
- How strong is the evidence behind this pain?
  - One loud anecdote / hypothetical edge case -> likely `NEEDS DISCOVERY` or
    `DEFER`.
  - Recurring validated pattern across primary users -> strong signal.
- Does this depend on any `[Hypothesis]` in `07-assumptions-register.md`? If
  so, specify the cheapest validation test before heavy build investment.

### Gate 5: Alternative Generation & Taste Shaping
If the underlying Level 2 opportunity is genuinely aligned:
- Generate **at least 2–3 distinct solution paths** (Opportunity Solution Tree
  discipline):
  1. **Subtractive / Default Fix**: Can we solve this by changing a default,
     removing friction, or deleting complexity instead of adding UI?
  2. **Systemic / North-Star Solution**: What architectural or workflow
     capability solves the whole class of problems cleanly?
  3. **Smallest High-Craft Slice**: What minimal version ships real value now
     without violating taste or creating throwaway debt?
- Attach concrete **Taste & Interaction Guardrails** from
  `05-taste-and-interaction.md` (applicable "This, Not That" rules, craft bars,
  and UX Smell Tests to avoid).

---

## Step 3: The 5-Way Verdict Taxonomy

Every triage evaluation MUST land on **exactly one** crisp verdict. Never hedge
with *"it depends"* without selecting a primary verdict and naming what would
flip it.

| Verdict | When to Issue | Required Next Action |
| :--- | :--- | :--- |
| **`REJECT (Anti-Goal)`** | Serves an Anti-Persona, crosses an Anti-Goal / Temptation Trap, or breaks a Non-Negotiable Guardrail — even after laddering up to Level 2. | Cite the exact Anti-Goal/PDR. Provide a respectful customer-facing explanation (and optional external workaround/partner tool). Do not backlog it. |
| **`REFRAME (Bandaid -> Root Cause)`** | The Level 2 pain is real and aligned, **but** the Level 0 ask is a bandaid, off-taste hack, or symptom patch that would create bloat/debt. | Reject the Level 0 literal ask; define the reframed Level 2 Opportunity; propose 2–3 higher-leverage systemic alternatives with Taste constraints. |
| **`DEFER (Aligned, Not Now)`** | Aligned with North Star and Primary User, no Anti-Goal violation, **but** lower leverage than current strategic priorities or premature for current stage. | State the explicit **Revisit Trigger** (what metric, milestone, or user signal promotes this from Defer to Active). |
| **`ACCEPT & SHAPE`** | Strong North Star alignment, validated Level 2 pain, passes Even-Over & Taste bars, and high leverage now. | Deliver a **Shaping Brief**: Problem statement, chosen systemic approach, explicit **Out-of-Scope / Anti-Scope** boundaries, concrete Taste/Interaction constraints, and Smell Test checklist for engineering. |
| **`NEEDS DISCOVERY`** | Intriguing signal, but the core user pain, frequency, or Level 2 job is unvalidated (`[Hypothesis]`) or conflicts with assumptions. | Specify 2–4 concrete discovery questions, telemetry queries, or lightweight prototype tests required to reach a decisive verdict within a fixed timebox. |

Use `./assets/triage-report-template.md` to format the output cleanly.

---

## Step 4: Proactive Ideation & Roadmap Brainstorming (Reverse Flow)

When the user asks to **brainstorm, research, or discover** the *next* roadmap
item (instead of reacting to an incoming request):

1. **Start from the Opportunity Space, Not Features**:
   - Pull the top unresolved pains, ugly workarounds, and emotional anxieties
     from `03-users-and-jtbd.md`.
   - Pull the highest-risk `[Hypothesis]` items and biggest gaps toward the
     Working Backwards vision in `01-north-star.md`.
   - Inspect current codebase/telemetry/customer tickets (if available) for
     friction points violating `05-taste-and-interaction.md` craft bars.
2. **Generate 3–5 Opportunity Themes** ranked by North Star leverage.
3. **For the Top 1–2 Opportunities, Propose Divergent Bets**:
   - **The Subtractive Bet** (remove steps, automate away a manual chore, kill
     a bad default)
   - **The Moment-of-Magic Bet** (a leapfrog capability that competitors can't
     or won't build because of their legacy model)
   - **The Craft / Multiplier Bet** (deepen the core daily loop for primary
     users)
4. **Self-Filter Every Idea Through the PSP**:
   - Explicitly show which Anti-Goals, Even-Over trade-offs, and UX Smell Tests
     each idea passes — and kill any brainstormed idea that fails them before
     recommending it.

---

## Step 5: Autonomous Agent Escalation Rules

When a **coding agent, engineer, or APM** applies the PSP autonomously, they
MUST **stop and escalate to the founder / product lead** if any of the
following occur:

1. **PSP Gap / Ambiguity**: Two Even-Over principles directly conflict and no
   PDR establishes precedence.
2. **Boundary Challenge**: A high-value customer or major strategic opportunity
   pressures an existing Anti-Goal or Non-Negotiable Guardrail.
3. **Core Conceptual Model Change**: The solution requires introducing a new
   top-level navigation concept, core database entity, or pricing/packaging
   boundary.
4. **High-Cost Unvalidated Bet**: Implementation exceeds a small experiment
   while resting on an unvalidated `[Hypothesis]`.
5. **Precedent Worth Recording**: A non-obvious `REJECT` or `REFRAME` decision
   was just made — propose drafting a new `decisions/PDR-NNN.md` so the team
   and future agents don't re-litigate it.
