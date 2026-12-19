# Security-by-Design Reference

## Table of Contents
1. Security Architecture Principles & Standards
2. Authentication Foundation
3. Authorization Patterns (RBAC, ABAC, ReBAC, RLS)
4. API & Browser Security
5. Data Protection, TLS 1.3 & Post-Quantum Readiness
6. Zero Trust & Sidecarless Service Mesh
7. Secrets Management & Workload Identity
8. Security & Supply Chain Checklist by Stage
9. Threat Modeling (STRIDE + AI/Agentic)

---

## 1. Security Architecture Principles & Standards

These principles come from Saltzer & Schroeder (1975), **OWASP Top 10:2025**, **OWASP Top 10 for LLM & Agentic Applications (2026)**, **NIST SP 800-160**, **NIST SP 800-63B-4 (2025)**, and **NIST CSF 2.0**.

### Economy of Mechanism
Keep security designs as simple as possible. Complex security is broken security — it's harder to verify, harder to maintain, and more likely to contain flaws. Prefer well-understood, battle-tested security libraries over custom implementations.

### Fail-Safe Defaults
Base access decisions on permission (allowlist), not exclusion (denylist). When a system fails or encounters an unexpected state (OWASP A10:2025), it must **fail closed** and deny access by default. A user or agent should have no access until explicitly granted.

### Complete Mediation
Check authorization on every access to every resource (including inside every API route, Server Action, background job, and MCP tool call). Never rely solely on edge middleware as the only authorization check.

### Least Privilege
Every component, service, user, and AI agent should operate with the minimum permissions necessary. Database connections should use read-only credentials when only reading. Agents should receive short-lived, delegated, task-scoped tokens — never ambient admin credentials.

### Defense in Depth
Never rely on a single security control. Layer your defenses: input validation at the edge AND in the service, authentication at the API gateway AND verified in the service, row-level security in the database, and encryption in transit AND at rest.

### Secure by Default
The default configuration of any system should be secure. Insecure behavior should require explicit opt-in with clear documentation of the risks. Configuration files, APIs, and frameworks should produce secure behavior when used with default settings.

### Don't Trust Services
External services, internal microservices, and AI tool/MCP outputs should all be treated as potentially untrusted. Validate all inputs across every boundary. Use mTLS / cryptographic workload identity for service-to-service communication and apply rate limits even internally.

---

## 2. Authentication Foundation

Authentication answers: "Who are you?" Get this right early — retrofitting authentication is painful and error-prone.

### Recommended Approach by Stage

**Stage 0–1 (most projects)**: Use a managed identity provider.
- Auth0, Clerk, Firebase Auth, AWS Cognito, or Supabase Auth
- Why: Authentication is a solved problem with critical security implications. Don't build your own unless you have a specific, justified reason.
- Implement: **OAuth 2.1 + OpenID Connect** (mandatory **PKCE `S256`** for all clients, exact redirect URI matching, no Implicit or ROPC flows) for user-facing auth; short-lived signed tokens or mTLS for service-to-service.

**Stage 2+ (if needed)**: Self-hosted identity (Keycloak, Ory) for control and compliance.
- Only when regulatory requirements or scale demands justify the operational cost.

### Passkeys / WebAuthn (Primary) & Password Standards
Aligned with **NIST SP 800-63B-4 (2025)**:
- **Passkeys / WebAuthn (FIDO2)** should be the **primary** phishing-resistant authentication mechanism for both consumers and admin/privileged accounts.
- Support TOTP (authenticator apps) as a secondary MFA fallback; avoid SMS OTP for high-value accounts.
- Where passwords are still required: hash with **Argon2id**, screen against known breached-password lists, allow 64+ character passphrases, and avoid arbitrary character-composition rules or forced periodic rotation without compromise evidence.

### JWT Best Practices
- Prefer **`EdDSA` (Ed25519)** or **`ES256`** asymmetric signing over `RS256`; use `HS256` only in single-service scenarios with >= 256-bit random secrets.
- Always pin allowed `algorithms` during verification (prevents `alg: none` and `RS256 -> HS256` algorithm confusion) and validate `exp`, `nbf`, `iss`, and `aud` on every request.
- Keep access tokens short-lived (5–15 minutes) with rotating refresh tokens stored in `HttpOnly; Secure; SameSite=Lax` cookies (never `localStorage`).
- Include only minimal claims (subject ID, tenant, minimal scopes — never sensitive PII).
- Consider sender-constrained tokens (**DPoP** or mTLS-bound tokens) for high-security APIs.

---

## 3. Authorization Patterns (RBAC, ABAC, ReBAC, RLS)

