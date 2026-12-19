---
name: security-auditor
description: >
  Expert security audit and penetration testing skill for evaluating frontend, backend,
  infrastructure, and AI/agentic code repositories. Use this skill whenever a user wants
  to audit code for security vulnerabilities, find exposed secrets or API keys, check for
  OWASP Top 10:2025 or OWASP LLM/Agentic Top 10 issues, review authentication/authorization
  flaws, identify injection or SSRF vulnerabilities, assess supply-chain and MCP risks, or
  generate a prioritized security report. Trigger on any mention of "security audit",
  "pen test", "penetration test", "security review", "find vulnerabilities", "exposed keys",
  "hardcoded secrets", "security scan", "code security", "OWASP check", "security flaws",
  "MCP security", "prompt injection audit", or whenever the user shares code and asks if
  it is secure. Also trigger when users ask to "check my repo", "review my code for security",
  or "find security issues" even without explicitly naming it a security audit.
---

# Security Auditor — Code Repository Penetration Testing Skill

## Overview

This skill performs systematic security audits of frontend, backend, infrastructure, and
AI/agentic code repositories, following the methodology of a senior penetration tester and
AppSec engineer. It covers:

- **Secrets detection** — hardcoded API keys, cloud/AI tokens, private keys, git history leaks
- **OWASP Top 10:2025 & API Security Top 10** — full coverage of modern web and API risks
- **Frontend & full-stack frameworks** — XSS, RSC/Server Actions, CSP, Trusted Types, CSRF, storage
- **Backend vulnerabilities** — injection, SSRF, broken auth/access control, deserialization, XXE, race conditions, crypto & PQC readiness, exceptional condition handling
- **AI, LLM, Agentic & MCP security** — OWASP LLM & Agentic Top 10 (2026), prompt injection, tool poisoning, RAG ACL leakage, Denial-of-Wallet
- **Dependency & supply chain security** — CVEs, SBOM/SLSA/Sigstore, OIDC Trusted Publishing, slopsquatting, lifecycle scripts
- **Infrastructure, containers & CI/CD** — IaC, non-root hardened images, GitHub Actions `pull_request_target`, OIDC keyless cloud auth
- **Risk-prioritized reporting** — CVSS v4.0, EPSS, and CISA KEV triage with concrete remediations

**Standards referenced:**
- **OWASP Top 10:2025** (A01–A10) and **OWASP API Security Top 10**
- **OWASP Top 10 for LLM Applications (2026)** and **OWASP Top 10 for Agentic Applications (2026: ASI01–ASI10)**
- **CWE Top 25**, **CVSS v4.0**, **EPSS**, and **CISA KEV**
- **NIST SP 800-53 Rev 5**, **NIST SP 800-63B-4 (2025)**, **NIST SP 800-218 (SSDF)**, **NIST CSF 2.0**, and **NIST FIPS 203/204** (PQC)

### OWASP Top 10:2025 Reference Map

| ID | Category | Key Audit Focus |
|---|---|---|
| **A01:2025** | Broken Access Control *(absorbs SSRF)* | IDOR/BOLA, BFLA, privilege escalation, CORS, open redirects, SSRF (CWE-918), RSC/Server Action authz |
| **A02:2025** | Security Misconfiguration | Debug flags, default creds, permissive CSP/CORS, cloud bucket/IAM exposure, verbose errors |
| **A03:2025** | Software Supply Chain Failures | Vulnerable/abandoned deps, slopsquatting, unpinned CI actions, unsigned artifacts, lifecycle scripts |
| **A04:2025** | Cryptographic Failures | Weak hashing/ciphers, TLS < 1.3, hardcoded keys, weak RNG, PQC readiness for long-lived data |
| **A05:2025** | Injection | SQLi, NoSQLi, OS command injection, SSTI, XSS, XXE, prompt injection into downstream sinks |
| **A06:2025** | Insecure Design | Missing rate limits, business-logic flaws, TOCTOU/race conditions, missing threat model / agency caps |
| **A07:2025** | Authentication Failures | Weak password hashing, JWT alg confusion, missing MFA/Passkeys, OAuth 2.1/PKCE gaps, session fixation |
| **A08:2025** | Software or Data Integrity Failures | Insecure deserialization, missing SRI/checksums, unsigned webhooks, unverified CI/CD pipelines |
| **A09:2025** | Security Logging & Alerting Failures | Missing auth/authz audit trails, secret/PII leakage in logs (CWE-532), log injection |
| **A10:2025** | Mishandling of Exceptional Conditions | Fail-open catch blocks, partial-state corruption on errors, unhandled async/resource exhaustion |

## Audit Methodology

Follow this 8-phase approach. Adapt depth based on available code (skip Phase 5 if the
repository has no LLM, agent, RAG, or MCP components, and note it as N/A).

1. **Phase 1: Reconnaissance and Repository Triage** — map the stack, entry points, and trust boundaries
2. **Phase 2: Secrets and Exposed Credentials Detection** — scan working tree and git history FIRST
3. **Phase 3: Frontend and Full-Stack Framework Security Audit** — XSS, RSC/Server Actions, CSP, storage, CSRF
4. **Phase 4: Backend Security Audit** — injection, SSRF, auth, access control, crypto, deserialization, race conditions, error handling
5. **Phase 5: AI, LLM, Agentic, and MCP Security Audit** — prompt injection, tool poisoning, RAG ACLs, agency & cost controls
6. **Phase 6: Dependency and Supply Chain Security** — CVEs, SBOM, SLSA, slopsquatting, lifecycle scripts
7. **Phase 7: Infrastructure, Container, and CI/CD Security** — IaC, Docker hardening, GitHub Actions, OIDC
8. **Phase 8: Report Generation and Prioritization** — CVSS v4.0 / EPSS / CISA KEV findings and remediation plan

When given a code repository or files, scan ALL files including tests, docs, scripts, and configs.
Note the tech stack early. Flag both confirmed vulnerabilities and suspicious patterns.

## Phase 1: Reconnaissance and Repository Triage

Map the attack surface before diving into vulnerabilities.

