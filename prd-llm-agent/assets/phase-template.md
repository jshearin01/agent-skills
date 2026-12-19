# Slice / Phase [N]: [Slice Name]

- **Parent PRD:** `docs/specs/prd.md`
- **Progress State:** `docs/specs/feature_list.json`
- **Worktree / Branch:** `feat/slice-[N]-[slug]`
- **Dependencies:** Slice [N-1] merged (or None)

---

## Goal & Scope Boundaries

**Goal:** [1–2 sentence description of the end-to-end vertical slice delivered.]

### Will Implement (In Scope — Target 5–12 Requirements)
- [ ] [Capability 1]
- [ ] [Capability 2]
- [ ] [Capability 3]

### Will NOT Implement (Explicit Exclusions)
- ❌ [Excluded capability 1] (Slice [M])
- ❌ [Excluded capability 2] (Future / non-goal)

---

## File Ownership (Disjoint for Parallel `git worktrees`)

- **Create:** `[path/to/new-file.ts]`, `[tests/path/new-file.test.ts]`
- **Modify:** `[path/to/existing-file.ts]`
- **Read-Only Reference:** `[path/to/pattern-file.ts]`, `database/schema.sql`, `AGENTS.md`
- **Do NOT Modify:** `[shared or other-slice paths]`

---

## Prerequisites & Environment

- [ ] Previous slice checks passing on `main`
- [ ] Dependencies installed (`npm ci` / `uv sync`)
- [ ] Local services healthy (e.g., PostgreSQL 17/18, Valkey 8 / Redis 8)
- [ ] Required env vars set (see `.env.example`):
  ```bash
  DATABASE_URL=postgresql://user:pass@localhost:5432/app
  VALKEY_URL=redis://localhost:6379
  ```

---

## Requirements

### `[REQ-[N]-001]` [Requirement Title] (MUST)
[Precise behavior, edge cases, and error responses.]

**Acceptance Criteria:**
- [ ] [Testable condition 1]
- [ ] [Testable condition 2]
- [ ] [Error condition handled with typed error code]

- **Pattern Reference:** `[path/to/reference.ts]`
- **Test File & Command:** `[npx vitest run tests/unit/feature.test.ts]`

### `[REQ-[N]-002]` [Requirement Title] (MUST)
[Repeat concise block for each requirement in this slice.]

---

## Schema & API Delta (Only What Changes in This Slice)

### Database Migration (`migrations/[NNN]-[slug].sql`)
```sql
-- Forward migration
CREATE TABLE IF NOT EXISTS [table_name] (
  id UUID PRIMARY KEY,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Rollback: DROP TABLE IF EXISTS [table_name];
```

### API Endpoints Added/Modified (OpenAPI 3.1)
```text
POST /api/v1/[resource]   # Auth: required | Returns: 201, 400, 401, 409
GET  /api/v1/[resource]   # Auth: required | Returns: 200, 401
```

---

## Verification, Hooks & Independent Review

### Automated Gates
```bash
npm test            # Unit + integration tests pass (≥85% coverage)
npm run typecheck   # 0 TypeScript errors
npm run lint        # 0 ESLint errors/warnings
npm run build       # Production build succeeds
npm audit --audit-level=high
```

### Completion Checklist
- [ ] Every requirement in `docs/specs/feature_list.json` has `"passes": true` verified by its test command
- [ ] Deterministic `PostToolUse` / CI checks pass cleanly
- [ ] Fresh-context reviewer subagent audited `git diff` against this slice spec with zero blocking findings
- [ ] Rollback verified (`git revert` + migration down script)
- [ ] `README.md` / OpenAPI 3.1 spec updated if public interfaces changed
