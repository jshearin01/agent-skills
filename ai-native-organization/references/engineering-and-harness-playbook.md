# Engineering & Harness Playbook

This reference details the **12 universal AI-native engineering and workflow
techniques**, **Context & Memory Architecture**, **Software Factory
primitives**, **Deterministic Blueprints for unattended agents**, **ADLC
verification**, and **Process Power workflow redesign**.

---

## The 12 Universal AI-Native Engineering & Org Techniques

### 1. Closed-Loop Self-Verification Before Human Eyes (`2–3× Quality Lever`)
Never let a coding or workflow agent stop at "draft written." Wire every agent
to execute deterministic checks in a tight loop until green:
- Strict static typing (`mypy`/`pyright`/`tsc`), formatting, and linters (`ruff`/`biome`).
- Fast local unit and mocked integration tests (seconds, not minutes).
- Browser/API E2E verification (e.g., Playwright/Chrome DevTools MCP, local
  ephemeral observability logs/metrics).
- **Rule:** If an agent cannot run a check itself, it cannot reliably satisfy
  that check. Shift feedback left so `<5s` local checks catch errors before CI.

### 2. Plan-First Architecture + "Unresolved Assumptions" PRs (`Spec Before Code`)
Spend human brainpower upfront locking data contracts, AuthZ boundaries, state
transitions, and failure modes ("do not write code yet" — ~80% Plan Mode on
non-trivial work).
- Write concise 1-page ADRs and lock typed schemas/interfaces before spawning
  parallel execution agents.
- Require every agent-authored PR to emit an explicit **"Unresolved
  Assumptions & Decisions"** section so human reviewers inspect architectural
  intent instead of skimming diffs blindly.
- When an agent gets stuck or produces messy code, **stop pushing and re-plan**;
  treat repeated agent failure as a *context/spec defect* to fix rather than
  silently hand-typing a workaround.

### 3. Context & File-Based Memory Engineering (`Context as Core IP`)
Enforce a clean three-part separation of concerns:
- **`AGENTS.md` / `CLAUDE.md` onboards:** Keep it short (~80–120 lines) acting
  as a **Table of Contents (Map, Not Manual)** pointing to versioned `docs/`,
  `ARCHITECTURE.md`, and active execution plans checked into Git. Giant
  monolithic instruction files rot and crowd out working context.
- **Skills describe repeatable workflows:** Modular, on-demand procedures
  (`SKILL.md`) loaded progressively only when relevant.
- **MCP tools / CLIs act:** Deterministic, permissioned interfaces to external
  systems and internal data.
- **`BrainLift` & Domain IP:** Curate deep, non-obvious domain quirks,
  underwriting/business rules, vendor gotchas, and contrarian truths
  ("SpikyPOVs") in clean, append-only Markdown files checked into Git. Remember:
  **"What the agent can't see in versioned files doesn't exist."**

### 4. Compound Engineering (`Invert Software Entropy`)
Traditional software slows down with every feature added. **Compound
Engineering** replaces ephemeral chat prompting with a 4-step loop:
1. **Plan** — Define crisp spec, boundaries, and acceptance criteria.
2. **Work** — Execute with self-verifying agents.
3. **Review** — Inspect assumptions, invariants, and edge cases (ideally with an
   independent fresh-context reviewer agent + human gate).
4. **Compound** — Codify every caught bug, edge case, prompt pattern, or review
   comment permanently back into `AGENTS.md`, custom lint rules, golden fixture
   tests, or shared Skills.
- **Habit:** End bug fixes and PR corrections with: *"Update our repo rules,
  fixtures, or skills so neither a human nor an agent repeats this mistake."*

### 5. Parallel `git worktrees` & Cloud Background Agents (`Multi-Agent Scale`)
Scale engineering throughput from 1 interactive loop to 5–10+ concurrent streams
without file collisions:
- Run isolated local sessions across separate **`git worktrees`** with strict
  disjoint file/module ownership (make apps bootable per worktree).
- Graduate routine tasks (bug triage, flaky test fixes, schema/SDK migrations,
  dependency updates, alert-to-draft-PR workflows) to **cloud background
  agents** triggered from Slack, Linear/Jira, or Sentry/monitoring alerts.