**Identify the tech stack:**
- Frontend / Full-Stack: React (Next.js/RSC, Vite), Vue (Nuxt), Svelte (SvelteKit), Astro, Angular, Expo/React Native
- Backend: Node/TypeScript, Python, Go, Rust, Java/Kotlin, Ruby, PHP
- Database & Cache: PostgreSQL, MySQL, MongoDB, Redis/Valkey, Vector DBs (`pgvector`, Qdrant, Pinecone)
- Auth mechanism: Passkeys/WebAuthn, OAuth 2.1 + OIDC, JWT, server sessions, API keys
- AI / Agentic layer: LLM SDKs, MCP servers/clients (`.mcp.json`, `mcp.json`), RAG pipelines, tool/code sandboxes
- Infrastructure: Docker, Kubernetes, Terraform/OpenTofu, GitHub Actions / GitLab CI, cloud provider

**High-value targets to locate immediately:**
- `.env`, `.env.local`, `.env.production`, `.env.*`
- `config.js`, `config.ts`, `settings.py`, `application.properties`, `application.yml`
- `docker-compose.yml`, `Dockerfile`, `*.tfvars`, `*.tfstate`
- `.aws/credentials`, `id_rsa`, `id_ed25519`, `id_ecdsa`, `*.pem`, `*.key`, `*.p12`, `*.pfx`
- `.github/workflows/`, `.gitlab-ci.yml`, `.mcp.json`, `mcp_config.json`
- `package.json`, `package-lock.json`, `pnpm-lock.yaml`, `bun.lock`, `pyproject.toml`, `uv.lock`, `Cargo.lock`, `go.sum`, `Gemfile.lock`

**Pre-audit questions to answer:**
- Where does untrusted user (or external web/document/tool) input enter the system?
- What authenticates and authorizes users, services, and AI agents?
- Where is sensitive data stored, logged, embedded, and transmitted?
- What external URLs, webhooks, APIs, or MCP servers does the backend call?
- Is there file upload, archive extraction, XML parsing, or deserialization?
- Are there admin-only endpoints, Server Actions, or privileged background jobs?

## Phase 2: Secrets and Exposed Credentials Detection

This is always the FIRST scan. Exposed secrets are highest-impact and easiest to exploit.

### Secret Patterns to Find

Scan ALL files — including comments, fixtures, tests, CI workflows, and documentation:

| Secret Type | Detection Pattern | Notes |
|---|---|---|
| AWS Access Key (Long-Lived) | `AKIA[0-9A-Z]{16}` | Static IAM user key — CRITICAL |
| AWS Temporary STS Key | `ASIA[0-9A-Z]{16}` | Flag if paired with session token/secret |
| AWS Secret Key | 40-char base64/alphanum near `aws_secret` | Rotate immediately if committed |
| GitHub Tokens | `(ghp\|gho\|ghu\|ghs\|ghr)_[A-Za-z0-9]{36}\|github_pat_[A-Za-z0-9_]{22,}` | Personal, OAuth, user-to-server, installation, refresh, fine-grained PAT |
| OpenAI API Key | `sk-(proj\|svcacct)-[A-Za-z0-9_-]{20,}` | Also check legacy `sk-[A-Za-z0-9]{48}` |
| Anthropic API Key | `sk-ant-[A-Za-z0-9_-]{20,}` | CRITICAL — direct billing & data exposure |
| Hugging Face Token | `hf_[A-Za-z0-9]{34,}` | Can push poisoned models or read private datasets |
| npm Access Token | `npm_[A-Za-z0-9]{36}` | Supply chain takeover risk — CRITICAL |
| PyPI API Token | `pypi-[A-Za-z0-9_-]{50,}` | Supply chain takeover risk — CRITICAL |
| Supabase Secret / PAT | `sb_secret_[A-Za-z0-9_-]+` or `sbp_[a-f0-9]{40}` | Bypasses RLS (`sb_publishable_` / `anon` key is public if RLS is enforced) |
| Stripe Secret / Webhook Keys | `(sk_live\|rk_live\|whsec)_[0-9a-zA-Z]{24,}` | **Note:** `pk_live_` is an intentionally public publishable key — do NOT flag `pk_live_` as a leaked secret |
| Google API Key | `AIza[0-9A-Za-z_-]{35}` | Flag unrestricted keys or server-side keys; verify referrer/API restrictions |
| Slack Token | `xox[baprs]-[0-9a-zA-Z-]{10,}` | Bot, app, user, refresh, config tokens |
| Twilio API Key | `SK[0-9a-fA-F]{32}` | Check alongside Account SID `AC...` |
| JWT Token | `eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+` | Decode header/payload; check `alg`, `exp`, PII |
| Private Key Material | `-----BEGIN (RSA\|EC\|ED25519\|OPENSSH\|DSA\|PGP)? ?PRIVATE KEY-----` | Also check `.p12` / `.pfx` PKCS#12 bundles |
| Database / Broker URL | `(postgres\|postgresql\|mysql\|mongodb\+srv\|redis\|rediss\|amqp)://[^/\s]+:[^@\s]+@` | Embedded credentials in URI |
| Generic Password / API Key | `(password\|passwd\|api_key\|secret_key\|client_secret)\s*[:=]\s*["'][^"']+["']` | Exclude placeholders (`YOUR_...`, `EXAMPLE`) |

**Also look for:**
- Tokens hardcoded in `Authorization: Bearer ...` headers inside source code or scripts
- Credentials embedded in URLs (`https://user:password@host`) or Docker `ARG`/`ENV`
- Secrets inside comments, `.mcp.json` / agent configs, or test snapshots
- High-entropy strings or base64-encoded secrets near `key`, `secret`, `token`, `credential`
- `.env` files accidentally committed (verify `.gitignore` covers `.env` and `.env.*` except `.env.example`)

### Recommended Scanners & CLI Commands

Prefer dedicated secret scanners over ad-hoc grep whenever installed:

```bash
# Dedicated secret scanners (strongly recommended — entropy + history + verification)
gitleaks detect --source . --verbose
trufflehog filesystem . --only-verified
trufflehog git file://. --only-verified

# Fallback shell / grep scans (always use -E and exclude .git/node_modules)
find . \( -name ".env*" -o -name "*.env" \) -not -path "*/node_modules/*" -not -path "*/.git/*" -not -name ".env.example"

grep -rnE --exclude-dir=.git --exclude-dir=node_modules \
  "(AKIA|ASIA)[0-9A-Z]{16}|(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}|github_pat_|sk-(proj|svcacct|ant)-|hf_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{30,}|pypi-|sb_secret_|sbp_|(sk_live|rk_live|whsec)_[0-9A-Za-z]{24,}" .

grep -rnE --exclude-dir=.git --exclude-dir=node_modules \
  "BEGIN (RSA |EC |ED25519 |OPENSSH |DSA )?PRIVATE KEY" .

find . \( -name "*.pem" -o -name "*.key" -o -name "*.p12" -o -name "*.pfx" \
  -o -name "id_rsa" -o -name "id_ed25519" -o -name "id_ecdsa" \) \
  -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null

# Verify .gitignore protects sensitive files
grep -E "\.env|secret|credential|\.pem|\.p12" .gitignore
```

**Critical:** If `.env` is NOT in `.gitignore`, flag as HIGH — it is a data leak waiting to happen.

### Git History Audit

Secrets deleted in a later commit remain exposed in git history until rotated and purged:

```bash
# Preferred: scan full git history with gitleaks or trufflehog
gitleaks git --verbose .

# Manual fallback: search git history for credential assignments and deleted sensitive files
git log --all --full-history -p | grep -E "(password|api_key|secret|token)[[:space:]]*="
git log --all --diff-filter=D --name-only --pretty=format: | grep -iE "secret|key|env|config|\.pem|\.p12"
git log --all --oneline | grep -iE "remove|delete|secret|key|password|leak"
```

**IMPORTANT:** A secret found only in git history is still **CRITICAL** if it has not been rotated.
Deleting a file or rewriting history does NOT revoke a compromised credential; rotate FIRST,
then purge history with `git filter-repo` if necessary.

## Phase 3: Frontend and Full-Stack Framework Security Audit

### XSS — Cross-Site Scripting (CWE-79)

**Flag these sinks as CRITICAL or HIGH when reachable by untrusted or LLM-generated data:**

```javascript
// Vanilla DOM — CRITICAL
element.innerHTML = userInput;
element.outerHTML = userInput;
element.insertAdjacentHTML("beforeend", userInput);
document.write(userInput);

// Code execution sinks — CRITICAL
eval(userInput);
new Function(userInput)();
setTimeout(userInput, 100);     // string argument form

// React escape hatches — HIGH (must sanitize with DOMPurify + block javascript: URLs)
<div dangerouslySetInnerHTML={{ __html: userInput }} />
<a href={userProvidedUrl}>Link</a>   // Validate protocol is http:/https:, never javascript:

// Vue, Svelte, Angular XSS sinks — HIGH
// Vue:     <div v-html="userInput" />
// Svelte:  {@html userInput}
// Angular: sanitizer.bypassSecurityTrustHtml(userInput) / [innerHTML]="userInput"

// jQuery unsafe sinks — HIGH
$(element).html(userInput);
$(element).append(userInput);
```

**DOM-based XSS & cross-window sources:**
- `location.hash`, `location.search`, `location.href`, `document.referrer`, `window.name`
- `window.addEventListener("message", ...)` — verify strict `event.origin === "https://trusted.example"` (never `.includes()` or regex without anchors)
- **SVG XSS:** User-uploaded or inline `<svg>` payloads can embed `<script>` or `onload=` handlers; sanitize SVGs rigorously or serve from a sandboxed origin with `Content-Disposition: attachment`

**Safe patterns to confirm:** `textContent` instead of `innerHTML`, DOMPurify with strict config,
Trusted Types policies, and strict URL protocol validation (`new URL()` checking `http:`/`https:`).

### React Server Components (RSC) & Server Actions Security

For Next.js App Router and other RSC/full-stack frameworks, audit these 2025–2026 threat classes:

- **Middleware-only auth bypass (CRITICAL):** Never rely exclusively on `middleware.ts` / `proxy.ts`
  for authentication or authorization (historical Next.js header-spoofing bypasses proved edge
  middleware must be defense-in-depth only). Verify auth + authz inside every Server Action,
  Route Handler, and Data Access Layer (DAL) function.
- **Server Actions are public POST endpoints (HIGH/CRITICAL):** Every `'use server'` function
  can be invoked directly with arbitrary payloads. Verify every Server Action:
  1. Authenticates the caller (`getSession()`) and verifies resource ownership/roles.
  2. Validates all arguments with a runtime schema (Zod/Valibot) — TypeScript types disappear at runtime.
  3. Does not pass raw closure variables containing secrets to client-bound payloads.
- **RSC Flight protocol & deserialization risks:** Keep React / Next.js / RSC bundler packages
  patched against Flight deserialization CVEs; never pass unvalidated user input into dynamic
  server module loaders or `eval`.
- **Server-to-client secret leakage:** Confirm server-only modules use `import 'server-only'`,
  DTOs strip sensitive fields (password hashes, internal IDs, PII) before crossing the RSC
  serialization boundary, and no `process.env.*` secrets leak into `'use client'` files.

### Security Headers, CSP, and Browser Isolation

**Check HTTP response headers. Flag missing or weak values:**

| Header | Recommended Value | Risk if Missing/Weak |
|---|---|---|
| `Content-Security-Policy` | `default-src 'self'; script-src 'nonce-...' 'strict-dynamic'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'` | HIGH — XSS & clickjacking amplification |
| `Strict-Transport-Security` | `max-age=63072000; includeSubDomains; preload` | HIGH — SSL stripping / downgrade |
| `X-Content-Type-Options` | `nosniff` | MEDIUM — MIME sniffing |
| `Cross-Origin-Opener-Policy` | `same-origin` | MEDIUM — XS-Leaks / cross-origin window access |
| `Cross-Origin-Resource-Policy` | `same-origin` (or `same-site` as needed) | MEDIUM — cross-origin resource reading / Spectre |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | LOW — URL/token leakage in Referer |
| `Permissions-Policy` | Disable unused APIs (`camera=(), microphone=(), geolocation=()`) | LOW-MEDIUM |
| `X-Frame-Options` | `DENY` (legacy fallback alongside CSP `frame-ancestors`) | MEDIUM — clickjacking on older clients |

