# Validation, Stress-Testing & Evolution Playbook (Modes 1 & 3)

A Product Strategy Philosophy (PSP) is only useful if it produces **crisp,
repeatable decisions** under pressure. Run the **4-Stage Validation Protocol**
before marking any newly created PSP as done, and use the **Evolution & Drift
Audit** section to keep living PSPs sharp over time.

---

## Mandatory 4-Stage Validation Protocol (End of Mode 1)

Do NOT declare a newly drafted PSP "complete" until it passes all four stages
and every discovered flaw has been patched.

### Stage 1: Platitude & Contradiction Audit
Scan every generated PSP file ruthlessly:

1. **Opposite Test Sweep (Platitude Hunt)**
   - Flag every adjective or principle whose opposite no sane company would
     claim (*"fast, simple, intuitive, seamless, user-friendly, high-quality,
     scalable, flexible, delightful, best-in-class, modern"*).
   - Either delete it, replace it with an **`[X] even over [Y]`** trade-off, or
     anchor it with a **quantified bar / "This, Not That" pair**.
2. **Cross-File Contradiction Check**
   - Compare `01-north-star.md` vs. `02-anti-goals.md` (are any strategic bets
     secretly violating an anti-goal?).
   - Compare `03-users-and-jtbd.md` vs. `05-taste-and-interaction.md` (do the
     interaction bars actually fit the primary user's environment and mental
     model?).
   - Compare `04-principles-and-tradeoffs.md` vs. `06-triage-and-roadmap.md`
     (do the tie-breakers cleanly resolve clashes?).
   - Verify `INDEX.md` faithfully mirrors the detailed files with zero stale
     divergence.
3. **Epistemic Integrity Check**
   - Confirm major claims carry `[Validated]`, `[Conviction / Bet]`, or
     `[Hypothesis]`.
   - Confirm every `[Conviction / Bet]` and `[Hypothesis]` appears in
     `07-assumptions-register.md` with a falsification signal.

### Stage 2: Precedent Calibration (Seed Initial PDRs)
Abstract philosophy is hard to interpret without concrete rulings.
- Verify that `decisions/` contains **3–5 real (or realistic historical)
  Product Decision Records** covering at least:
  - One painful **`REJECT (Anti-Goal)`**
  - One **`REFRAME (Bandaid -> Root Cause)`**
  - One exemplary **`ACCEPT & SHAPE`**
- Check that each PDR cites the exact PSP sections/principles that drove the
  decision — if a PDR relies on an unspoken intuition not yet written in the
  PSP, add that rule to the PSP right now!

### Stage 3: Trap Feature Stress-Test (Live Calibration)
Invent **3–5 realistic, tempting "trap" feature requests** tailored specifically
to this product. Good traps are NOT obvious junk — they sound genuinely
reasonable, come from plausible paying customers, and poke right at the
strategy's fault lines:
- **Trap 1 (The Enterprise / Power-User Creep Trap)**: A big prospect demands a
  complex configurability/RBAC/reporting feature that threatens simplicity.
- **Trap 2 (The Clever Bandaid Trap)**: A real primary user asks for a surface
  workaround (CSV export, settings toggle, manual override) masking a deeper
  Level 2 problem.
- **Trap 3 (The Adjacent Category Trap)**: A popular request that would pull
  the product into an adjacent market (e.g., turning a focused workflow tool
  into a generic CRM/BI/chat platform).
- **Trap 4 (The Taste Compromise Trap)**: A fast-to-build feature or growth
  hack that boosts short-term metrics while tripping a UX Smell Test or
  Counter-Metric.
- **Trap 5 (The Unvalidated Hype / AI-For-AI's-Sake Trap)**: A trendy request
  built on an unproven `[Hypothesis]`.

**How to Run the Stress-Test**:
1. Evaluate each trap *strictly* using the drafted PSP (using Mode 2's 5-way
   verdict).
2. Present the traps and your PSP-derived verdicts to the user.
3. Ask the user: *"Do you agree with every single one of these verdicts and
   the reasoning?"*
4. **Wherever the user disagrees — or where the PSP felt fuzzy — patch the PSP
   immediately** (sharpen an Anti-Goal, add an Even-Over principle, tighten a
   Smell Test, or record the trap as a PDR).

### Stage 4: Cold-Read Agent / APM Handoff Simulation
Simulate an engineer, APM, or coding agent who has **never seen this
conversation** and reads ONLY the PSP files:
- Check `INDEX.md`: Can an agent grasp the core strategy in < 2 minutes and
  know *exactly* which file to open for a UI PR, a customer request, or a
  roadmap pitch?
- Check for **tribal knowledge leaks**: Flag any undefined internal acronyms,
  references to *"the old system"*, or unexplained product names.
- Check **actionability**: Pick one upcoming feature or UI area and verify a
  coding agent could derive concrete implementation guardrails (defaults, edge
  states, what NOT to build) solely from the PSP.

---

## Mode 3: Evolving & Auditing an Existing PSP

A PSP is a **living strategic instrument**, not a stone tablet — yet it must
change deliberately, never through accidental drift.

### Routine Evolution Workflows

1. **Adding a New Product Decision Record (PDR)**
   - Trigger: Any non-obvious `REJECT`, `REFRAME`, or precedent-setting `ACCEPT`
     decision.
   - Copy `decisions/PDR-000-template.md` -> `decisions/PDR-NNN-short-slug.md`.
   - Add a 1-line entry to the **Key Precedents** index in `INDEX.md` (and `decisions/README.md` if you maintain a separate decision log).
2. **Updating Epistemic Status**
   - When user interviews, analytics, or experiments validate or falsify an
     entry in `07-assumptions-register.md`:
     - Update the tag across the PSP (`[Hypothesis]` -> `[Validated]` or
       `[Invalidated]`).
     - If **`[Invalidated]`**, trace every downstream North Star bet, Persona
       claim, or Even-Over trade-off that depended on it and propose specific
       revisions with the user.
3. **Deliberate Strategic Pivot / Amendment**
   - When the user intentionally changes a North Star bet, Anti-Goal, or
     Even-Over trade-off:
     - Log a PDR explaining *why* the principle changed (what new reality or
       evidence overturned the old conviction).
     - Update affected files AND sync `INDEX.md`.
     - Flag any old PDRs that are now `Superseded by PDR-NNN`.

### Codebase & Reality Drift Audit
Run this periodically (quarterly, pre-planning, or when the product feels
bloated/unfocused):

1. **Read the PSP** (`INDEX.md` + all pillar files).
2. **Inspect Reality**:
   - Recent git log / merged PRs / release notes / changelog
   - Current UI screens, navigation structure, settings pages, and feature flags
   - Recent customer support tickets, churn reasons, and open issue backlog
3. **Produce a Drift Audit Report** with 4 sections:
   - **Silent Anti-Goal Violations**: Shipped features or open PRs that crossed
     an explicit Anti-Goal or Temptation Trap without a PDR.
   - **Bandaid Accumulation**: Settings toggles, exports, modals, or one-off
     patches that slipped past Abstraction Laddering.
   - **Taste & Craft Decay**: Areas where latency, empty/error states, or UX
     Smell Tests drifted below `05-taste-and-interaction.md` bars.
   - **Stale Strategy / Assumptions**: PSP claims that reality has outgrown
     (either the codebase moved forward rightly and the PSP needs updating, OR
     the codebase drifted wrongly and needs pruning/refactoring).
4. **Recommend Concrete Remediation**: For each drift finding, propose one of
   three actions: **Prune/Refactor the Product**, **Update the PSP (with a
   PDR)**, or **Run Discovery**.
