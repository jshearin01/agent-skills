# PRD Anti-Patterns for LLM Coding Agents

Common mistakes that cause coding agents to drift, hallucinate requirements, or produce fragile code — and how to fix them.

## 1. Vague Requirements

### The Problem
Vague instructions force the agent to invent behavior and cause expensive rework.

**❌ Bad Examples:**
```markdown
- "Make it better"
- "Improve the performance"
- "Fix the bugs"
- "Add error handling"
- "Make it secure"
- "Add tests"
```

### The Solution
Specify exact targets, thresholds, files, and verification commands:

**✅ Good Examples:**
```markdown
- "Refactor `getUserById` in `backend/services/user.ts` to move SQL queries into `backend/repositories/user-repository.ts`."
- "Optimize `GET /api/products` to respond in <200ms (p95) using Valkey 8 / Redis 8 caching (5-minute TTL) and a PostgreSQL index on `products(category)`."
- "Fix the race condition in payment processing where concurrent requests create duplicate charges by adding optimistic locking (`version` column) and an idempotency key."
- "Add rate-limiting middleware backed by Valkey 8: max 5 login attempts per IP per 15 minutes, returning HTTP 429 with a `Retry-After` header."
- "Add Vitest unit tests for `calculateDiscount` covering 0%, 10% member, 25% promo, and invalid coupon (`ValidationError`)."
```

---

## 2. Assumed Context

### The Problem
Assuming the agent knows tribal conventions or unwritten architecture rules.

**❌ Bad Examples:**
```markdown
- "Follow our usual patterns"
- "Use standard error handling"
- "Put it in the right place"
```

### The Solution
Reference explicit repository paths (`AGENTS.md`, `docs/standards/`, reference implementations):

**✅ Good Examples:**
````markdown
- Follow the error-handling pattern in `backend/api/users.ts` using `AppError` (`backend/utils/errors.ts`):
  ```typescript
  throw new AppError('User not found', 'USER_NOT_FOUND', 404);
  ```
- Follow `docs/standards/coding-standards.md` and `AGENTS.md`:
  - TypeScript `strict: true`
  - Zero ESLint warnings
  - Conventional Commits
````

---

## 3. Scope Creep Enablers

### The Problem
Open-ended phrasing invites autonomous agents to build unrequested subsystems.

**❌ Bad Examples:**
```markdown
- "Add user management and any related features"
- "Implement authentication and whatever else is needed"
- "Add security features and helpful utilities"
```

### The Solution
State explicit **In Scope** and **Explicit Exclusions** lists:

**✅ Good Examples:**
```markdown
## Slice 1: Basic User Authentication

### Scope (WILL implement)
- User registration (`POST /api/auth/register`) with Argon2id password hashing
- User login (`POST /api/auth/login`) returning signed JWT access token
- Current user endpoint (`GET /api/users/me`)

### Explicit Exclusions (WILL NOT implement)
- ❌ Password reset (Slice 2)
- ❌ Email verification (Slice 2)
- ❌ OAuth/SSO & Passkeys (Slice 4)
- ❌ RBAC / admin roles (Slice 3)
- ❌ Account deletion (Slice 5)

If something outside this scope appears necessary, STOP and document the blocker instead of expanding scope.
```

---

## 4. Context Bloat

### The Problem
Stuffing company history, meeting transcripts, rejected options, and duplicated schemas into the active PRD degrades effective context and causes context rot.

**❌ Bad Example:**
```markdown
# Bad PRD with context bloat
## Company History [5 paragraphs]
## Previous Failed Attempts [3 pages]
## Framework Comparison Debate [4 pages]
## Requirements [buried at line 600]
```

### The Solution
Keep the active spec crisp and link to background docs/ADRs by path:

**✅ Good Example:**
```markdown
# Focused Slice PRD: JWT Authentication

## Technical Decisions
- Runtime: Node.js 24/26 LTS + Express 5
- Password hashing: Argon2id (`argon2`)
- Token lifetime: 15m access token + rotating refresh token

## Requirements
[5–10 concrete, testable requirements]

## References (Read Only If Needed)
- ADR: `docs/adr/001-jwt-authentication.md`
- Security standards: `docs/standards/security.md`
```

