# PRD Best Practices for LLM Coding Agents

Proven Spec-Driven Development (SDD) practices for writing specifications that coding agents execute reliably on the first pass.

## 1. Specificity Over Brevity

Every vague instruction forces the agent to guess, creating rework.

**❌ Vague:**
- "Fix the payment processing"
- "Improve performance"
- "Add error handling"

**✅ Specific:**
- "Add Vitest unit tests for retry logic in `processPayment()` (`backend/services/payment.ts`), specifically verifying exponential backoff when Stripe returns HTTP `429`."
- "Optimize `GET /api/users` to respond in <200ms (p95) using keyset pagination (max 100 items/page) and a composite PostgreSQL index on `(created_at DESC, id)`."
- "Use `AppError` subclasses from `backend/utils/errors.ts` for validation (`400`), authentication (`401`), and not-found (`404`) responses."

---

## 2. Lean Vertical Slices Over Monolithic Phases

Prefer **lean vertical slices of 5–12 requirements** that cut cleanly from schema → service → API → tests → UI rather than 30–50 requirements piled into one horizontal phase.

**Why vertical slices win:**
- Fits comfortably inside an agent's high-accuracy effective context window
- Produces a runnable, reviewable PR after every slice
- Catches schema or interface mismatches immediately instead of after 40 unintegrated files
- Enables safe parallelization across `git worktrees`

---

## 3. Example-Driven Specifications

Include concise, concrete input/output contracts and point to authoritative codebase files (using plain repo paths in backticks):

````markdown
### Authentication Middleware

Follow the structure in `backend/middleware/auth.ts`:

```typescript
import type { Request, Response, NextFunction } from 'express';
import { AuthenticationError } from '../utils/errors';

export async function authMiddleware(req: Request, _res: Response, next: NextFunction) {
  const token = extractBearerToken(req.headers.authorization);
  if (!token) throw new AuthenticationError('Missing authorization token');
  req.user = await verifyAccessToken(token);
  next();
}
```
````

### Concrete API Request/Response Contracts

````markdown
### `POST /api/users`

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "name": "Ada Lovelace"
}
```

**Success Response (`201 Created`):**
```json
{
  "success": true,
  "data": {
    "id": "usr_1234567890",
    "email": "user@example.com",
    "name": "Ada Lovelace",
    "createdAt": "2026-06-15T10:30:00Z"
  },
  "error": null
}
```

**Error Response (`400 Bad Request`):**
```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid email format",
    "details": {
      "field": "email"
    }
  }
}
```
````

---

## 4. Machine-Readable Progress State (`feature_list.json`)

For multi-step or multi-session slices, track requirement completion in a JSON manifest alongside the PRD instead of relying on chat memory:

```json
{
  "slice": "slice-2-email-verification",
  "features": [
    {
      "id": "REQ-010",
      "title": "Token creation with SHA-256 storage",
      "test_command": "npx vitest run tests/auth/verification-token.test.ts",
      "passes": false
    },
    {
      "id": "REQ-011",
      "title": "POST /api/auth/verify-email endpoint",
      "test_command": "npx vitest run tests/integration/verify-email.test.ts",
      "passes": false
    }
  ]
}
```

**Rules for agents:**
- Only set `"passes": true` after running `test_command` and observing exit code `0`.
- Never delete or edit test assertions to make a failing requirement pass.

---

## 5. Deterministic Harness Hooks (`PostToolUse`)

Prompt instructions like *"always remember to run ESLint and Prettier"* are probabilistic — models forget them under long context. Replace reminders with **deterministic hooks** configured in your coding agent harness (e.g., Claude Code `PostToolUse`, Kiro hooks, or Git pre-commit hooks):

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "command": "npx eslint --fix $FILE && npm run typecheck"
      }
    ]
  }
}
```

**What belongs in hooks vs. PRDs:**
- **Hooks (deterministic):** Formatting, linting, type checking, secret scanning, fast unit test runs.
- **PRD / `AGENTS.md` (judgment):** Product behavior, acceptance criteria, non-goals, domain invariants, architecture boundaries.

---

## 6. Fresh-Context Reviewer Subagents (Avoiding Self-Confirmation Bias)

Asking the **same** agent in the **same** conversation to "review your own code" suffers from strong self-confirmation bias — the agent already believes its choices are correct and rationalizes shortcuts.

Instead, require an **independent fresh-context reviewer subagent** before marking a slice complete:

````markdown
## Independent Review Gate (Fresh Context)

Spawn a read-only reviewer subagent with ONLY:
1. The active PRD slice (`docs/specs/slice-1.md`)
2. `docs/specs/feature_list.json`
3. `git diff main...HEAD` and test output