- Use a **two-stage scoping pattern** for non-trivial background work: an
  interactive chat produces a crisp scoped spec/ADR first, then hands off to the
  background agent to execute and open a PR.

### 6. Unified Company Harness ("MCP Everything" + Central LLM Proxy)
Avoid scattered, unmonitored AI chat tabs across teams. Build two foundational
platform layers:
1. **Centralized LLM Proxy / AI Gateway:** Single routing layer handling
   provider failover, Zero Data Retention (ZDR) agreements, Day-1 model access,
   prompt caching, rate limiting, PII redaction, and granular cost metering.
2. **Permissioned Internal Tool/MCP Layer:** Expose core internal systems (data
   warehouse, CRM, issue tracker, docs, observability, support) behind
   per-user/per-agent RBAC/ReBAC permissions so engineering *and* non-technical
   teams tap live company reality safely.
- **Token-Efficiency Warning:** Most agent spend is **I/O, not thinking**. Give
  agents clean, structured APIs/CLIs (narrow query outputs, deterministic
  pre-hydration of linked tickets/docs) instead of letting them `grep`
  gigabytes — structured tooling routinely cuts agent token consumption 70–90%.

### 7. Asymmetric Model Pairing, Evals & Tiered Runtime Routing
Separate **build-time** from **runtime** intelligence choices:
- **Build-time asymmetric pairing:** Use a fast, lower-cost coding model for
  bulk implementation and a stronger reasoning model (in a fresh context) for
  architectural planning and adversarial PR/security review.
- **Runtime tiered cascade:** Deterministic code (`$0`) → calibrated classical
  ML/decision models → fast/cheap LLMs → frontier reasoning fallbacks, guarded
  by automated CI golden evals so model swaps never silently regress quality.

### 8. Redesign the Workflow Around Process Power & Hybrid Strengths
Never bolt AI onto an unchanged 2015 process or blindly gut human judgment.
Run the **Process Power Exercise** on every core workflow:
1. Map the current end-to-end process on paper with the frontline owner.
2. **Delete steps** that only existed because information synthesis, drafting, or
   data entry used to be slow/expensive.
3. Ask: *"If step X becomes 100× faster and 100× cheaper, how should the order
   of steps change? What moves earlier in the customer journey? What runs in
   parallel?"*
4. Partition explicitly between **AI ownership** (high-volume intake, extraction,
   fan-out research, normalization, monitoring) and **Human ownership** (trust,
   empathy, ambiguous trade-offs, taste, final relationship close) with a
   frictionless **human escape hatch**.

### 9. Mechanical Architecture Enforcement & Automated Garbage Collection
Agentic codebases drift rapidly via pattern replication — if one bad pattern
enters the repo, agents will clone it 50 times.
- **Mechanical Lints as Teaching Loops:** Enforce strict forward-only domain
  layer boundaries (e.g., `schemas → adapters → services → orchestrator → api`)
  via custom AST/lint rules whose error messages include *exact remediation
  instructions* so agents self-correct automatically.
- **Automated Garbage Collection ("Doc & Code Gardening"):** Replace manual
  "Friday slop cleanup" with scheduled background agents that audit doc drift,
  dead code, duplicated utilities, and golden-principle violations, opening
  small, low-risk cleanup PRs continuously.

### 10. Deterministic Blueprints + Isolated Sandboxes + "Max 2 CI Rounds"
Unattended production-scale coding agents require deterministic scaffolding
around agentic loops:
- **Interleaved Blueprint:** Deterministically pre-hydrate context (linked
  tickets, docs, stack traces) → boot pre-warmed isolated sandbox (zero prod
  network/credentials, OIDC identity) → run agentic coding loop → run `<5s`
  local lint/typechecks → run selective CI.
- **Cap CI Retries at 2 Rounds:** Empirical production data (Stripe Minions)
  shows marginal success collapses after round 2 — escalate to a human with full
  diagnostics rather than burning tokens in endless retry loops.
- **Guard Against Failure Mode #3:** Name and test for the three agent failure
  modes: (1) fails to produce a PR (minor), (2) fails CI (annoying), and
  **(3) passes weak CI while being functionally/semantically wrong
  (catastrophic — destroys org trust)**. Assert *domain invariants*, never just
  `200 OK` or happy-path mocks.

