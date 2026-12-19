# Requirement Specification Template

Keep each requirement concise, self-contained, and machine-verifiable (aim for 40–80 lines, not a 450-line essay).

---

## `[REQ-XXX]` [Requirement Title]

- **Priority:** `MUST` | `SHOULD` | `MAY`
- **Slice:** `slice-[NN]-[name]`
- **Depends On:** `[REQ-YYY]` (or None)
- **Progress Manifest:** `docs/specs/feature_list.json`

### Behavior
[2–4 sentences describing the exact behavior, domain invariants, and boundaries.]

### Explicit Exclusions
- ❌ [Adjacent behavior intentionally NOT included in this requirement]

### Acceptance Criteria
- [ ] [Observable, testable condition 1]
- [ ] [Observable, testable condition 2]
- [ ] [Edge case / error handling condition]

### Files & Pattern References
- **Create:** `[path/to/new-file.ts]`
- **Modify:** `[path/to/existing-file.ts]`
- **Reference Pattern (read-only):** `[path/to/reference-file.ts]`

### Input / Output & Error Contracts

**Valid Input:**
```json
{
  "field1": "example-value"
}
```

**Success Output (`200` / `201`):**
```json
{
  "success": true,
  "data": { "field1": "value" },
  "error": null
}
```

**Error Cases:**
| Trigger | HTTP Status | Error Code | Behavior |
|---------|-------------|------------|----------|
| Invalid input | `400` | `VALIDATION_ERROR` | Return field-level validation details |
| Unauthenticated | `401` | `UNAUTHORIZED` | Reject before service execution |
| Duplicate / conflict | `409` | `CONFLICT` | Do not mutate existing record |
| Downstream failure | `503` | `SERVICE_UNAVAILABLE` | Log structured error; never leak internals |

### Security & Performance Constraints
- **Security:** [e.g., strict Zod validation, Argon2id hashing, parameterized SQL, owner-scoped authorization]
- **Performance:** [e.g., <200ms p95, single indexed query, no N+1 loops]

### Verification & Tests
- **Test File:** `[tests/unit/feature.test.ts]`
- **Test Command:** `[npx vitest run tests/unit/feature.test.ts]`
- **Required Cases:**
  - Happy path returns expected contract
  - Invalid input throws `ValidationError` / returns `400`
  - Unauthorized/forbidden caller rejected with `401`/`403`
  - Edge cases: [list specific boundary inputs]

### Documentation Example (Optional)
````typescript
/**
 * Concise description of function behavior.
 *
 * @param input - Validated input payload
 * @returns Result object
 * @throws ValidationError when input fails schema checks
 */
````

### Definition of Done
- [ ] `test_command` exits `0` without skipping or weakening assertions
- [ ] `npm run typecheck && npm run lint` pass with zero errors
- [ ] `docs/specs/feature_list.json` updated (`"passes": true`)
- [ ] Approved by fresh-context reviewer subagent against acceptance criteria