Reviewer prompt:
"Audit this diff strictly against the acceptance criteria and explicit exclusions in the slice spec.
Flag:
1. Any acceptance criterion not backed by a real assertion (watch for mocked-out or weakened tests)
2. Any out-of-scope changes or files modified outside declared ownership
3. Security issues (missing validation, plaintext secrets, SQL injection, weak hashing)
4. Error-handling violations against `docs/standards/coding-standards.md`

Return a structured list of blocking issues with file/line references, or APPROVE."
````

---

## 7. Parallel `git worktrees` with Disjoint File Ownership

When running multiple coding agents concurrently on different slices, give each agent its own **`git worktree`** and explicit **disjoint file ownership** in the PRD:

```bash
git worktree add ../wt-slice-1 -b feat/slice-1-orders
git worktree add ../wt-slice-2 -b feat/slice-2-notifications
```

````markdown
## File Ownership Matrix (Parallel Slices)

| Slice | Worktree Branch | Exclusive Write Ownership | Shared Read-Only |
|-------|-----------------|---------------------------|------------------|
| Slice 1: Orders API | `feat/slice-1-orders` | `backend/api/orders/**`, `backend/services/orders/**`, `tests/orders/**` | `database/schema.sql`, `backend/utils/errors.ts` |
| Slice 2: Notifications | `feat/slice-2-notifications` | `backend/services/notifications/**`, `tests/notifications/**` | `database/schema.sql`, `backend/utils/errors.ts` |
````

**Rule:** Shared files (e.g., route index, central migrations, `package.json`) must be owned by one designated integration slice or updated in a short sequential merge step.

---

## 8. Conformance Testing

Define language-agnostic API/behavior conformance specs so any implementation is verified objectively:

````markdown
## Conformance Tests

The implementation MUST pass `tests/conformance/auth-api.yaml`:

```yaml
conformance_tests:
  - name: "Login with valid credentials"
    request:
      method: POST
      url: /api/auth/login
      body:
        email: "test@example.com"
        password: "ValidPass123!"
    expected:
      status: 200
      body_schema:
        type: object
        required: [success, data, error]
        properties:
          success: { type: boolean, const: true }
          data:
            type: object
            required: [token, user]
          error: { type: "null" }

  - name: "Login with invalid credentials"
    request:
      method: POST
      url: /api/auth/login
      body:
        email: "test@example.com"
        password: "WrongPassword"
    expected:
      status: 401
      body_schema:
        properties:
          success: { const: false }
          error:
            properties:
              code: { const: "INVALID_CREDENTIALS" }
```

Run: `npm run conformance:auth`
````

---

## 9. Context Engineering & Progressive Disclosure

Even on 200K–1M+ context models, keep the active prompt lean to prevent context rot and preserve prompt-cache hits:

1. **Clear context between vertical slices:** Start a fresh session (`/clear` or new thread) per slice, relying on `feature_list.json` and `git` for state.
2. **Reference, don't duplicate:** Point to `database/schema.sql`, `docs/standards/coding-standards.md`, and `docs/adr/` instead of pasting them into every PRD.
3. **Package repeating domain procedures as Agent Skills (`.agents/skills/`):** Load specialized runbooks only when relevant.

````markdown
## Required Context (Progressive Loading)

- **Always loaded:** `AGENTS.md`
- **Load for DB changes:** `database/schema.sql`, `.agents/skills/db-migrations/SKILL.md`
- **Load for API endpoints:** `backend/api/users.ts`, `docs/standards/api-design.md`
- **Load for tests:** `tests/helpers/setup.ts`, `docs/standards/testing.md`
````

---

## 10. Quantifiable Success Metrics

Replace subjective adjectives with measurable thresholds:

````markdown
## Success Metrics

### Performance
- API latency: <200ms (p95), <50ms (p50)
- Database query time: <50ms (p95)
- Frontend Core Web Vitals: LCP <2.5s, INP <200ms, CLS <0.1
- Cache hit rate: >80%

### Quality & Security
- Test coverage: ≥85% overall, 100% on auth/billing critical paths
- Zero ESLint errors/warnings, zero TypeScript strict errors
- Zero HIGH/CRITICAL findings in dependency and SAST scans
- All passwords hashed with Argon2id; all protected routes require verified auth

### AI Feature Metrics (if applicable)
- Deterministic / sandbox eval pass rate (`pass^3`): ≥95%
- Groundedness / faithfulness: ≥95%
- Prompt cache hit rate: ≥70%
- Cost per completed workflow: within defined USD budget
````

---

## 11. Continuous Spec Refinement

After each completed slice, capture what tripped up the agent:
1. **Ambiguities discovered** → clarify in the PRD template or `AGENTS.md`.
2. **Repeated mistakes** → encode as a deterministic linter rule, test, or `PostToolUse` hook rather than another paragraph of prose.
3. **Reusable domain patterns** → extract into `.agents/skills/<pattern>/SKILL.md`.
