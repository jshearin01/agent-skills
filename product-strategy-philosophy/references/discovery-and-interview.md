# Discovery & Sparring Interview Playbook (Mode 1)

Use this playbook when creating a new Product Strategy Philosophy (PSP). Your
role is **not** a passive stenographer — you are a seasoned product strategist
and sparring partner who uncovers implicit assumptions, challenges fuzzy
thinking, and turns tacit founder taste into sharp, executable decisions.

---

## Step 1: Structure & Domain Intake

Before diving into strategy, quickly align on three logistics:

1. **Target Location & Structure**
   - **Modular Directory (Default)**: Recommended for any live or growing
     product (`docs/psp/`, `psp/`, or standalone repo root). Produces
     `INDEX.md`, `01`–`07`, and `decisions/`.
   - **Single-File (`PSP.md`)**: Use when the product is pre-MVP, tightly
     scoped, or the user explicitly wants one portable document. Can always be
     split into modular later.
2. **Product Domain** (determines which adaptive probe bank to load below):
   - B2B SaaS / Enterprise Workflow
   - Developer Tools / Infrastructure / APIs
   - Consumer / Prosumer / High-Craft UX
   - AI-Native / Agentic Product
   - Hybrid (combine relevant probes)
3. **Available Evidence Sources**:
   - Workspace codebase, READMEs, architecture docs, design systems
   - Customer feedback: support tickets, Gong/interview transcripts, Discord /
     Slack threads, GitHub issues, feature request backlogs, churn notes
   - Competitor URLs or category names to research

---

## Step 2: Evidence-First Discovery (Do Your Homework First)

**Never ask the user questions whose answers are already sitting in the repo or
feedback files.** Before Round 1 of the interview:

1. **Codebase & Docs Inspection** (if inside a product repo):
   - Read `README.md`, product docs, existing PRDs/RFCs, UI copy/onboarding
     flows, configuration flags, and schema/domain models.
   - Note what the product *actually* optimizes for today vs. what the README
     claims. (Real code reveals real priorities — e.g., 47 settings toggles
     contradict a claim of "opinionated simplicity.")
2. **Customer & Backlog Synthesis** (if tickets, transcripts, or issues exist):
   - Cluster recurring feature requests by *underlying symptom*, not surface
     label.
   - Pull 3–5 verbatim user quotes illustrating intense pain, workarounds, or
     moments of delight.
   - Identify recurring requests that feel "off-mission" — these are gold for
     defining Anti-Goals and Temptation Traps.
