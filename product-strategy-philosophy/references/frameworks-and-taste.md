# Product-Thinking Frameworks & Executable Taste Reference

Use this reference during **CREATE** (to turn raw insights into rigorous PSP
sections) and **APPLY** (to apply these mental models consistently). Keep the
resulting PSP written in plain, vivid language — use these frameworks as
**structural discipline**, never as MBA buzzword soup.

---

## 1. Working Backwards & The Moment of Magic

Anchor the North Star in lived user reality rather than corporate mission
statements.

- **Future Narrative (Press Release / User Story Style)**: Write 2–3 tight
  paragraphs describing the world 2–3 years from now as seen through the user's
  eyes: what painful old reality is gone, what they do now, and why they would
  fight anyone who tried to take the product away.
- **The Moment of Magic**: Specify the exact trigger, user action, system
  response, and emotional shift in a concrete 60-second scenario.
- **North Star Outcome Metric**: Name the single observable behavior that
  measures *value delivered to the user* (not engagement vanity metrics). Pair
  it with 1–2 **Counter-Metrics** (guardrails that stop teams from gaming the
  North Star at the expense of quality, trust, or craft).

---

## 2. Jobs-to-be-Done (JTBD) & Switching Forces

Capture *why* users hire or fire the product across all three dimensions:

1. **Functional Job**: The objective task, transformation, or output they need
   done (*"Ship a compliant audit report without losing a week of engineering
   time"*).
2. **Emotional Job**: How they want to feel — and what negative emotion they
   want eliminated (*"Stop feeling anxious that I missed a silent regression"*).
3. **Social Job**: How they want to be seen by peers, leadership, or customers
   (*"Look like the sharpest, most proactive operator in the Monday review"*).

### The Four Switching Forces
Documenting these prevents building features nobody will switch for:
- **Push (Status Quo Pain)**: What breaking point makes their current hack
  unbearable?
- **Pull (Magnetic Vision)**: What compelling new capability draws them to us?
- **Anxiety (Fear of New)**: What makes switching feel risky (migration pain,
  learning curve, vendor lock-in, team resistance)?
- **Habit (Inertia of Old)**: What comfortable reflexes keep them clinging to
  spreadsheets, email, or the incumbent?

### Current Workarounds (Goldmine for Root-Cause Design)
Always document the exact duct-tape stack users currently maintain. Every manual
step in their workaround reveals a latent job — and tells you what mental model
they already carry in their head.

---

## 3. Anti-Goals, Guardrails & "Hell Yes / Hell No" Tests

Strategy is defined as much by what you **refuse** to do as by what you pursue.

- **Explicit Anti-Goals**: Must be *plausible* things people will actually ask
  for. Never list absurd non-goals (*"We are not a video game"* for a payroll
  app). List painful, realistic exclusions (*"We are NOT a full general-purpose
  BI tool; we will not build custom SQL chart builders even when enterprise
  prospects ask"*).
- **Anti-Personas**: Specific user archetypes whose needs directly conflict
  with our primary user's simplicity, speed, or workflow. State explicitly:
  *"When [Anti-Persona] asks for [X], we let them churn or recommend [Tool Y]
  rather than bending the product."*
- **Temptation Traps**: Document the recurring "Trojan horse" requests that look
  innocent in isolation (one checkbox, one tab, one integration) but compound
  into product rot.
- **"Hell Yes / Hell No" Boundary Tests**: Binary litmus questions an engineer
  or agent can answer in 30 seconds:
  - *Hell No*: "Does this require adding a global settings page to resolve an
    opinionated UX choice?"
  - *Hell Yes*: "Does this collapse a recurring 5-step user workaround into an
    invisible default?"

---

## 4. "Even-Over" Trade-Off Principles

Every strategic principle MUST pass the **Opposite Test**:
> Flip the principle to its opposite. Could a smart, successful company build a
> great product around the opposite?
> - If **NO** -> It's a platitude. Delete or rewrite it.
> - If **YES** -> It's a real strategic choice. Format it as **Even-Over**.

### Format
> **`[Priority A]` even over `[Valuable Priority B]`**
> - **What this means in practice**: Concrete product/engineering behavior.
> - **What we sacrifice**: The real cost we willingly accept (who might be
>   annoyed and why that's okay).
> - **Boundary / Exception**: The threshold where we revisit the trade-off.

### Example Transformations
- *Bad (Platitude)*: "We prioritize speed and ease of use."
- *Good (Even-Over)*: **"Zero-config sensible defaults even over granular
  workflow customization."**
  - *In practice*: New workspaces work out of the box with one opinionated
    status flow; we do not expose custom state-machine editors.
  - *What we sacrifice*: Large orgs with bespoke 14-stage approval processes
    will reject us. We accept that loss to keep day-1 setup under 3 minutes and
    avoid configuration debt.

---

## 5. Abstraction Laddering & Opportunity Solution Trees (OST)

Prevent **feature factory** behavior and **bandaid engineering** by separating
the *Opportunity Space* (user problems/needs) from the *Solution Space*
(features/UI).

### The 4-Level Abstraction Ladder
Whenever a feature request, bug-as-feature, or stakeholder idea arrives, climb
the ladder BEFORE evaluating or designing:

```text
Level 3: SYSTEMIC / NORTH-STAR RESOLUTION
  ^  "What architectural or product-level change eliminates this whole class
  |   of friction — or reveals this job belongs outside our product?"
  |
Level 2: CORE JOB-TO-BE-DONE (Opportunity Space)
  ^  "What outcome is the user fundamentally trying to achieve?"
  |
Level 1: WORKFLOW FRICTION / SYMPTOM
  ^  "What broke, felt slow, or forced a manual workaround?"
  |
Level 0: RAW FEATURE REQUEST (Solution Space — Usually a Bandaid)
     "Add a button / toggle / export / modal to do X."
```

### Bandaid Signatures (Red Flags)
A proposed feature is almost certainly a **bandaid** if:
- It asks for an **escape-hatch export** (CSV/PDF/copy-all) because the product
  fails to answer a question natively.
- It asks for a **settings toggle or preference** to resolve a broken default.
- It asks for **manual bulk-edit tools** when the upstream process shouldn't
  have created messy state in the first place.
- It asks for **notifications/reminders** to compensate for an unintuitive or
  hidden workflow.
- It solves **one loud customer's exact internal org chart** instead of the
  underlying universal workflow.

### Opportunity Solution Tree Discipline
Before committing to a single solution, map:
`North Star Outcome` -> `Target Opportunity (Level 2 Pain/Job)` -> `3 Distinct
Candidate Solutions` (including at least one **minimal/subtractive** option
and one **systemic/rethought** option). Never evaluate a single solution in a
vacuum ("should we build X?"). Always compare against alternatives ("what is
the highest-leverage way to solve Opportunity O?").

---

## 6. Executable Taste & Interaction Standards

Make craft concrete enough that an engineer or coding agent can audit their own
PR against the PSP.

### Five Required Pillars of Concrete Taste

1. **"This, Not That" Contrast Pairs**
   Concrete, unambiguous comparisons across UI, copy, workflow, and defaults:
   - *This*: Inline undo toast after instant delete.
     *Not That*: Blocking "Are you sure you want to delete?" confirmation modal
     for reversible actions.
   - *This*: Smart empty state pre-populated with a realistic one-click sample
     or direct primary action.
     *Not That*: Blank screen with gray text saying "No items found."
   - *This*: Plain human verbs ("Share link", "Pause sync").
     *Not That*: Internal schema jargon ("Toggle sync_enabled boolean flag").

2. **Reference & Anti-Reference Products**
   - **Emulate**: `[Product]` -> *specifically* `[exact interaction/behavior]`
     -> *because* `[why it aligns with our user & taste]`.
   - **Avoid**: `[Product]` -> *specifically* `[exact anti-pattern]` ->
     *because* `[what rot it introduces]`.

3. **Quantified Craft & Interaction Bars**
   Turn taste into checkable constraints:
   - **Latency / Feel**: e.g., local interactions < 50ms (optimistic UI);
     primary view render < 300ms; long operations stream progress with clear
     cancel/resume.
   - **Step & Choice Ceilings**: e.g., primary daily action <= 2 clicks or 1
     shortcut; forms never ask for optional metadata upfront; progressive
     disclosure for advanced options.
   - **State Completeness**: Every screen/component must intentionally design
     all 5 states: *Ideal, Empty, Loading, Partial/Edge (1,000 items or super
     long strings), and Error/Recovery*.
   - **Copy & Tone Bar**: Concrete voice rules (concise, blame-free errors that
     state what happened + next action, zero marketing fluff inside the app).

4. **Emotional & Sensory Targets for Key Moments**
   Specify the intended user emotion and product behavior at 4 moments:
   - **First 60 Seconds**: Orientation, time-to-first-value, zero dead ends.
   - **Core Repetitive Loop**: Rhythm, speed, keyboard flow, zero ceremony.
   - **Error / Failure Recovery**: Calm clarity, preserved user work, obvious
     recovery path.
   - **Power-User Flow**: Discoverable accelerators (shortcuts, batching,
     command palette, composability) without cluttering novice surfaces.

5. **UX & Product Smell Tests (Stop-the-Line Red Flags)**
   If a design, PRD, or coding-agent PR triggers any smell test, pause and
   rethink before shipping:
   - *"We need a tooltip, onboarding tour, or help doc to explain a core
     control."*
   - *"We added a checkbox/setting because we couldn't agree on the right
     default."*
   - *"We added a new top-level navigation item for a secondary workflow."*
   - *"The user has to remember information from Screen A to act on Screen B."*
   - *"We exposed an internal technical constraint as a user-facing concept."*
