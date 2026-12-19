# Single-File PSP Template (`PSP.md`)

Use this compact template when the product is early-stage, tightly scoped, or
the user prefers a single portable document over a multi-file directory. Keep
it sharp, dense, and scannable; once it exceeds ~400–500 lines or accumulates
5+ Product Decision Records, offer to split it into the modular directory
structure (`./modular-psp-templates.md`).

---

````markdown
# {{Product Name}} — Product Strategy Philosophy (PSP)

> **For Coding Agents, Engineers & APMs**: Read Section 0 (Quick-Ref) first.
> Use this document to filter feature requests, avoid bandaids, shape UX
> craft, and make In/Out decisions without guessing.
>
> **Last Updated**: {{YYYY-MM-DD}} | **Owner**: {{Name}} | **Stage**: {{Stage}}
> **Epistemic Tags**: `[Validated]` = proven by evidence | `[Conviction / Bet]` = deliberate founder bet | `[Hypothesis]` = unproven, test before heavy build | `[Invalidated]` = disproven, kept briefly to prevent re-running dead ideas.

---

## 0. Agent Quick-Reference (Read First)
- **North Star**: {{2 sentences max}} `[{{Tag}}]`
- **Top Anti-Goals (Instant `REJECT`)**:
  1. NOT {{Anti-Goal 1}}
  2. NOT {{Anti-Goal 2}}
  3. NOT {{Anti-Goal 3}}
- **Top Even-Over Trade-Offs**:
  - **{{A}}** *even over* **{{B}}**
  - **{{A}}** *even over* **{{B}}**
  - **{{A}}** *even over* **{{B}}**
- **Stop & Escalate If**: Bending an Anti-Goal, changing core conceptual/data
  model, clashing Even-Over rules, or spending >{{timebox}} on a `[Hypothesis]`.

---

## 1. North Star & Working Backwards
- **Our Unfair Truth**: {{Core thesis incumbents miss or won't act on}} `[{{Tag}}]`
- **3-Year Future Narrative**: {{1–2 vivid paragraphs from the user's POV}}
- **The Moment of Magic**: {{Trigger -> Action -> System Response -> Emotional Shift}}
- **North Star Outcome Metric**: {{Observable user value}} | **Counter-Metrics**: {{Quality/trust guardrails}}

---

## 2. Anti-Goals, Anti-Personas & Temptation Traps
- **What We Are NOT** (plausible things we refuse):
  - **NOT {{Anti-Goal 1}}**: {{Why people ask + why we refuse + alternative}}
  - **NOT {{Anti-Goal 2}}**: {{...}}
  - **NOT {{Anti-Goal 3}}**: {{...}}
- **Anti-Personas**: {{Who we refuse to optimize for and why}}
- **Temptation Traps**: {{Small "Trojan horse" asks that cause product rot}}
- **Non-Negotiable Guardrails**: {{Lines we never cross}}

---

## 3. Users, Jobs-to-be-Done & Pains
- **Primary User**: {{Context, daily reality, incentives, mental model}} `[{{Tag}}]`
- **Current Workarounds**: {{Exact duct-tape stack they use today & where it breaks}} `[{{Tag}}]`
- **Jobs-to-be-Done**:
  - *Functional*: {{...}} `[{{Tag}}]`
  - *Emotional*: Eliminate {{pain}}; feel {{aspiration}}. `[{{Tag}}]`
  - *Social*: Be seen as {{...}}. `[{{Tag}}]`
- **Switching Forces**: Push: {{...}} | Pull: {{...}} | Anxiety: {{...}} | Habit: {{...}}

---

## 4. Even-Over Trade-Offs & Root-Cause Discipline
| Priority A (Wins) | Even Over Priority B (Sacrificed) | Practical Behavior | Tag |
| :--- | :--- | :--- | :--- |
| **{{A}}** | {{B}} | {{Concrete rule}} | `[{{Tag}}]` |
| **{{A}}** | {{B}} | {{Concrete rule}} | `[{{Tag}}]` |
| **{{A}}** | {{B}} | {{Concrete rule}} | `[{{Tag}}]` |

- **Abstraction Laddering Mandate**: Never build a Level 0 ask as a bandaid.
  Climb: `Level 0 (Ask)` -> `Level 1 (Friction)` -> `Level 2 (Core Job)` ->
  `Level 3 (Systemic Resolution)`.
- **Bandaid Hall of Shame**: {{Top 3 recurring bandaid patterns here & systemic alternatives}}

---

## 5. Concrete Taste & Interaction Standards
- **"This, Not That" Pairs**:
  - **THIS**: {{Concrete pattern}} — **NOT THAT**: {{Off-brand pattern}}
  - **THIS**: {{Concrete pattern}} — **NOT THAT**: {{Off-brand pattern}}
  - **THIS**: {{Concrete pattern}} — **NOT THAT**: {{Off-brand pattern}}
- **References**: Emulate {{Product -> exact behavior -> why}} | Avoid {{Product -> exact anti-pattern -> why}}
- **Quantified Craft Bars**: Latency {{...}} | Step ceiling {{...}} | 5-State Completeness (Ideal/Empty/Loading/Edge/Error)
- **Key Moment Targets**: First 60s {{...}} | Core Loop {{...}} | Error Recovery {{...}} | Power-User Flow {{...}}
- **UX Smell Tests (Stop-the-Line)**:
  - [ ] Needs a tooltip/doc to explain a core control
  - [ ] Adds a setting toggle to dodge picking a default
  - [ ] Adds top-level nav for a secondary workflow
  - [ ] {{Product-specific smell test}}

---

## 6. Triage Verdicts & Decision Precedents
Every incoming request receives one verdict:
`REJECT (Anti-Goal)` | `REFRAME (Bandaid -> Root Cause)` | `DEFER (Aligned, Not Now + Trigger)` | `ACCEPT & SHAPE (+ Constraints & Out-of-Scope)` | `NEEDS DISCOVERY (+ Test)`

### Precedent Log (Real Past Calls)
| ID | Ask / Situation | Verdict | Governing Rule / Precedent Takeaway |
| :--- | :--- | :--- | :--- |
| `PDR-001` | {{Request}} | `REJECT` | {{Anti-Goal/principle cited + takeaway}} |
| `PDR-002` | {{Request}} | `REFRAME` | {{Laddered up from X to systemic Y}} |
| `PDR-003` | {{Request}} | `ACCEPT & SHAPE` | {{Why yes + taste constraints applied}} |

---

## 7. Assumptions Register (Epistemic Tracker)
| ID | Claim | Status | Evidence / Falsification Test |
| :--- | :--- | :--- | :--- |
| `A-01` | {{Claim}} | `[Validated]` | {{Source}} |
| `A-02` | {{Claim}} | `[Conviction / Bet]` | {{What would overturn this}} |
| `A-03` | {{Claim}} | `[Hypothesis]` | {{Cheapest test to run}} |
````