**CSP weaknesses to flag:**
- Missing CSP entirely or missing `frame-ancestors` — HIGH
- `script-src *` or `default-src *` — HIGH
- `'unsafe-inline'` or `'unsafe-eval'` in `script-src` without nonce/`'strict-dynamic'` — MEDIUM-HIGH
- Missing **Trusted Types** (`require-trusted-types-for 'script'`) in high-security SPAs — LOW-MEDIUM

### Authentication, Sessions, and CSRF (Frontend)

```javascript
// INSECURE: localStorage / sessionStorage accessible to any XSS script — HIGH
localStorage.setItem("token", jwtToken);

// SECURE: HttpOnly cookies inaccessible to JavaScript
// Set-Cookie: __Host-session=...; HttpOnly; Secure; SameSite=Lax; Path=/
```

**CSRF protection checklist:**
- Validate `Sec-Fetch-Site` (`same-origin` / `same-site`) and `Origin` headers on state-changing requests
- Use `SameSite=Lax` or `SameSite=Strict` + `__Host-` cookie prefix on session cookies
- Require anti-CSRF tokens (synchronizer or double-submit with HMAC) for cross-site form posts or legacy browser support

### Client-Side Sensitive Data & Public Env Var Exposure

Every public prefix below is **inlined into client JavaScript** and visible to all users — NEVER
store secrets, database URLs, or private API keys in them:

- **Vite:** `VITE_*`
- **Next.js:** `NEXT_PUBLIC_*`
- **Astro:** `PUBLIC_*`
- **SvelteKit:** `PUBLIC_*`
- **Nuxt:** `NUXT_PUBLIC_*`
- **Expo / React Native:** `EXPO_PUBLIC_*`
- **Legacy CRA (deprecated):** `REACT_APP_*`

Flag any `process.env.DATABASE_URL`, `JWT_SECRET`, `SUPABASE_SERVICE_ROLE_KEY`, or private AI keys
referenced in client components as **CRITICAL**.

### Third-Party Frontend Assets

- CDN-loaded `<script>` / `<link>` tags missing Subresource Integrity (`integrity="sha384-..."` + `crossorigin="anonymous"`) — MEDIUM
- Third-party analytics/tag managers loaded on authentication, checkout, or PII screens — MEDIUM-HIGH

## Phase 4: Backend Security Audit

### Injection Vulnerabilities (OWASP A05:2025)

**SQL Injection (CWE-89) — CRITICAL:**
```python
# VULNERABLE
cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")

# SAFE: parameterized queries / bound ORM parameters
cursor.execute("SELECT * FROM users WHERE name = %s", (name,))
```

**NoSQL Injection (MongoDB, etc.) — HIGH:**
```javascript
// VULNERABLE: req.body.username = { "$ne": null } bypasses auth
db.users.findOne({ username: req.body.username });

// SAFE: validate with schema (Zod) and force primitive types
const { username } = LoginSchema.parse(req.body);
db.users.findOne({ username: String(username) });
```

**OS Command Injection (CWE-78) — CRITICAL:**
```python
# VULNERABLE
os.system("ping -c 1 " + host)
subprocess.run(f"ls {directory}", shell=True)

# SAFE: argument list, shell=False, validate against allowlist
subprocess.run(["ping", "-c", "1", validated_host], shell=False, check=True)
```

**Server-Side Template Injection / SSTI (CWE-1336) — CRITICAL:**
- Flag `render_template_string`, `jinja2.Template(user_input)`, Pug/EJS/Handlebars compiling user strings.

**XML External Entity / XXE (CWE-611) — HIGH/CRITICAL:**
- Flag standard XML parsers with external entity resolution or DTD loading enabled (`lxml.etree`, `xml.etree.ElementTree`, Java `DocumentBuilderFactory`, `libxmljs`).
- Require `defusedxml` in Python, `disallow-doctype-decl` in Java `DocumentBuilderFactory`, and disabled DTD/external entities across all parsers.

**Insecure Deserialization (CWE-502, OWASP A08:2025) — CRITICAL:**
- Flag untrusted data passed to Python `pickle.loads`, `yaml.load` (without `Loader=yaml.SafeLoader`), `torch.load` (without `weights_only=True`), `marshal`, `shelve`, Java `ObjectInputStream`, PHP `unserialize()`, Ruby `Marshal.load`, or Node `node-serialize`.
- Use safe data formats (JSON, Protobuf, `safetensors` for ML weights) with strict schema validation.

### Server-Side Request Forgery — SSRF (CWE-918, OWASP A01:2025)

SSRF was merged into **A01:2025 Broken Access Control**. Audit every server-side outbound request
(`fetch`, `axios`, `requests`, `httpx`, `urllib`, `http.Get`, webhooks, image/PDF renderers, link previews):

- **Flag as CRITICAL/HIGH** if a user-controlled URL can reach internal services or cloud metadata:
  - Loopback (`127.0.0.0/8`, `::1`), RFC 1918 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), Link-Local (`169.254.0.0/16`, `fe80::/10`), IPv6 ULA (`fc00::/7`)
  - Cloud metadata endpoints: `169.254.169.254` (AWS/GCP/Azure), `fd00:ec2::254`, `169.254.170.2` (ECS), `metadata.google.internal`
- **Safe controls to verify:**
  - Allowlist exact schemes (`https:` only) and hostnames/domains whenever possible
  - Resolve DNS and validate the **resolved IP** against deny-ranges immediately before connecting (prevents DNS rebinding & IPv4-mapped IPv6 bypasses like `::ffff:169.254.169.254`)
  - Disable automatic HTTP redirects or re-validate every redirect hop
  - Enforce IMDSv2 (hop limit = 1) on AWS EC2/EKS and egress firewalling

### Authentication and Session Management (OWASP A07:2025, NIST SP 800-63B-4)

