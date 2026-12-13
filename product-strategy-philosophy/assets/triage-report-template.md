# Feature Triage, Root-Cause & Shaping Report Template

Use this standardized output format in **Mode 2 (APPLY)** when evaluating an
incoming customer feature request, stakeholder pitch, bug-as-feature, PR/RFC,
or roadmap candidate against a PSP.

---

````markdown
# PSP Triage Report: {{Short Request / Idea Title}}

- **Source**: {{Customer / Ticket / Internal / Issue Link}}
- **Requester Persona**: {{Primary Persona | Secondary Persona | Anti-Persona | Unknown}}
- **PSP Files Consulted**: {{e.g., INDEX.md, 02-anti-goals.md, 03-users-and-jtbd.md, 05-taste-and-interaction.md, PDR-002}}

---

## Verdict: `{{REJECT (Anti-Goal) | REFRAME (Bandaid -> Root Cause) | DEFER (Aligned, Not Now) | ACCEPT & SHAPE | NEEDS DISCOVERY}}`

> **Executive Summary (2–3 sentences)**: {{State the verdict, the root cause
> uncovered, and the concrete recommended path without hedging.}}

---

## 1. Abstraction Laddering (Moving Up Levels)
- **Level 0 — Literal Ask**: {{Exact feature/change requested}}
- **Level 1 — Workflow Friction / Symptom**: {{What broke or forced a manual hack}}
- **Level 2 — Core Job-to-be-Done**: {{Underlying Functional, Emotional, or Social job from `03-users-and-jtbd.md` — or note if it does NOT map to our user}}
- **Level 3 — Systemic Assessment**: {{Is Level 0 a bandaid? What systemic capability eliminates this entire class of friction — or why does Level 2 sit outside our North Star?}}

## 2. PSP Alignment & Boundary Check
- **North Star Impact**: {{Advances / Neutral / Dilutes — cite `01-north-star.md` metric & counter-metrics}}
- **Anti-Goal & Guardrail Check**: {{Pass / Violates — cite exact Anti-Goal, Anti-Persona, or Temptation Trap in `02-anti-goals.md`}}
- **Even-Over Trade-Offs**: {{Which principles from `04-principles-and-tradeoffs.md` apply, and which side wins?}}
- **Governing Precedents**: {{Cite matching `PDR-NNN` files, or note "No prior precedent"}}
- **Epistemic / Evidence Check**: {{`[Validated]` pain across multiple users, single anecdote, or dependent on an open `[Hypothesis]` (`A-XX`)?}}

## 3. Higher-Leverage Alternatives (Opportunity Solution Tree)
*(Include whenever the Level 2 opportunity is valid — even if Level 0 is reframed or deferred.)*

1. **Option A — Subtractive / Default Fix**: {{Can we solve this by removing friction or fixing a default without adding new UI/settings?}}
2. **Option B — Systemic / North-Star Solution**: {{Product-level solution that resolves the root cause cleanly.}}
3. **Option C — Smallest High-Craft Slice**: {{Minimal shippable slice that delivers value without violating taste or creating bandaid debt.}}

**Recommended Path**: {{Option X — and why it beats the literal Level 0 ask.}}

## 4. Actionable Next Steps (Tailored by Verdict)

*(Include ONLY the block matching the issued verdict:)*

- **If `REJECT (Anti-Goal)`**:
  - **Customer-Facing Response Draft**: {{Respectful, clear explanation of why we don't do this + suggested workaround/external tool}}
  - **Precedent Action**: {{Cite existing PDR, or propose logging `PDR-NNN`}}

- **If `REFRAME (Bandaid -> Root Cause)`**:
  - **Rejected Surface Ask**: {{What we will NOT build}}
  - **Reframed Opportunity**: {{The Level 2 problem to prioritize/shape instead}}
  - **Next Step**: {{Discovery / Shaping brief for Recommended Option}}

- **If `DEFER (Aligned, Not Now)`**:
  - **Why Not Now**: {{Higher-leverage priorities currently ahead of it}}
  - **Explicit Revisit Trigger**: {{Concrete metric, milestone, or user threshold that re-opens this}}

- **If `ACCEPT & SHAPE` (Engineering & Coding Agent Shaping Brief)**:
  - **Problem to Solve**: {{Crisp Level 2 statement}}
  - **Chosen Solution & Scope**: {{Concrete behavior}}
  - **Explicit Out-of-Scope / Anti-Scope**: {{What engineers/agents MUST NOT add}}
  - **Taste & Interaction Guardrails** (from `05-taste-and-interaction.md`):
    - Applicable "This, Not That" rules: {{...}}
    - Craft bars (latency, step ceiling, 5-state coverage): {{...}}
    - Smell Tests to verify before PR merge: {{...}}

- **If `NEEDS DISCOVERY`**:
  - **Unvalidated Assumption(s)**: {{Specific `[Hypothesis]` / `A-XX`}}
  - **Cheapest Validation Plan**: {{2–4 interview questions, telemetry queries, or prototype checks + timebox}}
  - **Decision Rule**: {{What result flips this to `ACCEPT` vs. `REJECT`}}

## 5. Escalation & Precedent Check
- **Requires Product Lead / Founder Escalation?**: `No` | `Yes — Reason: {{trigger}}`
- **Log as New `PDR-NNN`?**: `No (routine)` | `Yes — sets reusable precedent for {{pattern}}`
````