Authorization answers: "What are you allowed to do?" Broken Access Control (OWASP A01:2025) remains the #1 web risk.

### Role-Based Access Control (RBAC)
**When**: Straightforward applications with coarse, predictable roles.
```
Roles: admin, editor, viewer
Permissions: create_post, edit_post, delete_post, view_post
Mapping: admin → all, editor → create/edit/view, viewer → view
```
- Keep roles coarse-grained (under 10 roles)
- Check permissions in code (`user.has_permission("edit_post")`), not hardcoded role names

### Attribute-Based Access Control (ABAC)
**When**: Contextual policy rules (department, clearance level, IP/device posture, business hours).
```
Rule: user.department == resource.department AND user.clearance >= resource.classification
```
- Evaluate via a dedicated policy engine (**Open Policy Agent / OPA** or **Cedar**) for testability and auditability.

### Relationship-Based Access Control (ReBAC / Zanzibar)
**When**: Fine-grained sharing, nested folders/orgs/teams, Google-Docs-style permissions, or delegated AI-agent access where "who can access what" depends on graph relationships (`user -> member -> team -> editor -> document`).
- Implement with a Zanzibar-inspired authorization engine (**OpenFGA** or **SpiceDB**) instead of writing brittle ad-hoc recursive SQL join checks.

### Row-Level Security (RLS)
**When**: Multi-tenant applications where users should only see their tenant's data.
- Enforce PostgreSQL RLS policies at the database level as a backstop AND enforce tenant/owner checks in application code (defense in depth).
- For RAG/AI systems, enforce tenant and document ACL filtering **at vector retrieval time** (metadata pre-filtering), never in the LLM prompt.

### Authorization Architecture
```
[API Gateway] → Authentication (verify OAuth 2.1 / JWT / Passkey session)
     │
     v
[Service] → Authorization check (RBAC / OPA / Cedar / OpenFGA / SpiceDB)
     │
     v
[Data / Vector Layer] → Row-level security & retrieval-time tenant ACLs
```

---

## 4. API & Browser Security

### Input Validation & SSRF Defense
- Validate ALL input at every trust boundary using strict runtime schemas (JSON Schema, Zod, Pydantic) — reject unexpected fields.
- **SSRF (CWE-918, merged into OWASP A01:2025):** Any server-side outbound HTTP request triggered by user input (webhooks, link previews, PDF generators, MCP servers) must allowlist schemes/hosts, validate resolved IPs against loopback/RFC1918/cloud-metadata ranges (`169.254.169.254`, `metadata.google.internal`), and re-validate redirects.