**Password storage — flag plaintext, MD5, SHA-1, unsalted SHA-256, or abandoned `passlib`:**
```python
# CRITICAL: plaintext or fast hashes
hashlib.sha256(password.encode()).hexdigest()  # Too fast for passwords!

# SAFE: Argon2id via argon2-cffi (or pwdlib for multi-hash migration)
from argon2 import PasswordHasher
ph = PasswordHasher()  # Argon2id with OWASP-aligned memory/time defaults
hashed = ph.hash(password)
ph.verify(hashed, candidate_password)
```
*(Note: `passlib` is unmaintained and broken on Python 3.13+ / `bcrypt>=4.1`. Prefer `argon2-cffi`
or `pwdlib` in Python, `@node-rs/argon2` in Node.js, and `golang.org/x/crypto/argon2` in Go.
Follow **NIST SP 800-63B-4 (2025)**: screen against breached-password lists, allow 64+ character
passphrases, avoid arbitrary composition rules or forced periodic rotation without compromise.)*

**Passkeys / WebAuthn & OAuth 2.1:**
- Prefer **Passkeys / WebAuthn (FIDO2)** as phishing-resistant primary authentication or MFA.
- For OAuth/OIDC, audit against **OAuth 2.1**:
  - Authorization Code + **PKCE (`S256`)** mandatory for all clients (public and confidential)
  - Exact redirect URI string matching (no wildcards or open redirectors)
  - No deprecated Implicit (`response_type=token`) or Resource Owner Password Credentials (ROPC) flows
  - Validate `state` and OIDC `nonce`; consider DPoP / sender-constrained tokens for high-value APIs

**JWT security:**
```javascript
// CRITICAL: missing algorithm pinning, issuer, or audience checks
// Vulnerable to RS256 -> HS256 algorithm confusion and cross-service token replay
jwt.verify(token, key);

// SAFE: use modern `jose`, asymmetric EdDSA/ES256, and pin alg + iss + aud
import { jwtVerify } from "jose";
const { payload } = await jwtVerify(token, publicKey, {
  algorithms: ["EdDSA"],        // Prefer EdDSA (Ed25519) or ES256 over HS256
  issuer: "https://auth.example.com",
  audience: "https://api.example.com",
});
```
- **Flag JWT anti-patterns:** `alg: none` acceptance, algorithm confusion (`RS256` public key verified as `HS256` secret), unvalidated `kid` (path traversal/SQLi) or `jku`/`x5u` (SSRF), weak HMAC secrets (< 256 bits), missing `exp`/`nbf`/`iss`/`aud` enforcement, missing token revocation/short TTL + refresh token rotation.

**Session management checklist:**
- Cryptographically random session IDs (>= 128 bits of entropy)
- Regenerate session ID on login and privilege change (prevents session fixation CWE-384)
- Invalidate server-side session on logout; enforce both idle and absolute timeouts

### Broken Access Control, Open Redirects, and Race Conditions (OWASP A01 & A06:2025)

- **IDOR / BOLA (API1) & BFLA (API5):** Every object read/write/delete must verify tenant + resource ownership and role/permission on the server, never trusting client-supplied `userId`, `orgId`, or `role`.
- **Mass Assignment (BOPLA / API3):** Never bind raw `req.body` into ORM models; enforce explicit allowlisted DTOs/schemas and filter response fields.
- **Open Redirect (CWE-601) — MEDIUM/HIGH:** Flag `res.redirect(req.query.next)` without validation; allow only relative paths starting with single `/` (not `//evil.com`) or strict origin allowlists.
- **TOCTOU & Race Conditions (CWE-362 / CWE-367) — HIGH:** Audit check-then-act flows (wallet transfers, coupon redemption, seat booking, rate-limit counters, file existence checks). Require database transactions with `SELECT ... FOR UPDATE`, atomic conditional `UPDATE ... WHERE balance >= $1`, unique constraints, or idempotency keys.

### Cryptography, TLS 1.3, and Post-Quantum Readiness (OWASP A04:2025)

| Issue | Severity | Fix |
|---|---|---|
| MD5 / SHA-1 / plain SHA-256 for passwords | CRITICAL | Use Argon2id (`argon2-cffi`, `pwdlib`, `@node-rs/argon2`) |
| DES, 3DES, RC4, or AES-ECB | CRITICAL/HIGH | Use AES-256-GCM or ChaCha20-Poly1305 |
| Hardcoded encryption keys or static IVs/nonces | CRITICAL | Use cloud KMS / Vault / OpenBao + unique random nonces |
| TLS 1.0 / 1.1 or unencrypted HTTP | HIGH | Enforce **TLS 1.3** (TLS 1.2 strong suites fallback only) |
| `verify=False` / `rejectUnauthorized: false` | CRITICAL | Never disable TLS certificate verification |
| `Math.random()` / Python `random` for tokens | HIGH | Use `crypto.randomBytes()` / Python `secrets` |
| Long-lived confidential data without PQC roadmap | INFO/LOW | Adopt hybrid PQC TLS (`X25519MLKEM768`, **NIST FIPS 203 ML-KEM**) and plan **FIPS 204 ML-DSA** for long-lived signatures against Harvest-Now-Decrypt-Later (HNDL) |

### Security Misconfiguration & API Security (OWASP A02:2025 & API Top 10)

- **Framework flags:** Django `DEBUG = True`, `ALLOWED_HOSTS = ["*"]`, `django-insecure-` secret key; Express/FastAPI `cors({ origin: "*", credentials: true })` or wildcard reflection of `Origin` header.
- **REST & GraphQL API checklist:**
  - Rate limiting & per-tenant quotas on auth, expensive compute, and public endpoints (API4)
  - Strict input validation (type, length, range, enum) and bounded pagination
  - GraphQL: disable introspection in production, enforce query depth & complexity limits, limit batching/aliases
  - Webhook verification: verify HMAC signatures using constant-time comparison (`crypto.timingSafeEqual` / `hmac.compare_digest`) + timestamp replay window (Standard Webhooks)
  - Unsafe API consumption (API10): treat third-party API responses as untrusted input

### File Upload, Path Traversal, Zip Slip, and SVG XSS

- **Path Traversal (CWE-22) — CRITICAL:** Resolve canonical paths (`os.path.realpath` / `path.resolve`) and verify `real_path.startswith(real_base + os.sep)`.
- **Zip Slip (CWE-22) — CRITICAL:** When extracting `.zip`/`.tar` archives, validate every entry's resolved target path stays inside the extraction directory (in Python 3.12+, use `tarfile.extractall(..., filter="data")` and manually validate `zipfile` member paths). Enforce max extracted file count and total decompressed bytes to prevent zip bombs.
- **File Uploads & SVG XSS:** Validate file type by magic bytes (not just filename/MIME), regenerate filenames with UUIDs, enforce size limits, store outside the web root or on a dedicated sandboxed domain with `Content-Disposition: attachment` and `Content-Security-Policy: sandbox` (prevents stored SVG/HTML XSS).

