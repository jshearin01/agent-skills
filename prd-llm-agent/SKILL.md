---
name: prd-llm-agent
description: Create Product Requirements Documents (PRDs) and executable specifications optimized for implementation by LLM coding agents (Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot Agent Mode, Windsurf, Cline/Roo Code, OpenCode, Devin, Kiro, Antigravity). Use when building PRDs or Spec-Driven Development (SDD) specs for autonomous AI coding agents, converting existing PRDs for AI implementation, or designing vertical-slice specs with machine-readable verification gates.
---

# PRD for LLM Coding Agents

Create lean, executable Product Requirements Documents (PRDs) optimized for **Spec-Driven Development (SDD)** with autonomous AI coding agents.

## Core Principles

### 1. Specifications as Executable Interfaces
PRDs for LLM coding agents differ fundamentally from traditional stakeholder PRDs:

- **Explicit scope boundaries:** Agents cannot infer exclusions from omission. State both **In Scope** and **Explicit Exclusions**.
- **Lean vertical slices over massive phases:** Target **5–12 cohesive, shippable requirements per vertical slice** (end-to-end DB → API → tests → UI) instead of 30–50 requirements in a single horizontal layer.
- **Effective context discipline:** Even with 200K–1M+ token windows, instruction-following accuracy degrades as unrelated requirements and context rot accumulate. Keep each active slice focused (~1–2K tokens) and reference repository files by path instead of duplicating code or schemas.
- **Machine-verifiable acceptance criteria:** Every requirement must map to a concrete command, test, schema, or state assertion — never subjective prose.

### 2. Machine-Readable Progress & Deterministic Verification
Long-running multi-session agent workflows fail when progress lives only in chat history or unchecked Markdown prose:

- **Machine-readable feature state (`feature_list.json`):** Track each slice/requirement with an ID, verification command, and `passes: false | true` flag so any fresh agent session can resume deterministically.
- **Deterministic hooks (`PostToolUse` / CI hooks):** Enforce formatting, linting, type checking, and unit tests automatically via harness hooks instead of hoping the model remembers to run them.
- **Fresh-context reviewer subagents:** Never rely solely on the implementing agent grading its own work in the same context (self-confirmation bias). Run an independent fresh-context reviewer subagent against the spec and `git diff`.
- **Parallel `git worktrees`:** When splitting slices across parallel agents, assign **disjoint file ownership** per worktree to prevent merge conflicts.

### 3. Explicit Boundaries Are Mandatory
State every boundary positively:
- ❌ Implied: Don't mention authentication (assuming the agent won't add it)
- ✅ Explicit: `"Do NOT implement user authentication in this slice. Authentication is scoped to Slice 3."`

---

## PRD Structure

### Executive Summary

````markdown
## Executive Summary

**Project:** [Name]
**Purpose:** [1–2 sentence description]
**Success Criteria:** [Key measurable outcomes]
**Target Milestone:** [Milestone / release target]
**Strategic Alignment:** [How this fits product strategy]
````

### Strategic Context

````markdown
## Strategic Context

**Business Value:** [Why this matters to the business]
**User Pain Point:** [Specific problem being solved]
**Non-Goals:** [What this project intentionally does NOT solve]
````

### Vertical Slice Plan & File Ownership

Break work into lean, testable vertical slices (5–12 requirements each) that can be verified independently — and parallelized safely across `git worktrees` when file ownership is disjoint:

````markdown
# Slice 1: [Name] (Target: 1 focused PR / session)

## Scope (WILL Implement)
- Feature A with specific behavior
- Feature B following existing pattern in `backend/services/user.ts`
- Feature C using library X

## Explicit Exclusions (WILL NOT Implement)
- ❌ Authentication (Slice 3)
- ❌ Rate limiting (Slice 4)
- ❌ Real-time sync (Slice 5)

## File Ownership (for Parallel `git worktrees`)
- **Owns (create/modify):** `backend/api/orders/**`, `backend/services/orders/**`, `tests/orders/**`
- **Read-only references:** `backend/utils/errors.ts`, `database/schema.sql`
- **Do NOT touch:** `backend/api/auth/**`, `frontend/billing/**`

## Prerequisites
- [ ] Database migration `001` applied
- [ ] Local dev stack healthy (`docker compose up -d`)

## Dependencies & Runtime Baseline
- Node.js 24/26 LTS
- PostgreSQL 17/18
- Valkey 8 / Redis 8
- Stripe SDK (latest pinned major version in `package.json`, explicit API version in client config)

## Verification Gates (Automated + Hooks)
1. `npm test` (Vitest / Jest 30 — all tests pass, ≥85% coverage)
2. `npm run typecheck` (0 TypeScript errors)
3. `npm run lint` (0 errors, 0 warnings)
4. Update `docs/specs/feature_list.json` (`passes: true` only after tests pass)
5. Fresh-context reviewer subagent audits `git diff` against acceptance criteria
````