---

## 5. Missing Constraints (Non-Functional Requirements)

### The Problem
Omitting size limits, security rules, or error contracts produces insecure, toy implementations.

**❌ Bad Example:**
```markdown
- Create endpoint to upload profile images
- Store files and return URL
```

### The Solution
Specify security, performance, storage, access control, and error contracts explicitly:

**✅ Good Example:**
```markdown
## Constraints & Non-Functional Requirements

### Security
- Validate MIME type via magic bytes (JPEG, PNG, WebP only — never trust filename extensions)
- Max file size: 5MB (reject with `413 Payload Too Large`)
- Generate random UUID object keys (prevent path traversal)
- Scan uploads before marking public

### Storage & Performance
- Stream directly to object storage (S3/R2/GCS), never store binaries in PostgreSQL
- Return short-lived signed URLs (1-hour TTL); resize thumbnails asynchronously

### Access Control
- Authenticated users may only update their own avatar
- Rate limit: max 10 uploads/hour per user
```

---

## 6. Implicit Dependencies

### The Problem
Naming external services without versions, extensions, env vars, or startup order stalls autonomous agents.

**❌ Bad Example:**
```markdown
- Add caching and Stripe billing
- Use PostgreSQL full-text search
```

### The Solution
Pin versions, extensions, environment variables, and setup commands explicitly:

**✅ Good Example:**
````markdown
## Prerequisites
- [ ] PostgreSQL 17/18 with `pg_trgm` extension enabled
- [ ] Valkey 8 / Redis 8 running locally
- [ ] Stripe test credentials configured

## Dependencies (`package.json`)
```json
{
  "dependencies": {
    "ioredis": "^5.4.0",
    "stripe": "^18.0.0",
    "pg": "^8.13.0",
    "argon2": "^0.41.0"
  }
}
```

## Required Environment Variables (`.env.example`)
```bash
VALKEY_URL=redis://localhost:6379
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
DATABASE_URL=postgresql://user:pass@localhost:5432/myapp
```

## Setup Sequence
1. `npm ci`
2. `npm run db:migrate`
3. `npm test`
````

---

## 7. Ambiguous Success Criteria

### The Problem
Subjective criteria (`"fast enough"`, `"clean code"`, `"good coverage"`) cannot be verified automatically.

### The Solution
Attach an executable verification command to every criterion:

**✅ Good Example:**
````markdown
## Verification Gates

- API p95 latency <200ms: `npm run benchmark`
- Unit & integration tests pass with ≥85% coverage: `npx vitest run --coverage`
- Zero lint or type errors: `npm run lint && npm run typecheck`
- Zero HIGH/CRITICAL dependency vulnerabilities: `npm audit --audit-level=high`
````

---

## 8. Missing Test Strategy & Test-Gaming Risks

### The Problem
Writing `"add tests"` invites shallow tests that mock away real logic or only test the happy path.

### The Solution
Specify exact test files, real scenarios (happy, error, edge cases), and disallow test weakening:

**✅ Good Example:**
````markdown
## Testing Requirements

### Unit Tests (`tests/unit/password.test.ts`)
```typescript
import { describe, it, expect } from 'vitest';
import { hashPassword, verifyPassword } from '../../backend/services/password';

describe('password service', () => {
  it('verifies valid password and rejects invalid password', async () => {
    const hash = await hashPassword('CorrectPass123!');
    expect(await verifyPassword('CorrectPass123!', hash)).toBe(true);
    expect(await verifyPassword('WrongPass', hash)).toBe(false);
  });

  it('throws ValidationError on empty password', async () => {
    await expect(hashPassword('')).rejects.toThrow('ValidationError');
  });
});
```

### Integration Tests (`tests/integration/auth-api.test.ts`)
- `POST /api/auth/login` with valid credentials → `200` + JWT
- `POST /api/auth/login` with wrong password → `401` + `INVALID_CREDENTIALS`
- `POST /api/auth/login` with missing fields → `400` + `VALIDATION_ERROR`