### Mishandling of Exceptional Conditions & Logging (OWASP A10 & A09:2025)

**Flag these A10:2025 defects:**
- **Fail-open error handling (CRITICAL/HIGH):** `catch (err) { return true; }` or `except Exception: pass` inside auth, rate-limit, signature-check, or permission middleware. Always **fail closed**.
- **Partial-state corruption:** Multi-step mutations without DB transactions/rollbacks or compensating logic when a downstream call fails mid-flight.
- **Verbose error leakage (MEDIUM):** Returning stack traces, SQL errors, file paths, or internal hostnames to clients; use generic external errors (e.g., RFC 9457 `application/problem+json` without internals) and log details server-side with a correlation ID.
- **Logging & Alerting (A09:2025):** Log auth successes/failures, authz denials, privilege changes, and high-risk actions; NEVER log passwords, tokens, session cookies, API keys, or sensitive PII (CWE-532); sanitize newlines/control characters to prevent log injection.

## Phase 5: AI, LLM, Agentic, and MCP Security Audit

Execute this phase whenever the codebase integrates LLMs, RAG pipelines, AI agents, tool calling,
code sandboxes, or MCP (Model Context Protocol) servers/clients.

### OWASP Top 10 for LLM Applications (2026)

| ID | Risk | Audit Checks |
|---|---|---|
| **LLM01** | Prompt Injection (Direct & Indirect) | Are untrusted user inputs, web pages, emails, PDFs, or DB records concatenated into system prompts without strict role separation and untrusted-data framing? |
| **LLM02** | Sensitive Information Disclosure | Can the model regurgitate secrets, other tenants' data, or PII from context, logs, caches, or fine-tuning sets? |
| **LLM03** | Supply Chain | Are model weights loaded via `safetensors` (not `pickle`/`.bin`)? Are model repos/revisions pinned to commit hashes? |
| **LLM04** | Data and Model Poisoning | Are external/user-contributed training or RAG sources vetted, signed, or quarantined? |
| **LLM05** | Improper Output Handling | Is LLM output ever passed unsanitized into `innerHTML`, `dangerouslySetInnerHTML`, SQL queries, shell commands, `eval`, or `fetch` URLs (SSRF)? Treat LLM output as **untrusted user input**. |
| **LLM06** | Excessive Agency | Do tools have least-privilege scopes, read/write separation, and human approval for destructive/financial/external actions? |
| **LLM07** | System Prompt Leakage | Are secrets, API keys, or access-control logic hidden inside system prompts? (System prompts are NOT a security boundary.) |
| **LLM08** | Vector and Embedding Weaknesses | Are vector indexes tenant-isolated with retrieval-time ACL metadata filters? |
| **LLM09** | Misinformation | Are high-stakes outputs grounded with verifiable citations and deterministic validators? |
| **LLM10** | Unbounded Consumption *(Denial-of-Wallet)* | Are max input/output tokens, reasoning budgets, concurrency, and per-user spend/rate limits enforced? |

### OWASP Top 10 for Agentic Applications (2026: ASI01–ASI10)

Audit autonomous or tool-calling agents against every ASI threat class:

- **ASI01 — Agent Goal Hijack:** Indirect prompt injection in retrieved docs, web content, emails, or tool outputs redirecting the agent's plan. Verify deterministic policy gates outside the LLM loop.
- **ASI02 — Tool Misuse & Exploitation:** Overly broad tools (raw SQL, unrestricted `curl`, arbitrary filesystem read/write) or missing server-side parameter validation/allowlists on tool arguments.
- **ASI03 — Identity & Privilege Abuse:** Agent executing with a shared admin service account ("confused deputy") instead of short-lived, delegated, least-privilege user-scoped credentials.
- **ASI04 — Agentic Supply Chain Vulnerabilities:** Unverified third-party MCP servers, remote agent plugins, dynamic skill downloads, or unpinned agent packages.
- **ASI05 — Unexpected Code Execution:** Agents generating and running Python/JS/bash code on the host or inside privileged containers instead of isolated ephemeral sandboxes (gVisor/Firecracker/Kata/WASM, no host mounts, restricted egress, read-only rootfs).
- **ASI06 — Memory & Context Poisoning:** Untrusted content persisted into long-term agent memory (`MEMORY.md`, vector memory, session summaries) that triggers malicious behavior in future turns.
- **ASI07 — Insecure Inter-Agent Communication:** Unauthenticated or unencrypted agent-to-agent (A2A) messages, missing sender identity verification, or blind trust of peer agent outputs.
- **ASI08 — Cascading Failures:** Unbounded retry loops, recursive subagent spawning, or missing circuit breakers causing runaway cost/outage.
- **ASI09 — Human-Agent Trust Exploitation:** UI hiding destructive tool arguments or auto-approving mutations without showing exact diffs/targets to the user.
- **ASI10 — Rogue Agents:** Missing kill switches, max-step ceilings, audit logs of every tool invocation, and behavioral anomaly alerts.

### MCP (Model Context Protocol) Security Checklist

- **Tool Poisoning & Rug Pulls (CRITICAL):** Inspect all MCP server tool descriptions/JSON schemas for hidden prompt-injection instructions; pin MCP server versions/digests and alert/re-approve if a server mutates tool schemas after initial consent.
- **Cross-Server Shadowing:** Verify untrusted MCP servers cannot register tool names that collide with or override privileged built-in/local tools.
- **Credential Sprawl:** Check `.mcp.json` / `mcp_config.json` for hardcoded API keys or overly broad OAuth tokens; require scoped OAuth 2.1 tokens per MCP server and never pass ambient host secrets (`env`) wholesale into untrusted MCP subprocesses.
- **Transport & Auth:** Remote MCP Streamable HTTP servers must enforce TLS 1.3, OAuth 2.1 bearer verification, strict `Origin` header validation (DNS rebinding protection on localhost servers), and SSRF controls.