### 11. Agent Development Life Cycle (`ADLC`: "No Fix Without a Test")
Treat non-deterministic production AI behavior with the same rigor as
deterministic software regressions:
1. Sample and annotate real production traces, conversations, and edge-case
   failures continuously.
2. **Before shipping any prompt, tool, or routing fix**, convert the real
   failure into a permanent automated regression test in your golden eval suite
   (aim for 50–200+ real representative cases per workflow).
3. Release agent updates as immutable, versioned artifacts gated by CI eval
   thresholds, and **ruthlessly delete custom orchestration scaffolding** when
   newer foundation models absorb that capability natively.

### 12. Forward-Deployed Engineering (`FDE`) + "Wizard Tower → Town Square"
Bridge the last-mile gap between lab prototypes and messy operational reality:
- Embed engineers directly alongside frontline operators (sales, support,
  claims, finance, ops) to ship one real production workflow with real data in
  days/weeks (not 12-month pilots).
- **Avoid the Services Trap:** Every FDE discovery *must* be productized back
  into the shared platform, ontology, and skill library so it compounds across
  teams.
- Systematically harvest workflows from your top 5% AI power users and publish
  them into shared org templates and skills so the other 95% level up.

---

## The 11 Swappable Primitives of an AI-Native Software Factory

Design your internal factory so **any vendor or model can be swapped without
rebuilding your workflow** (typically: swap MCP/adapter + Skill + Key):

| # | Primitive | Role in the Factory | Anti-Lock-In Principle |
| :--- | :--- | :--- | :--- |
| 1 | **System of Record** | Issues, specs, PRs, decision history (Linear, Jira, GitHub) | Structured APIs/webhooks; specs versioned near code. |
| 2 | **File-Based Memory** | `AGENTS.md`, `BrainLifts`, `ARCHITECTURE.md`, ADRs | Plain Git-versioned Markdown; append-only history beats opaque black-box memory. |
| 3 | **Orchestrator / Blueprint** | Deterministic state machine interleaving agent steps & gates | Resumable stateful checkpoints (durable workflows / LangGraph / Temporal). |
| 4 | **Sandboxed Execution** | Ephemeral devboxes/containers/microVMs | Zero prod access, reproducible deps, fast `<10s` cold start. |
| 5 | **Agent Runtime** | Interactive or headless coding/workflow agent harness | Wrapped behind a thin internal CLI/gateway so runtimes stay swappable. |
| 6 | **Integration / MCP Layer** | Curated, permissioned access to internal tools & data | Scoped tool subsets per task to avoid context bloat & excess privilege. |
| 7 | **Human Interrupt Gates** | Explicit approvals at high-leverage points | Place gates at **(1) Spec, (2) Architecture/Test Plan, (3) Final Review**. |
| 8 | **Verification & Eval Harness** | Types, lints, mocked fixtures, E2E browser checks, golden evals | Asserts semantic business invariants; gates merges & releases. |
| 9 | **Observability & Telemetry** | Traces, diffs, token/latency cost, code survival, error rates | OpenTelemetry-standard spans linked to PRs/outcomes. |
| 10 | **Reusable Skills & Templates** | Progressive-disclosure `SKILL.md` playbooks & repo scaffolds | Shared in Git ("town square"); updated via Compound loop. |
| 11 | **Identity & Secrets** | Per-agent OIDC identity, scoped tokens, secret vault | Zero static god-mode keys; short-lived credentials only. |

---

## Context Layer & Ontology Architecture

Pointing frontier models at fragmented, stale company context produces
**"confident nonsense at scale — and the more you automate, the more that
nonsense compounds."**

- **Build an Operational Ontology / Canonical Schema:** Encode core business
  entities, relationships, validation rules, RBAC/ReBAC permissions, and safe
  write-back actions once in a durable software layer. Models become swappable
  engines sitting *above* durable business logic and audit trails.
- **Scoped Subdirectory Rules:** Use conditional rules scoped to directories or
  domains rather than dumping every company policy into one global prompt.
- **Context Budget Hygiene:** Prefer structured summaries, typed schemas, and
  targeted retrieval over raw file dumps; keep static prefixes stable to unlock
  50–90% prompt caching savings.