### Machine-Readable Progress State (`feature_list.json`)

Maintain a companion JSON file alongside your PRD so multi-session agents have a deterministic source of truth:

```json
{
  "spec": "docs/specs/auth-prd.md",
  "slice": "slice-1-auth-core",
  "features": [
    {
      "id": "REQ-001",
      "title": "JWT Token Generation",
      "priority": "MUST",
      "test_command": "npx vitest run tests/auth/jwt.test.ts",
      "passes": false
    },
    {
      "id": "REQ-002",
      "title": "Token Validation Middleware",
      "priority": "MUST",
      "test_command": "npx vitest run tests/middleware/auth.test.ts",
      "passes": false
    }
  ]
}
```

### Functional Requirements

Use a concise, testable requirement format:

````markdown
## Feature: User Authentication

**[REQ-001] JWT Token Generation** (MUST)
The system MUST generate short-lived signed JWT access tokens upon valid login.

Acceptance Criteria:
- [ ] Access token includes `sub` (user ID), `email`, and `role` claims
- [ ] Access token expires after 15 minutes (paired with rotating refresh token)
- [ ] Signed with asymmetric RS256/EdDSA (or HS256 with rotated KMS secret for single-service apps)
- [ ] Invalid credentials return `401` with uniform error message (no user enumeration)

Reference Pattern: `backend/services/token.ts`
Test: `npx vitest run tests/auth/jwt.test.ts`

**[REQ-002] Token Validation Middleware** (MUST)
The system MUST validate bearer JWTs on protected endpoints.

Acceptance Criteria:
- [ ] Extracts bearer token from `Authorization` header
- [ ] Missing, expired, or malformed tokens return `401`
- [ ] Valid tokens attach typed `req.user`

Reference Pattern: `backend/middleware/auth.ts`
Test: `npx vitest run tests/middleware/auth.test.ts`
````

### Technical Specifications

````markdown
## Technical Architecture

### Technology Stack (Modern Baseline)
- Runtime & Framework: Node.js 24/26 LTS with Express 5 (native async error propagation)
- Database: PostgreSQL 17/18
- Caching / Ephemeral State: Valkey 8 / Redis 8
- Testing: Vitest (or Jest 30)
- API Specification: OpenAPI 3.1

### File Structure
```text
backend/
  api/
    routes/        # Route definitions
    controllers/   # Request handlers
    services/      # Business logic
    repositories/  # Data access layer
  middleware/      # Express 5 middleware
  utils/           # Shared utilities (errors, logger)
tests/             # Unit, integration, and conformance tests
```

### Code Standards
Follow repository instructions in `AGENTS.md` and `docs/standards/coding-standards.md`.

Key invariants:
- TypeScript `strict: true`
- Public APIs documented in OpenAPI 3.1
- Error handling: always throw typed `AppError` subclasses (`backend/utils/errors.ts`)
- Structured logging only (no `console.log` in production code)

### Database Schema
Reference `database/schema.sql` (do not duplicate full DDL in the PRD).
Tables for this slice:
- `users (id, email, password_hash, created_at)`
- `sessions (id, user_id, token_hash, expires_at)`

### API Design
Follow REST conventions in `docs/standards/api-design.md` (OpenAPI 3.1, RFC 9457 `application/problem+json` or consistent error envelope).

Endpoints for this slice:
```text
POST   /api/auth/login      # Authenticate user
POST   /api/auth/logout     # Revoke session
POST   /api/auth/refresh    # Rotate refresh token
GET    /api/auth/me         # Current authenticated user
```

Response format:
```json
{
  "success": true,
  "data": {},
  "error": null
}
```

Error format:
```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "ERROR_CODE",
    "message": "User-friendly message",
    "details": {}
  }
}
```
````

### Non-Functional Requirements

````markdown
## Non-Functional Requirements

### Performance
- API response time: <200ms (p95)
- Database query time: <50ms (p95)
- Cache hit rate: >80%

### Security
- Passwords MUST be hashed with **Argon2id** (OWASP recommended parameters; e.g., `argon2` package)
- Tokens MUST use `crypto.randomBytes(32)` and be stored hashed in the database
- All inputs validated at API boundaries with strict schemas (e.g., Zod)
- Parameterized SQL queries only; CSRF/origin checks for cookie-based mutations

### Reliability & Maintainability
- Error rate <0.1%; transient upstream retries with exponential backoff + jitter
- Code coverage ≥85% overall, 100% on auth/payment critical paths
- Zero linter warnings and zero TypeScript errors
````

### Error Handling & Testing Standards

````markdown
## Error Handling & Testing

### Error Class Usage (`backend/utils/errors.ts`)
```typescript
// Correct — Express 5 automatically forwards rejected async promises to error middleware
throw new AppError('User not found', 'USER_NOT_FOUND', 404);

// Incorrect
throw new Error('User not found');
```

