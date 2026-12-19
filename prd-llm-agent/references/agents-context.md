# LLM Coding Agents Context

Understanding modern AI coding agents, their instruction/skill systems, context limits, and MCP trade-offs so your PRDs work reliably across tools.

## Agent Execution Modes & Autonomy

Modern coding agents span four practical operating modes (most flagship tools now support multiple modes simultaneously):

| Mode | Characteristics | How to Optimize Your PRD |
|------|----------------|--------------------------|
| **Inline / Tab Assist** | Fast autocomplete and single-file edits | Not PRD-driven; relies on strong types and nearby code |
| **Interactive / Supervised Agent** | Multi-file edits with human approval per step or diff review (e.g., Cursor Agent, Windsurf, GitHub Copilot Agent Mode, Cline/Roo Code) | Clear vertical slices, explicit file targets, concrete code patterns, fast verification commands |
| **Autonomous Local / CLI Agent** | Plans, edits, runs tests/linters, iterates via terminal & hooks (e.g., Claude Code, Codex CLI, Gemini CLI, OpenCode, Aider, Antigravity) | Lean vertical slices (5–12 reqs), `feature_list.json` state, deterministic hooks, fresh-context subagent review |
| **Background / Cloud Autonomous Agent** | Runs asynchronously in isolated sandboxes/worktrees and opens PRs (e.g., Codex Cloud, GitHub Copilot Coding Agent, Devin, Cursor Background Agents, Kiro) | Self-contained specs, explicit setup/test scripts, strict non-goals, disjoint file ownership, zero undocumented env assumptions |

---

## Major Coding Agents & Harnesses

### Claude Code
- **CLI command:** `claude` (NOT `claude code`)
- **Capabilities:** Terminal/IDE autonomous agent with Plan Mode, adaptive extended thinking, native subagents, deterministic hooks (`PreToolUse`/`PostToolUse`), MCP with deferred tool search, and parallel `git worktrees`.
- **Instruction & skill files:**
  - `CLAUDE.md` (hierarchical: org → repo root → subdirectory)
  - `.claude/rules/*.md` (optional path-scoped rules with YAML frontmatter)
  - `.claude/skills/` and open `.agents/skills/` (`SKILL.md`)
  - Supports referencing `AGENTS.md` cleanly (or keeping `AGENTS.md` as the cross-tool canonical file and importing it from `CLAUDE.md`)

````markdown
## Example `CLAUDE.md`
Read `AGENTS.md` for full repository architecture, stack, and commands.

## Claude Code Workflow
- Run tests via `npx vitest run` after every behavioral change.
- For multi-requirement slices, track progress in `docs/specs/feature_list.json`.
- Before finishing a slice, invoke a fresh-context reviewer subagent on `git diff`.
````

```bash
claude  # Launch in repository root
```

### OpenAI Codex (Codex CLI & Codex Cloud)
- **Capabilities:** Local terminal agent (`codex`) and cloud sandbox agent for parallel async PRs; uses strong reasoning models with native shell/test execution and isolated cloud containers.
- **Instruction & skill files:** Native `AGENTS.md` (root + nested subdirectories) and `.agents/skills/` (`SKILL.md`).
- **PRD tip:** Provide reproducible setup/test commands (`npm ci && npm test`) so cloud sandboxes can verify every slice without manual intervention.

### Cursor
- **Capabilities:** AI-native IDE supporting interactive Agent Mode, Plan Mode, parallel background agents, inline diffs, and multi-model selection (200K–1M+ contexts depending on selected model).
- **Instruction & skill files:**
  - **Native `AGENTS.md`** supported directly at repo root and nested directories.
  - **Path-scoped rules:** `.cursor/rules/*.mdc` with YAML frontmatter (`description`, `globs`, `alwaysApply`). Do **not** use the deprecated root `.cursorrules` file or symlink to `.cursorrules`.

````markdown
## Example `.cursor/rules/backend-api.mdc`
```markdown
---
description: Express 5 API conventions and Argon2id/Zod validation rules
globs:
  - "backend/api/**/*.ts"
alwaysApply: false
---

- Use Express 5 async handlers; throw typed `AppError` from `backend/utils/errors.ts`.
- Validate all request payloads with Zod schemas before calling services.
- Run `npx vitest run tests/api/` after modifying any route.
```
````