### Test Integrity Rule
- Do NOT skip tests, loosen assertions, or mock the unit under test to force green runs.
````

---

## 9. Lack of Error Scenarios

### The Problem
Documenting only `200 OK` happy paths leaves error codes, status codes, and retry behavior undefined.

### The Solution
Document concrete error responses and failure recovery:

**✅ Good Example:**
````markdown
## `POST /api/auth/register` Error Contracts

- **Email already exists (`409 Conflict`):**
  ```json
  {
    "success": false,
    "data": null,
    "error": { "code": "EMAIL_EXISTS", "message": "An account with this email already exists" }
  }
  ```
- **Invalid email or weak password (`400 Bad Request`):**
  ```json
  {
    "success": false,
    "data": null,
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Password must be at least 12 characters",
      "details": { "field": "password" }
    }
  }
  ```
- **Email provider outage:** Commit user creation, enqueue verification email with retry/DLQ, log structured error.
- **Database unavailable (`503 Service Unavailable`):** Never leak SQL errors to client; log full error internally.
````

---

## 10. Monolithic Specifications (and Oversized Phases)

### The Problem
Packing an entire platform (or even 40–50 requirements) into a single agent run overwhelms the agent's effective instruction budget (~150–200 distinct rules/constraints across system prompt + repo rules + spec) and causes silent omissions, regressions, and unreviewable diffs.

**❌ Bad Example:**
```markdown
# PRD: Complete E-Commerce Platform (Single Spec)
1. User authentication & RBAC (35 requirements)
2. Product catalog & search (40 requirements)
3. Shopping cart & promos (30 requirements)
4. Checkout & Stripe billing (40 requirements)
5. Order fulfillment & inventory (35 requirements)
6. Admin dashboard & analytics (40 requirements)
7. Notifications & webhooks (20 requirements)

Total: 240 requirements (far exceeds the 150–200 effective instruction budget!)
```

### The Solution
Decompose into **lean vertical slices of 5–12 requirements** tracked in `feature_list.json`, running each slice in a clean session (or parallel `git worktrees` with disjoint file ownership):

**✅ Good Example:**
```markdown
# PRD: E-Commerce Platform (Vertical Slice Plan)

- Slice 1: Core Auth (register/login/JWT) — 6 requirements → `docs/specs/slice-01-auth.md`
- Slice 2: Product Read & Search API — 8 requirements → `docs/specs/slice-02-catalog.md`
- Slice 3: Cart Mutations & Valkey Persistence — 7 requirements → `docs/specs/slice-03-cart.md`
- Slice 4: Stripe Checkout & Idempotent Webhooks — 9 requirements → `docs/specs/slice-04-checkout.md`
- Slice 5: Order History & Fulfillment Webhooks — 8 requirements → `docs/specs/slice-05-orders.md`
```

---

## 11. Same-Context Self-Review Only

### The Problem
Relying solely on the implementing agent to declare *"I reviewed my code and everything looks great"* misses subtle bugs, missed edge cases, and out-of-scope edits due to self-confirmation bias.

### The Solution
Combine **deterministic hooks** (`PostToolUse` lint/typecheck/tests) with an **independent fresh-context reviewer subagent** that reads only the slice spec and `git diff`.

---

## Summary: PRD Health Checklist

Before handing a PRD slice to a coding agent, verify:

- [ ] Scope is a lean vertical slice (5–12 requirements) with explicit WILL / WILL NOT lists
- [ ] Every requirement has concrete, automatable acceptance criteria and a test command
- [ ] Companion `feature_list.json` tracks machine-readable `passes: bool` state
- [ ] File ownership is explicit (especially when running parallel `git worktrees`)
- [ ] All referenced paths use real repo locations (`AGENTS.md`, `docs/standards/`, etc.) — no fictional `.ai/` directories
- [ ] Runtime and library versions are current and explicitly pinned
- [ ] Security, performance, and error-handling contracts are explicitly defined
- [ ] Deterministic verification hooks and fresh-context review are wired into the workflow