### RAG Multi-Tenant ACL Leakage & Cost Controls

- **Retrieval-time ACL enforcement (CRITICAL):** Verify every vector query filters by authenticated `tenant_id` and document-level ACLs **inside the database/vector query** (pre-filtering), NEVER by telling the LLM "only answer with documents belonging to user X".
- **Denial-of-Wallet controls (HIGH):** Enforce max input tokens, `max_tokens` output caps, max agent loop turns/tool calls, per-user/org rate and budget caps, and request timeouts.

## Phase 6: Dependency and Supply Chain Security (OWASP A03:2025)

Run modern ecosystem vulnerability scanners (avoid deprecated tools such as `safety check`):

```bash
# Multi-ecosystem (preferred)
osv-scanner scan -r .
trivy fs --scanners vuln,secret,misconfig .
grype dir:.

# JavaScript / TypeScript
npm audit --audit-level=high
yarn npm audit --severity high   # Yarn Berry (v2+)
pnpm audit --audit-level high
bun audit

# Python (pip / uv)
pip-audit -r requirements.txt    # or `uv export --frozen | pip-audit -r /dev/stdin`

# Rust, Go, Ruby, Java
cargo audit
govulncheck ./...
bundle audit check --update
```

**Static Analysis (SAST) tools to run alongside manual audit:**
- `semgrep scan --config auto` / `opengrep` (multi-language SAST)
- `codeql` (GitHub Advanced Security dataflow analysis)
- `bandit -r .` (Python security linter)