### GitHub Copilot (Agent Mode & Coding Agent)
- **Capabilities:** Far beyond line autocomplete — includes IDE **Agent Mode** (multi-file edits + terminal test loops) and asynchronous **Copilot Coding Agent** (picks up GitHub Issues in GitHub Actions sandboxes and opens draft PRs).
- **Instruction & skill files:**
  - Native `AGENTS.md`
  - `.github/copilot-instructions.md` (repo-wide instructions)
  - `.github/instructions/*.instructions.md` with `applyTo` glob frontmatter for path-specific rules

````markdown
## Example `.github/instructions/backend.instructions.md`
```markdown
---
applyTo: "backend/**/*.ts"
---
- Target Node.js 24/26 LTS, Express 5, PostgreSQL 17/18, and Vitest.
- Hash passwords with Argon2id; never log secrets or tokens.
```
````

### Gemini CLI & Antigravity
- **Gemini CLI:** Open-source terminal agent (`gemini`) backed by Gemini's 1M+ token context window; reads `GEMINI.md` and `AGENTS.md`, supports MCP servers and custom extensions/skills.
- **Antigravity:** Agent-first development environment with multi-agent orchestration, browser verification, structured artifacts, workspace rules, and open `SKILL.md` skills.

### Windsurf, Cline / Roo Code, OpenCode, Kiro & Aider
- **Windsurf:** AI IDE with Cascade autonomous multi-file workflows, `.windsurf/rules/`, and MCP support.
- **Cline / Roo Code:** Open-source VS Code autonomous agents supporting bring-your-own-model, custom modes (Architect/Code/Review), `.clinerules/`, and MCP.
- **OpenCode:** Open-source terminal coding agent supporting multiple LLM providers, native `AGENTS.md`, `.agents/skills/`, and LSP integration.
- **Kiro:** Spec-driven IDE explicitly structured around `requirements.md` → `design.md` → `tasks.md` with automated agent hooks.
- **Aider:** Mature open-source CLI pair programmer (`aider`) with strong git diff/commit workflows and `.aider.conf.yml` multi-model support.

### Devin
- **Capabilities:** Cloud autonomous software engineer with its own shell, editor, browser, Slack/Linear/GitHub integrations, and multi-session issue execution.
- **Pricing tiers (consistent across plans):** Starts with pay-as-you-go **Core** (~$20/month prepaid ACUs for individual/light usage) and scales to **Team / Enterprise** plans (~$500+/month for higher ACU capacity, concurrency, and org controls).
- **PRD tip:** Best suited for well-scoped, self-verifiable vertical slices or backlog issues with explicit test suites and CI checks.

---

## Cross-Tool Instruction & Skill Standards

Avoid proprietary folders like `.ai/` or editor-specific `@file` syntax in shared PRDs. Standardize on portable repository paths:

```text
project/
├── AGENTS.md                           # Universal cross-agent instructions (always kept concise)
├── CLAUDE.md                           # Optional thin wrapper importing AGENTS.md (if using Claude Code)
├── .agents/
│   └── skills/                         # Open Agent Skills (SKILL.md) — progressively disclosed
│       ├── api-endpoints/SKILL.md
│       └── db-migrations/SKILL.md
├── .cursor/
│   └── rules/                          # Optional Cursor-specific *.mdc path rules
│       └── backend-api.mdc
├── .github/
│   ├── copilot-instructions.md         # Optional GitHub Copilot repo instructions
│   └── instructions/
│       └── backend.instructions.md     # Path-scoped Copilot rules (applyTo)
└── docs/
    ├── standards/                      # Coding, API, and security standards
    ├── adr/                            # Architecture Decision Records
    └── specs/                          # Active PRD slices + feature_list.json
```

> **Path-reference portability note:** Write file references as standard Markdown paths in backticks (e.g., `` `database/schema.sql` ``). `@file` mention syntax is a UI shortcut specific to certain clients (like Cursor or Claude Code) and is not universally parsed across all agents.