### Unit & Integration Test Example (Vitest)
```typescript
import { describe, it, expect } from 'vitest';
import { hashPassword, verifyPassword } from '../../backend/services/password';

describe('password service (Argon2id)', () => {
  it('verifies matching password and rejects wrong password', async () => {
    const hash = await hashPassword('CorrectHorseBattery99!');
    expect(await verifyPassword('CorrectHorseBattery99!', hash)).toBe(true);
    expect(await verifyPassword('WrongPassword', hash)).toBe(false);
  });
});
```
````

---

## Spec-Driven Implementation Workflow

### 1. Plan & Disjoint Slicing
Before editing code, the agent produces a short file plan (files created/modified, test files, migration rollback) and confirms it stays inside the slice's file ownership boundaries.

### 2. Iterative Build + Deterministic Hooks
For each requirement in `feature_list.json`:
1. Write or update failing tests first (TDD where practical).
2. Implement the vertical slice cleanly.
3. Let deterministic **agent hooks** (`PostToolUse` format/lint/typecheck) and targeted tests verify every edit immediately.
4. Flip `"passes": true` in `feature_list.json` only after the requirement's test command exits `0`.

### 3. Independent Fresh-Context Review
Before opening a PR or merging a worktree:
- Spawn a **fresh-context reviewer subagent** with only the PRD slice, `feature_list.json`, and `git diff`.
- Require it to check for missed acceptance criteria, scope creep, weakened/skipped tests, security flaws, and adherence to `AGENTS.md`.

### 4. Git Integration
Commit cleanly with Conventional Commits (`feat(auth): implement Argon2id login and JWT middleware`).

---

## Reference Files

| File | Purpose |
|------|---------|
| [`references/best-practices.md`](references/best-practices.md) | SDD specificity, deterministic hooks, fresh-context subagent review, `git worktree` parallelism, conformance testing, context engineering |
| [`references/anti-patterns.md`](references/anti-patterns.md) | Common PRD failure modes (vague specs, monolithic slices, implicit deps, missing constraints) with corrected examples |
| [`references/agents-context.md`](references/agents-context.md) | Modern coding agent ecosystem, `AGENTS.md`, `.cursor/rules/*.mdc`, `.github/instructions/*.instructions.md`, `.agents/skills/`, MCP context trade-offs |

## Templates

| Template | Purpose |
|----------|---------|
| [`assets/prd-template.md`](assets/prd-template.md) | Lean, SDD-ready full PRD template with vertical slices and `feature_list.json` schema |
| [`assets/phase-template.md`](assets/phase-template.md) | Single vertical-slice / phase specification template with file-ownership bounds |
| [`assets/requirements-template.md`](assets/requirements-template.md) | Crisp individual requirement specification template |

---

## Examples

### Example 1: Focused Feature Slice
**User Request:** "Create a PRD for adding email verification to user registration"

````markdown
# PRD: Email Verification

## Executive Summary
Add cryptographically secure email verification to user registration to prevent unverified spam accounts.

## Slice 1: Email Verification Core (6 requirements)

### Scope
- Verification token generation (32 random bytes, stored as SHA-256 hash)
- Transactional verification email dispatch via queue
- `POST /api/auth/verify-email` endpoint + `users.email_verified_at` column

### Explicit Exclusions
- ❌ Password reset (separate spec)
- ❌ Email address change verification (Slice 2)
- ❌ SMS / phone verification (non-goal)

### Sample Requirement
**[REQ-001] Generate Verification Token** (MUST)
- [ ] Generates 32-byte token via `crypto.randomBytes(32).toString('hex')`
- [ ] Stores only SHA-256 digest in `email_verification_tokens` with 24h TTL
- [ ] Single-use: verifying marks token consumed atomically
- Test: `npx vitest run tests/auth/verification-token.test.ts`
````

### Example 2: Multi-Slice Collaborative Document Editor
**User Request:** "Create a PRD for building a real-time collaborative document editor"

````markdown
# PRD: Real-Time Collaborative Document Editor

## Executive Summary
Build a multi-user collaborative document editor with conflict-free real-time synchronization, offline editing, and live presence indicators.

## Vertical Slices

### Slice 1: Document Persistence & CRUD (8 requirements)
- Scope: Create/read/update/delete documents in PostgreSQL 17/18 with version history snapshots
- Exclusions: WebSockets, CRDT sync, live cursors

### Slice 2: CRDT Sync Engine & WebSocket Transport (10 requirements)
- Scope: Conflict-free replicated data types (**CRDTs via Yjs or Automerge**) over WebSockets with Valkey 8 / Redis 8 pub/sub fan-out across server instances
- Prerequisites: Slice 1 complete, Valkey 8 running
- Exclusions: Presence cursors, commenting, offline conflict UI

### Slice 3: Presence, Awareness & Offline Reconnect (7 requirements)
- Scope: Live collaborator cursors, awareness protocol, automatic CRDT state merge on reconnect
- Prerequisites: Slice 2 complete
````