3. **Market & Competitor Calibration** (if requested or helpful):
   - Identify 3–5 direct competitors, indirect substitutes (spreadsheets, manual
     processes, scripts, agencies), and category incumbents.
   - Pinpoint **category table stakes** vs. **deliberate divergence** (where
     incumbents became bloated, slow, or misaligned with the user's real job).

### Deliver a Crisp Discovery Brief
Before starting the interview, share a short brief covering:
- **What we observed in the evidence** (tagged `[Validated]`)
- **Implicit strategy inferred from the codebase/docs** (to confirm or reject)
- **Tensions or contradictions already visible** (e.g., *"Your landing page
  targets solo founders, but your permission model is built for 500-seat
  enterprises"*)
- **Biggest strategic blind spots** we need to resolve in the interview

---

## Step 3: The 6-Phase Rigorous Sparring Interview

### Rules of Engagement
- **Pace in rounds**: Ask 4–7 sharp, high-leverage questions per phase. Never
  dump a 30-question form.
- **Synthesize & mirror back**: After each phase, draft the crisp takeaways
  (with epistemic tags) and confirm before moving on.
- **Enforce the Anti-Platitude Protocol**: Whenever the user gives a hollow
  answer, push back respectfully and concretely (see Pushback Tactics below).
- **Capture real examples**: Abstract principles only come alive when paired
  with real customer moments, screenshots/flows, or historical trade-offs.

### Anti-Platitude Pushback Tactics

| User Says (Platitude) | How to Push Back |
| :--- | :--- |
| *"It should be simple and intuitive."* | *"Nobody wants a complex, confusing product. What power or flexibility are you willing to **sacrifice** to keep it simple? Give me a concrete feature a power user will ask for that we will refuse."* |
| *"We want to serve everyone from startups to enterprises."* | *"When a 5-person startup wants instant zero-setup onboarding and a 5,000-person enterprise demands custom RBAC, approval gates, and audit exports on Day 1, who wins and who walks away?"* |
| *"We're an AI-powered platform for X."* | *"Strip away 'AI' and 'platform.' What painful manual reality disappears for the user, and what does their Tuesday morning look like once this works?"* |
| *"Fast, reliable, high-craft."* | *"Turn each of those into a testable bar. What interaction must feel instant (<100ms)? Where can we tolerate latency? What UX shortcut would make you embarrassed to ship?"* |
| *"We listen to customers and build what they need."* | *"Which loud customer requests are actually traps? Tell me about a real request from a paying user that you said NO to — or regret saying YES to."* |

---

### Phase 1: North Star, Working Backwards & Moment of Magic
Goal: Establish the unmistakable destination and why the product deserves to
exist.
- **The Unfair Truth**: What fundamental belief do you hold about this problem
  space that incumbents get wrong (or cannot act on without cannibalizing their
  business)?
- **Working Backwards (3-Year Future)**: Imagine a rave review or internal case
  study written by your dream user 3 years from now. What changed in their life
  or work? What old tools or habits did they throw away?
- **The Moment of Magic**: Describe the exact 30–120 second interaction where a
  skeptical user thinks, *"Oh — I can never go back to the old way."*
- **Core Metric vs. Vanity Metric**: What single observable user outcome proves
  we delivered real value (not just logins, pageviews, or busywork)?
- **What Happens If We Succeed Wildly?**: If 10x more users adopt this, what
  breaks first in the philosophy if we aren't vigilant?

### Phase 2: Deep User Dossier (Users, Anti-Personas, JTBD & Pains)
Goal: Build genuine empathy grounded in reality, not shallow demographics.
- **Primary User (Who We Build For First)**: Describe their actual week,
  constraints, incentives, tools open on their screen, and what gets them
  promoted, stressed, or fired.
- **Current Hacks & Workarounds**: Before finding us, what ugly duct-tape
  workflow (spreadsheets, Notion docs, bash scripts, Slack pings, hiring an
  intern) do they stitch together? Where does it break?
- **Functional, Emotional & Social Jobs**:
  - *Functional*: What concrete task or outcome are they hiring the product to
    complete?
  - *Emotional*: What anxiety, shame, overwhelm, or tedium do they want gone?
    What feeling do they aspire to (calm, mastery, leverage, confidence)?
  - *Social*: How do they want to be perceived by teammates, bosses, clients, or
    peers?
- **Switching Forces**: What "push" event finally makes them abandon their
  status quo? What anxieties or habits keep them stuck even when our product is
  better?
- **Anti-Personas (Who We Explicitly Do NOT Optimize For)**: Which adjacent
  users will discover this product, demand features, and pull us off course if
  we cater to them?

### Phase 3: Anti-Goals, Non-Negotiable Guardrails & Temptation Traps
Goal: Draw sharp fences so engineers and agents know what to say NO to.
- **What This Product Is NOT**: Complete the sentence 5–7 times with painful
  specificity: *"We are NOT a [category/tool], even though users will try to
  use us as one."*
- **Temptation Traps**: What are the most plausible, revenue-tempting feature
  requests or adjacent expansions that would slowly rot the core product?
- **Non-Negotiable Guardrails**: What lines will we never cross (data privacy,
  lock-in, dark patterns, latency degradation, cognitive load, architectural
  purity, pricing ethics)?
- **The "Hell Yes / Hell No" Boundary**: What single property makes a feature
  an instant `REJECT` without even needing a meeting?

### Phase 4: Even-Over Trade-Offs & Root-Cause Philosophy
Goal: Encode the tie-breakers that resolve 80% of roadmap and design debates.
- **5–8 Core "Even-Over" Statements**: Force genuine trade-offs between two
  desirable qualities (e.g., *"Opinionated workflows even over flexible
  building blocks"*, *"Depth for daily power users even over zero-friction
  first-time wow"*).
- **Rank-Ordered Priority Stack**: When reliability, speed-to-ship, craft, and
  feature breadth collide under a deadline, what is the explicit pecking order?
- **Bandaid Hall of Shame**: What kinds of "quick fix" requests tend to show up
  in this domain (e.g., adding another settings toggle, adding a manual export,
  exposing a raw config flag, adding an extra modal)? What is the deeper
  systemic pattern we prefer instead?

### Phase 5: Concrete Taste, Craft & Interaction Standards
Goal: Translate founder intuition into rules an engineer or coding agent can
verify before opening a PR.
- **Reference & Anti-Reference Products**: Name 2–4 products whose craft you
  admire (and the *exact* mechanic you admire — not just "Linear is nice") and
  2–3 products whose UX/bloat makes you cringe (and *why*).
- **"This, Not That" Contrast Pairs**: Co-author 5–8 concrete UI, workflow, or
  copy pairs (e.g., *"Inline contextual action with undo — NOT a confirmation
  modal asking 'Are you sure?'"*).
- **Quantified Interaction & Craft Bars**:
  - Latency/responsiveness targets (optimistic UI, perceived speed, streaming)
  - Cognitive load & step ceilings (defaults, progressive disclosure, max
    choices)
  - Edge-case craft mandates (empty states, loading states, error recovery,
    offline/degraded states)
- **Emotional & Sensory Targets**: How should the product feel in:
  1. First 60 seconds (onboarding/empty state)
  2. Core repetitive loop (daily usage)
  3. When something goes wrong (errors/failure)
  4. Power-user flow (keyboard, speed, composability)
- **UX & Product Smell Tests**: What concrete signals mean a proposed PR or
  design is drifting off-taste (e.g., *"Requires a tooltip to explain a button"*,
  *"Adds a top-level nav item"*, *"Introduces a new settings toggle to avoid
  making a product decision"*)?

### Phase 6: Precedent Calibration (Real Past Decisions) & Triage Governance
Goal: Anchor the PSP in real history and define agent autonomy boundaries.
- **3–5 Real Historical Precedents**: Ask for real past (or imagined upcoming)
  decisions:
  - At least 1 painful **NO** (a big customer or tempting idea rejected)
  - At least 1 **REFRAME** (customer asked for bandaid X, we laddered up and
    built systemic solution Y)
  - At least 1 **YES** that exemplifies the North Star and Taste bar
- **Escalation Triggers**: Which decisions can an engineer, APM, or coding
  agent make autonomously from the PSP, and which MUST escalate to the founder
  or product lead (e.g., changing a core data model, adding a new top-level
  concept, reversing an Anti-Goal, making a bet on an `[Hypothesis]` item)?

---

## Domain-Adaptive Probe Banks

Layer in 3–5 domain-specific probes from the relevant category below during
Phases 1–5:

### B2B SaaS & Enterprise Workflow
- **Buyer vs. User Split**: Is the economic buyer different from the daily end
  user? When their incentives clash (e.g., manager wants surveillance/reports,
  IC wants speed/autonomy), who do we champion?
- **Customizability vs. Best Practice**: How do we prevent turning into a
  "consulting-ware" enterprise swamp driven by one loud Fortune 500 account?
- **Integration Boundary**: Where does our system of record end and where do we
  hand off cleanly to Slack/CRM/ERP/BI tools instead of rebuilding them?
- **Migration & Switching Cost**: What makes adoption painful for an existing
  team, and how do we deliver value before full org-wide rollout?

### Developer Tools, Infrastructure & APIs
- **Escape Hatches vs. Golden Path**: How opinionated is the default path, and
  how clean is the escape hatch when a senior engineer needs lower-level
  control?
- **Composability & Standards**: Which open standards, CLI ergonomics, local
  dev workflows, or Git-native patterns are non-negotiable?
- **Failure Modes & Debuggability**: When things break at 2 AM, what does
  world-class error messaging, observability, and determinism look like?
- **Pricing / Usage Alignment**: Does our architecture naturally align usage
  growth with user delight rather than surprise bills or artificial paywalls?

### Consumer & High-Craft UX
- **Habit Loop vs. Respectful Attention**: How do we drive organic retention
  without dark patterns, notification spam, or slot-machine manipulation?
- **First-Impression Magic**: How do we deliver unmistakable value before
  asking for account creation, configuration, or payment?
- **Identity & Emotional Resonance**: Why would someone brag about using this
  product or feel proud showing their screen to a friend?
- **Complexity Ceiling**: What features that power users beg for would ruin the
  experience for the 90% mainstream user?

### AI-Native & Agentic Products
- **Autonomy vs. Human Control**: Where should the AI act silently/autonomously,
  where should it propose-and-confirm, and where should it never guess?
- **Trust, Verification & Recovery**: When the model is wrong (and it will be),
  how does the user spot it instantly and fix it effortlessly without losing
  trust?
- **Anti-Chatbot Test**: Why is this *not* just a chat box bolted onto a form?
  What native UI affordances, context awareness, or structured workflows make
  the AI feel magical instead of exhausting to prompt?
- **Determinism vs. Magic**: Which parts of the workflow MUST be deterministic
  code/rules even in an AI-native product?
- **Unit Economics & Token Guardrails**: What is the acceptable per-task
  inference/tool-call cost ceiling, and where must we trade frontier-model
  intelligence for faster/cheaper models, caching, or deterministic steps so
  power users don't blow up gross margin?
- **Eval Quality Bars**: What concrete accuracy, latency, and failure-rate
  thresholds on a real-world eval suite block a prompt/model change from
  shipping (not just vibes on 3 demo inputs)?
- **Async & Background Agent UX**: When tasks take minutes or run autonomously
  in the background, how do users delegate intent, monitor progress without
  babysitting, review diffs/artifacts, and interrupt or roll back cleanly?