### Open Agent Skills (`.agents/skills/`)
Instead of cramming every convention into `AGENTS.md`, package domain workflows as **Agent Skills** (`SKILL.md` with `name` + `description` YAML frontmatter):
- Agents keep only skill names/descriptions in base context (~50–100 tokens each).
- Full instructions and templates load **only when a task matches**, preventing context rot across unrelated slices.

### Concise `AGENTS.md` Example

````markdown
# AGENTS.md

## Stack & Runtime
- Node.js 24/26 LTS, TypeScript (`strict: true`), Express 5
- PostgreSQL 17/18, Valkey 8 / Redis 8
- Tests: Vitest (`npx vitest run`), OpenAPI 3.1

## Verification Commands
```bash
npm test            # Vitest suite
npm run typecheck   # tsc --noEmit
npm run lint        # ESLint
npm run build       # Production build
```

## Key References (Read On Demand)
- Coding & error standards: `docs/standards/coding-standards.md`
- Database schema: `database/schema.sql`
- Architecture decisions: `docs/adr/`
- Active slice & status: `docs/specs/feature_list.json`
````

---

## Context Windows & Effective Context Management

### Modern Capability Tiers (Evergreen)
- **Standard / High-Speed Frontier Tier (200K–400K+ tokens):** Fast coding loops, routine slices, subagent exploration, and verification.
- **Deep Reasoning / Frontier Tier (200K–1M+ tokens):** Architecture planning, complex multi-file refactors, tricky debugging, and independent code review.
- **Ultra-Long-Context Tier (1M+ tokens):** Whole-repo analysis, massive log audits, and cross-document synthesis.

### Effective Context vs. Raw Window
Even when a model accepts 200K–1M+ tokens, **effective context degrades well before the limit** ("context rot"):
- Keep active instruction sets concise and relevant to the current slice.
- Clear or start a fresh session between vertical slices (`/clear` or new session).
- Offload state to `docs/specs/feature_list.json` and `git` rather than relying on long conversation histories.
- Keep static repo instructions (`AGENTS.md`) stable so provider **prompt caching** saves 50–90% of input tokens across turns.

---

## Tool Integration & MCP Context-Budget Trade-offs

**MCP (Model Context Protocol)** connects coding agents to databases, issue trackers, browsers, and internal APIs. However, MCP comes with a real **context-budget trade-off**:

- **The MCP schema tax:** Connecting 5–10 MCP servers eagerly can inject 20K–60K+ tokens of tool JSON schemas into every single turn, shrinking effective context and degrading tool selection.
- **When to prefer plain CLIs over MCP:** If the agent already has a terminal (e.g., `gh`, `psql`, `curl`, `jq`, `vitest`), a thin CLI tool uses **zero upfront prompt tokens** and composes naturally with shell pipes and scripts.
- **When MCP wins:** Remote multi-tenant OAuth 2.1 services, browser/DOM automation, IDE diagnostics, or environments without direct CLI/network credentials.
- **Mitigating MCP bloat:** Enable **deferred tool search / dynamic loading** (where supported by the harness), scope MCP servers per project/role, or expose high-volume operations via programmatic/sandboxed scripts.

````markdown
## Example PRD Section: External Tool Access

- **GitHub:** Prefer `gh` CLI in sandbox (`gh pr create`, `gh issue view`) — zero schema overhead.
- **PostgreSQL (local test DB):** Use `psql "$TEST_DATABASE_URL"` or migration scripts.
- **Remote Issue Tracker / Browser E2E (MCP):** Enable only when needed for the active slice; do not attach unrelated MCP servers.
````

---

## Agent Selection Quick Guide

| Need | Strong Fits |
|------|-------------|
| Deep terminal TDD, hooks, subagent review, parallel worktrees | Claude Code, Codex CLI, Gemini CLI, OpenCode |
| Visual IDE diff review & interactive editing | Cursor, Windsurf, GitHub Copilot Agent Mode, Cline/Roo Code |
| Structured spec-first IDE workflow (`requirements → design → tasks`) | Kiro, Antigravity |
| Asynchronous cloud PRs from issues / PRDs | Codex Cloud, GitHub Copilot Coding Agent, Devin, Cursor Background Agents |
| Open-source, bring-your-own-model CLI | OpenCode, Aider, Cline/Roo Code |
