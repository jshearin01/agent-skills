# PRD: [Project Name]

## Executive Summary

- **Project:** [Project Name]
- **Purpose:** [1–2 sentence description of the user problem and solution]
- **Success Criteria:** [Key measurable outcomes]
- **Target Milestone:** [Milestone / launch target]
- **Strategic Alignment:** [How this aligns with product strategy]

## Non-Goals (Explicit Global Exclusions)

- ❌ [Out-of-scope capability 1]
- ❌ [Out-of-scope capability 2]

---

## Vertical Slice Plan & File Ownership

Split delivery into **lean vertical slices (5–12 requirements each)**. If executing slices in parallel across `git worktrees`, keep write ownership strictly disjoint.

| Slice | Goal | Spec File | Exclusive Write Ownership | Depends On |
|-------|------|-----------|---------------------------|------------|
| Slice 1 | [Core vertical slice] | `docs/specs/slice-01.md` | `[dir-a/**, tests/a/**]` | None |
| Slice 2 | [Next vertical slice] | `docs/specs/slice-02.md` | `[dir-b/**, tests/b/**]` | Slice 1 |

---

## Active Slice: Slice 1 — [Slice Name]

### Scope (WILL Implement)
- [ ] [Feature/behavior 1]
- [ ] [Feature/behavior 2]
- [ ] [Feature/behavior 3]

### Explicit Exclusions (WILL NOT Implement in This Slice)
- ❌ [Excluded item 1] (Slice [N])
- ❌ [Excluded item 2] (Future / non-goal)

### Prerequisites & Runtime Baseline
- [ ] Runtime: [e.g., Node.js 24/26 LTS, Express 5 / TypeScript strict]
- [ ] Database: [e.g., PostgreSQL 17/18 + migration `001` applied]
- [ ] Cache / Queue: [e.g., Valkey 8 / Redis 8 running]
- [ ] Testing & API Spec: [e.g., Vitest / Jest 30, OpenAPI 3.1]
- [ ] External SDKs: [Pinned major versions in `package.json` + `.env.example` vars]

---

## Machine-Readable Progress State (`docs/specs/feature_list.json`)

Agents MUST update `"passes": true` only after running `test_command` and observing exit code `0`.

```json
{
  "spec": "docs/specs/prd.md",
  "slice": "slice-01",
  "features": [
    {
      "id": "REQ-001",
      "title": "[Requirement title]",
      "priority": "MUST",
      "test_command": "npx vitest run tests/unit/example.test.ts",
      "passes": false
    },
    {
      "id": "REQ-002",
      "title": "[Requirement title]",
      "priority": "MUST",
      "test_command": "npx vitest run tests/integration/example.test.ts",
      "passes": false
    }
  ]
}
```

---

## Functional Requirements

### `[REQ-001]` [Requirement Title] (MUST)
[Concise description of exact behavior, inputs, and outputs.]

**Acceptance Criteria:**
- [ ] [Specific, testable condition 1]
- [ ] [Specific, testable condition 2]
- [ ] [Error/edge case behavior]

- **Reference Pattern:** `[path/to/reference-file.ts]`
- **Files to Create/Modify:** `[path/to/file.ts]`, `[tests/path/test.ts]`
- **Test Command:** `[npx vitest run tests/path/test.ts]`

### `[REQ-002]` [Requirement Title] (MUST)
[Repeat concise block for each requirement in this slice.]

---

## Technical Contracts & Standards

### Architecture & File Layout
Reference `AGENTS.md`, `database/schema.sql`, and `docs/standards/coding-standards.md` instead of duplicating full schemas or style guides here.

```text
backend/
  api/routes/       # Route definitions
  services/         # Business logic
  repositories/     # Data access
  utils/errors.ts   # Typed AppError classes
tests/              # Unit, integration, conformance tests
```

### API Contract (OpenAPI 3.1)
```text
[METHOD] [/api/v1/resource]   # [Purpose, auth required?]
```

Success response:
```json
{
  "success": true,
  "data": {},
  "error": null
}
```

Error response:
```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "ERROR_CODE",
    "message": "Actionable user-facing message",
    "details": {}
  }
}
```

### Non-Functional Requirements
- **Performance:** API <200ms p95; DB queries <50ms p95; Web Vitals LCP <2.5s, INP <200ms, CLS <0.1 (if frontend)
- **Security:** Argon2id password hashing (if auth), strict schema validation (Zod/Pydantic), parameterized SQL, no secrets in logs or code
- **Reliability:** Idempotent write endpoints, exponential backoff + jitter for upstream retries
- **Quality:** Test coverage ≥85% overall (100% critical paths), 0 lint warnings, 0 type errors

---

## Execution, Hooks & Independent Review Workflow

1. **Plan First:** List files to create/modify, migration rollback steps, and confirm all edits stay inside declared file ownership.
2. **Build with Deterministic Hooks:** Run formatter, linter, typecheck, and targeted tests automatically (`PostToolUse` hook or pre-commit). Never weaken or skip failing assertions.
3. **Update State:** Flip `"passes": true` in `docs/specs/feature_list.json` per verified requirement.
4. **Fresh-Context Reviewer Subagent:** Before merging, invoke a read-only subagent with only this PRD, `feature_list.json`, and `git diff` to verify acceptance criteria, exclusions, security, and test integrity.
5. **Final Verification Commands:**
   ```bash
   npm test
   npm run typecheck
   npm run lint
   npm run build
   ```
6. **Commit:** Conventional Commits (`feat(scope): concise summary`).

---

## Context References (Load On Demand)

- **Always loaded:** `AGENTS.md`
- **Standards & ADRs:** `docs/standards/coding-standards.md`, `docs/adr/`
- **Agent Skills (if present):** `.agents/skills/`
- **Schema & Error Patterns:** `database/schema.sql`, `backend/utils/errors.ts`