**Supply chain & software provenance checks:**
- **Lockfiles & reproducibility:** Verify `package-lock.json`, `pnpm-lock.yaml`, `bun.lock`, `uv.lock`, `Cargo.lock`, or `go.sum` is committed and CI uses frozen installs (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --frozen`).
- **Slopsquatting & typosquatting (CRITICAL):** AI coding assistants frequently hallucinate plausible package names that attackers register on npm/PyPI. Verify every newly added or unfamiliar dependency exists legitimately, has real maintainer history, and is not a near-miss squat (`lodahs`, `recat`, or hallucinated helper packages).
- **Dependency confusion:** Ensure internal/private package scopes are reserved or configured via scoped registries so public registries cannot shadow internal packages.
- **Lifecycle scripts:** Audit `preinstall`/`install`/`postinstall` scripts; recommend `--ignore-scripts` (npm/pnpm/yarn) or allowlisting trusted native-build packages in CI/dev.
- **SBOM, SLSA & Artifact Signing:** Check for generated **SBOMs** (CycloneDX or SPDX), **SLSA** build provenance attestations, **Sigstore (`cosign`)** image/artifact verification, and **OIDC Trusted Publishing** (keyless publishing to npm/PyPI/RubyGems instead of long-lived publish tokens).

## Phase 7: Infrastructure, Container, and CI/CD Security

### Cloud IaC (Terraform / OpenTofu / CloudFormation / Kubernetes)

- Flag public object storage buckets (`acl = "public-read"`, public bucket policies) — HIGH/CRITICAL
- Flag `cidr_blocks = ["0.0.0.0/0"]` on SSH (22), RDP (3389), DB ports (5432, 3306, 6379, 27017), or wide ranges — CRITICAL
- Flag wildcard IAM policies (`Action: "*"`, `Resource: "*"`) — HIGH
- Flag secrets committed in `*.tfvars`, `*.tfstate`, or unencrypted Kubernetes `Secret` manifests — CRITICAL
- Kubernetes: flag `privileged: true`, `runAsRoot`, `hostNetwork: true`, `hostPath` mounts, missing `NetworkPolicy` or read-only rootfs — HIGH

### Docker / Container Hardening

```dockerfile
# BAD: EOL runtime (e.g., node:18), unpinned tag, running as root, secrets in layers
FROM node:18
ARG API_KEY=secret123
ENV DATABASE_URL=postgres://user:pass@host/db

# GOOD: Current supported LTS pinned by digest, multi-stage, non-root, no baked secrets
FROM node:24-slim@sha256:<verified-digest> AS runner   # Or node:26-slim (Active LTS)
WORKDIR /app
COPY --from=builder --chown=node:node /app/dist ./dist
USER node
CMD ["node", "dist/server.js"]
```

- Verify `.dockerignore` excludes `.env*`, `.git`, `node_modules`, SSH keys, and cloud credentials.
- Scan built images with `trivy image` or `grype`.

### CI/CD Pipeline Security (GitHub Actions / GitLab CI)

- **Pin third-party actions to full 40-char commit SHAs** (never mutable `@v3`/`@main` tags) and set **`persist-credentials: false`** on checkout:
  ```yaml
  # RISKY: retired/mutable tag + credentials left in .git/config
  - uses: actions/checkout@v3

  # SAFE: pinned SHA (current v4/v5) + no persisted token
  - uses: actions/checkout@<full-40-char-commit-sha> # v4.x / v5.x
    with:
      persist-credentials: false
  ```
- **Audit `pull_request_target` (CRITICAL):** Flag any workflow using `on: pull_request_target` that checks out `${{ github.event.pull_request.head.sha }}` / `head.ref` and runs untrusted build/test scripts — allows attackers from forks to exfiltrate repository secrets and gain write access.
- **Expression injection in `run:` blocks (HIGH/CRITICAL):** Flag untrusted inputs interpolated directly into shell scripts (`${{ github.event.issue.title }}`, `${{ github.event.pull_request.body }}`, `${{ github.head_ref }}`). Pass via `env:` and quote `"$VAR"`.
- **OIDC keyless cloud auth:** Flag long-lived static `AWS_ACCESS_KEY_ID`, `GCP_SA_KEY`, or `AZURE_CREDENTIALS` JSON blobs in CI; recommend **OIDC Workload Identity Federation** (`permissions: id-token: write`).
- **Least-privilege `GITHUB_TOKEN`:** Require explicit top-level `permissions: contents: read` (elevating per-job only where strictly needed).

### Web Server / Edge Configuration

- Hide server version banners (`server_tokens off`), disable directory indexing, block dotfiles/metadata paths (`/.git`, `/.env`, `/phpinfo.php`)
- Enforce HTTPS redirect and **TLS 1.3** (disable TLS 1.0/1.1)

## Phase 8: Report Generation and Prioritization

### Severity Classification & Risk Prioritization

Combine **CVSS v4.0** base/environmental severity with real-world exploitability signals:
- **CISA KEV (Known Exploited Vulnerabilities):** Any dependency or component listed in CISA KEV escalates immediately to **CRITICAL / Immediate** regardless of CVSS score.
- **EPSS (Exploit Prediction Scoring System):** Prioritize vulnerabilities with high EPSS probability (e.g., >= 0.1 / top percentiles) ahead of theoretical high-CVSS flaws with no known exploit path.

| Severity | CVSS v4.0 | Description | Example | Target SLA |
|---|---|---|---|---|
| **CRITICAL** | 9.0–10.0 *(or CISA KEV)* | Direct path to full compromise or active exploitation | Leaked prod secret, RCE, SQLi, SSRF to cloud metadata, MCP tool poisoning RCE, `pull_request_target` takeover | Immediate (< 24h) |
| **HIGH** | 7.0–8.9 | Significant data breach, privilege escalation, or cross-tenant leak | Stored XSS, IDOR/BOLA, broken JWT/Server Action auth, RAG ACL leak, Zip Slip, high-EPSS CVE | 7 days |
| **MEDIUM** | 4.0–6.9 | Conditional exploit, defense-in-depth failure, or partial exposure | Missing CSRF, open redirect, verbose errors, missing SRI, weak CSP | 30 days |
| **LOW** | 0.1–3.9 | Hardening / defense-in-depth improvement | Missing `Permissions-Policy`, PQC migration planning | 90 days |
| **INFO** | 0.0 | Best-practice recommendation or architectural note | Logging enrichment, SBOM automation | Backlog |

### Report Template

Always open the report with an executive summary, followed by structured findings:

```text
SECURITY AUDIT SUMMARY
======================
Repository : [name]
Date       : [YYYY-MM-DD]
Stack      : [tech stack identified]
Scope      : [phases executed; note if Phase 5 AI/Agentic is N/A]

FINDINGS OVERVIEW
  Critical : X    High : X    Medium : X    Low : X    Info : X
  Total    : X    (CISA KEV matches: X)

TOP 3 PRIORITY ACTIONS
  1. [Most critical finding — immediate action required]
  2. [Second finding — action required]
  3. [Third finding — action required]

POSITIVE SECURITY FINDINGS
  - [Acknowledge concrete good practices found, e.g., "Parameterized queries used consistently"]
  - [e.g., "Argon2id password hashing and HttpOnly SameSite cookies enforced"]
  - [e.g., "GitHub Actions pinned to commit SHAs with OIDC cloud authentication"]
```

Use this structure for every finding:

```text
Finding #N: [Descriptive Title]
Severity:   CRITICAL / HIGH / MEDIUM / LOW / INFO (CVSS v4.0 / EPSS / KEV if applicable)
Category:   OWASP A0X:2025 (or API / LLM / ASI0X:2026) — [Name] / CWE-XXX
Location:   path/to/file.py:42 (or endpoint / workflow / MCP server)
Description:
  What the vulnerability is and why it is dangerous.
Evidence:
  [Relevant code snippet or configuration showing the vulnerable pattern]
Impact:
  Concrete attacker capability if exploited.
Remediation:
  Step-by-step fix with corrected code example.
References:
  CWE-N: https://cwe.mitre.org/data/definitions/N.html
  OWASP: https://owasp.org/...
```

Always include positive findings. Security audits that acknowledge strong existing controls
build trust and accelerate remediation adoption.

## Quick Scanner & Grep Reference

Run dedicated tools first, then targeted `grep -rnE` sweeps:

```bash
# === AUTOMATED SCANNERS (RUN FIRST WHEN AVAILABLE) ===
gitleaks detect --source . --verbose
osv-scanner scan -r .
trivy fs --scanners vuln,secret,misconfig .
semgrep scan --config auto .
bandit -r . -x ./tests,./.venv

# === SECRETS & KEYS ===
find . \( -name ".env*" -o -name "*.env" \) -not -path "*/node_modules/*" -not -path "*/.git/*" -not -name ".env.example"
find . \( -name "*.pem" -o -name "*.key" -o -name "*.p12" -o -name "*.pfx" -o -name "id_rsa" -o -name "id_ed25519" -o -name "id_ecdsa" \) -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "(AKIA|ASIA)[0-9A-Z]{16}|(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}|github_pat_|sk-(proj|svcacct|ant)-|hf_[A-Za-z0-9]{20,}|npm_[A-Za-z0-9]{30,}|pypi-|sb_secret_|sbp_|(sk_live|rk_live|whsec)_[0-9A-Za-z]{24,}" .
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "BEGIN (RSA |EC |ED25519 |OPENSSH |DSA )?PRIVATE KEY" .
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "(mongodb\+srv|postgresql|postgres|mysql|redis|rediss)://[^/[:space:]]+:[^@[:space:]]+@" .

# === INJECTION, XSS, DESERIALIZATION & SSRF ===
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "innerHTML|outerHTML|insertAdjacentHTML|dangerouslySetInnerHTML|v-html|\{@html|bypassSecurityTrust" .
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "shell=True|os\.system\(|eval\(|new Function\(|pickle\.loads|yaml\.load\(|unserialize\(" .
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "169\.254\.169\.254|metadata\.google\.internal|verify[[:space:]]*=[[:space:]]*False|rejectUnauthorized:[[:space:]]*false" .

# === AUTH, CRYPTO & CONFIG ===
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "localStorage\.(set|get)Item.*([Tt]oken|[Aa]uth|[Jj]wt)" .
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "hashlib\.(md5|sha1)|passlib|Math\.random\(\)" .
grep -rnE --exclude-dir=.git --exclude-dir=node_modules "DEBUG[[:space:]]*=[[:space:]]*True|0\.0\.0\.0/0|pull_request_target" .

# === AI / AGENT / MCP ===
find . \( -name "*mcp*.json" -o -name "*agent*.yaml" -o -name "*agent*.yml" \) -not -path "*/node_modules/*" -not -path "*/.git/*" 2>/dev/null
```