### Browser Security Headers
Enforce on all web responses:
- `Content-Security-Policy`: restrictive `default-src 'self'`, nonce/`'strict-dynamic'` for scripts, `object-src 'none'`, `base-uri 'none'`, and **`frame-ancestors 'none'`** (supersedes legacy `X-Frame-Options`).
- `Cross-Origin-Opener-Policy: same-origin` (**COOP**) and `Cross-Origin-Resource-Policy: same-origin` (**CORP**) for cross-origin isolation against XS-Leaks/Spectre.
- `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload` (**HSTS**), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`.

### Rate Limiting & CORS
- Apply rate limiting at the API gateway / edge layer (per-user, per-IP, and per-tenant token/spend budgets for AI endpoints); return `429 Too Many Requests` with `Retry-After`.
- Never use `Access-Control-Allow-Origin: *` with credentials or blindly reflect the `Origin` header; allowlist exact origins.

### API Authentication
- Public APIs: OAuth 2.1 tokens or scoped API keys (never pass secrets in URL query parameters).
- Outbound/inbound webhooks: verify HMAC signatures in constant time with replay-window checks (Standard Webhooks).
- HTTPS everywhere — no exceptions.

---

## 5. Data Protection, TLS 1.3 & Post-Quantum Readiness

### Encryption in Transit & Post-Quantum Cryptography (PQC)
- **TLS 1.3 everywhere** (disable TLS 1.0/1.1; allow TLS 1.2 strong suites only where legacy clients require it). No "internal network so plaintext is fine."
- **PQC hybrid key exchange:** Enable hybrid post-quantum TLS key exchange (e.g., **`X25519MLKEM768`** based on **NIST FIPS 203 ML-KEM**) at edge/load balancers (supported by modern browsers, Cloudflare, AWS/GCP load balancers, OpenSSL 3.5+) to defend long-lived confidential data against **Harvest-Now-Decrypt-Later (HNDL)** attacks.
- Plan cryptographic agility for **NIST FIPS 204 (ML-DSA)** digital signatures for long-lived code-signing and PKI hierarchies.
- Use mTLS for service-to-service traffic in production.

### Encryption at Rest
- Encrypt sensitive data at rest (envelope encryption / column-level encryption for PII & secrets, full-disk encryption everywhere else).
- Use cloud KMS (AWS KMS, GCP KMS, Azure Key Vault) or OpenBao/Vault Transit for key management with automated annual rotation.
- Never store encryption keys alongside encrypted data.

### Data Classification & PII Handling
Classify all data (**Public**, **Internal**, **Confidential**, **Restricted**):
- Minimize collection, enforce retention/deletion policies, audit access to PII, support GDPR/CCPA export & erasure, and anonymize data in non-production environments.

---

## 6. Zero Trust & Sidecarless Service Mesh

In a zero-trust architecture, network location confers zero trust. Every workload identity and request is cryptographically authenticated and authorized.

### Modern Implementation Pattern (Sidecarless + SPIFFE/SPIRE)
Traditional per-pod sidecar proxies add heavy CPU/memory overhead and lifecycle complexity. Modern zero-trust meshes favor **sidecarless architectures** paired with **SPIFFE / SPIRE** workload identity:

```
[Workload A (SPIFFE ID: spiffe://prod/ns/orders/sa/api)]
        │  mTLS (L4 node proxy / eBPF kernel datapath)
        v
[Istio Ambient Mesh (ztunnel + waypoint) OR Cilium eBPF Mesh]
        │  L4/L7 Authorization Policy + Audit Log
        v
[Workload B (SPIFFE ID: spiffe://prod/ns/billing/sa/worker)]
```

### Key Components
- **Cryptographic Workload Identity (SPIFFE / SPIRE):** Short-lived X.509 SVIDs or JWT-SVIDs attested automatically per workload (replacing static service API keys).
- **Sidecarless mTLS & Policy:** **Istio Ambient Mesh** (node-level `ztunnel` + optional L7 waypoints) or **Cilium eBPF** (kernel-level identity enforcement + WireGuard/IPsec/mTLS) for lower overhead than per-pod sidecars.
- **Policy-as-Code & Audit Logging:** Declarative allowlists defining which SPIFFE identities can invoke which endpoints/methods, with every decision logged.

### Practical Progression
- **Stage 1**: Short-lived signed tokens (OIDC/JWT) or mTLS between services.
- **Stage 2**: Sidecarless mesh (**Istio Ambient** or **Cilium**) + **SPIFFE/SPIRE** workload identities.
- **Stage 3**: Full continuous zero-trust with L7 policy-as-code, automated SVID rotation, and security chaos testing.

---

## 7. Secrets Management & Workload Identity

### Rules
1. **Prefer keyless identity first:** Use **OIDC Workload Identity Federation** (GitHub Actions OIDC, AWS IRSA / Pod Identity, GCP Workload Identity, SPIFFE) instead of static long-lived secrets whenever possible.
2. **Never commit secrets to version control** or bake them into container image layers.
3. **Use a secrets manager:** **OpenBao** (Linux Foundation open-source Vault fork), HashiCorp Vault, AWS Secrets Manager, GCP Secret Manager, or Azure Key Vault.
4. **Rotate secrets automatically** on a schedule and isolate secrets strictly per environment.
5. **Audit secret access** and maintain a < 15-minute emergency revocation/rotation runbook.

### Pattern for Applications
```
Application starts
  → Authenticates via workload identity (OIDC / IAM role / SPIFFE)
  → Fetches secret from secrets manager at runtime
  → Keeps in memory (never on disk) with short TTL refresh
```

---

## 8. Security & Supply Chain Checklist by Stage

**Supply chain security starts at Stage 0 — NOT at 10M users.** Compromised dependencies and unpinned CI pipelines affect startups and enterprises equally.

### Stage 0: MVP
- [ ] TLS 1.3 / HTTPS everywhere (HSTS enabled)
- [ ] Managed auth provider (OAuth 2.1 + PKCE, Passkeys/WebAuthn support)
- [ ] Strict schema input validation & parameterized queries (SQLi/SSRF protection)
- [ ] Secrets externalized (never in code); pre-commit & CI secret scanning (`gitleaks` / `trufflehog`)
- [ ] **Supply chain baseline:** Committed lockfiles (`package-lock.json`, `uv.lock`, `Cargo.lock`), frozen CI installs, automated dependency scanning (`osv-scanner` / `trivy` / `npm audit`), and verification against slopsquatting/typosquatting
- [ ] **CI/CD baseline:** GitHub Actions pinned to full commit SHAs, `persist-credentials: false`, least-privilege `GITHUB_TOKEN`, OIDC cloud auth (no static CI keys)
- [ ] Strict CORS allowlist and rate limiting on auth & expensive endpoints

### Stage 1: Product-Market Fit
- [ ] Everything in Stage 0, plus:
- [ ] Phishing-resistant MFA (Passkeys/WebAuthn) required for admin accounts
- [ ] Row-level security (and retrieval-time ACLs for RAG/AI) for multi-tenant data
- [ ] Structured security audit logging (auth, authz denials, privilege changes) without logging PII/secrets
- [ ] Modern browser security headers (`CSP` with `frame-ancestors 'none'`, `HSTS`, `COOP`, `CORP`, `X-Content-Type-Options`)
- [ ] **Supply chain hardening:** Automated **SBOM** generation (CycloneDX/SPDX), SAST (`semgrep`/`CodeQL`), container image scanning (`trivy`), and signed build provenance (**SLSA** / **Sigstore `cosign`**)
- [ ] Encrypted backups, tested restore procedure, and documented incident response plan

### Stage 2: Growth
- [ ] Everything in Stage 1, plus:
- [ ] Service-to-service mTLS + cryptographic workload identity (SPIFFE/SPIRE or sidecarless mesh)
- [ ] Centralized policy engine (OPA/Cedar or OpenFGA/SpiceDB ReBAC)
- [ ] API Gateway (and AI Gateway for LLM workloads) with centralized auth, quotas, and spend caps
- [ ] Annual penetration testing, automated secret rotation, and SIEM/security alerting
- [ ] Compliance alignment (SOC 2, ISO 27001, GDPR/CCPA) and PQC hybrid TLS enabled at edge

### Stage 3: Mass Scale
- [ ] Everything in Stage 2, plus:
- [ ] Full zero-trust sidecarless service mesh with L7 policy-as-code
- [ ] Automated threat detection/response, bug bounty program, and regular red team exercises
- [ ] Full SLSA Level 3 hermetic signed builds and continuous artifact verification at admission
- [ ] Security chaos engineering (simulated credential compromise, policy bypass drills)

---

## 9. Threat Modeling (STRIDE + AI/Agentic)

For every new feature or significant architecture change, spend 30 minutes on lightweight threat modeling.

### STRIDE Categories
- **S**poofing: Can an attacker impersonate a user, service, or agent identity?
- **T**ampering: Can an attacker modify data, tool schemas, memory, or artifacts in transit or at rest?
- **R**epudiation: Can a user or agent deny performing an action? (Are tool calls and authz events audited?)
- **I**nformation Disclosure: Can an attacker exfiltrate PII, secrets, or cross-tenant RAG documents?
- **D**enial of Service: Can an attacker exhaust compute, DB connections, or LLM token budgets (**Denial-of-Wallet**)?
- **E**levation of Privilege: Can a user or hijacked agent invoke privileged tools/endpoints or bypass tenancy?

### Additional Threat Modeling for AI & Agentic Systems (OWASP LLM & Agentic 2026)
Whenever a feature includes LLMs, RAG, agents, or MCP tools, explicitly evaluate:
1. **Indirect Prompt Injection & Goal Hijack (LLM01 / ASI01):** What untrusted external content (web pages, emails, PDFs, DB fields, tool outputs) enters the model context, and what deterministic guardrails sit *outside* the LLM?
2. **Tool Misuse & MCP Poisoning (ASI02 / ASI04):** Are MCP servers pinned/verified against tool-description poisoning and rug pulls? Are tool inputs strictly schema-validated on the server?
3. **Confused-Deputy & Excessive Agency (LLM06 / ASI03):** Does the agent act with a narrowly scoped, user-delegated token, and do destructive/financial/external side effects require explicit human approval?
4. **RAG Cross-Tenant Leakage & Memory Poisoning (LLM08 / ASI06):** Are document ACLs enforced in the retrieval query itself, and is untrusted data prevented from poisoning persistent agent memory?
5. **Untrusted Output & Code Execution (LLM05 / ASI05):** Is LLM output treated as untrusted before rendering/querying, and is any agent-generated code executed strictly inside an ephemeral sandbox (gVisor/Firecracker/WASM)?

### Process
1. Draw the data flow diagram (including LLM/RAG/MCP/tool boundaries)
2. Identify every trust boundary crossing
3. Walk STRIDE (+ AI/Agentic checklist where applicable) across each crossing
4. Decide for each threat: **mitigate**, **accept** (documented with owner), or **transfer**
5. Record findings in the design doc or linked ADR
