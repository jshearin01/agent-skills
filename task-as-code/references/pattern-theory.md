# Task as Code (TaC) — Pattern Theory, Keyless Harness Execution & 2026 Ecosystem

## Table of Contents
1. Origin & 2026 Code-Execution Ecosystem
2. The Generalization
3. Three Architectural Layers
4. Keyless Execution Inside Agent Harnesses (Zero External API Keys)
5. Sandboxing & Execution Safety
6. Task Domain Taxonomy
7. The Control-Plane LLM's Role
8. Failure Modes to Avoid

---

## 1. Origin & 2026 Code-Execution Ecosystem

Task as Code (TaC) sits at the center of a major 2025–2026 architectural convergence: **agents perform dramatically better when they compose typed code primitives in a sandbox rather than looping through dozens of serial JSON tool calls.**

Four complementary patterns define this ecosystem:

| Architecture / Framework | Core Idea | Relationship to TaC |
|--------------------------|-----------|---------------------|
| **Perplexity Search as Code (SaC)** | Decompose retrieval into composable Python primitives orchestrated by LLM-generated code in a sandbox; large accuracy and token-efficiency gains on multi-hop research | Direct inspiration for TaC's 3-layer pattern (Control Plane + Domain SDK + Filesystem State) |
| **Cloudflare Code Mode** | Convert MCP server tool catalogs into typed API bindings so the LLM writes compact code instead of loading 50+ raw JSON tool schemas into context | Solves the same token-bloat problem on the TypeScript/edge side; TaC packages domain primitives as reusable Python SDKs |
| **Anthropic Code Execution with MCP / Programmatic Tool Calling (PTC)** | Execute model-generated code inside a container sandbox that invokes tools programmatically, filters/joins data in code, and returns only compact summaries to the model | Ideal runtime harness for executing TaC orchestration scripts |
| **Hugging Face `smolagents` (`CodeAgent`)** | Open-source Python agent loop where actions are Python code blocks calling registered tools inside a sandbox (Docker, E2B, Modal, Blaxel, WASM) | Drop-in open-source control-plane runner for any TaC SDK |

**Why code orchestration beats serial JSON tool loops:**
- **Zero intermediate token bloat:** Filtering 1,000 records, deduplicating, joining 3 sources, and retrying transient failures happen in Python memory instead of streaming 100K tokens through the LLM on every loop iteration.
- **Native control flow & parallelism:** Loops, conditionals, parallel subagent shard fan-out or `ThreadPoolExecutor`/`asyncio.gather`, and early exits come for free.
- **Dynamic adaptation:** The control-plane LLM writes a bespoke pipeline per user request rather than being locked into a static workflow.

---

## 2. The Generalization

Expose domain operations as composable, typed Python SDK primitives (`<task_name>_sdk`), then let a control-plane LLM or agent harness generate orchestration code:

| Domain | Traditional Approach | TaC Approach |
|--------|---------------------|--------------|
| Web Research | Call search API → dump full results into model context | `core.fetch_pages()`, `core.dedupe_by()`, `llm.prepare_extract_jobs()` / `extract_fields_many()` |
| Design System Generation | Giant "generate a design system" prompt | `core.validate_contrast()`, `core.assemble_theme()` (Core-Only or staged `llm.generate_tokens()`) |
| Data Analysis | Paste CSV, ask for insights | `core.load_dataset()`, `core.profile_columns()`, host agent synthesizes compact stats |
| Code Review | Paste files, ask for feedback | `core.parse_ast()`, `core.score_complexity()`, `llm.prepare_classify_jobs()` → parallel subagents |
| Document Processing | "Summarize this corpus" | `core.segment_document()`, staged shard extraction via subagents, `core.assemble_report()` |
| Competitive Intelligence | "Research competitor X" | `core.fetch_company_data()`, staged/batch extraction, `core.rank_by()` |

---

## 3. Three Architectural Layers

### Layer 1: Control Plane (the Agent Harness / Orchestrating LLM)
The control plane (Claude Code, Antigravity, Codex, Cursor, Gemini CLI, or an API-driven runner) reads `<task-name>-sdk/SKILL.md` and `prompts/system.md`, then generates Python code that composes SDK primitives for the current request. It delegates heavy deterministic work to Python and reserves LLM reasoning strictly for high-leverage semantic steps.

### Layer 2: SDK Layer (`<task_name>_sdk/`)
- **`core.py`:** Deterministic atomic primitives (pure transforms and explicit-timeout I/O, zero LLM calls).
- **`llm.py` (optional — omitted with `--no-llm`):** Narrow intelligence operations — one module-level `_PROMPT_*` constant per operation, typed dataclass or Pydantic v2 parser shared across **keyless staged mode** (`prepare_*_jobs` / `apply_*_results`) and **direct/CLI mode** (`<op>` / `<op>_many`).
- **`utils.py`:** Pluggable `call_llm` (`TAC_BACKEND=auto|staged|cli|api`, custom callable/MCP backends), `parse_json_robust`, `retry`, `batch`, `dedupe_by`, `flatten`.

### Layer 3: State & Job-Shard Layer (`orchestrate.py` — Filesystem Persistence)
Multi-turn workflows and keyless subagent fan-out persist explicit JSON checkpoints atomically (`tmp_file.replace(state_file)`) rather than relying on implicit REPL variables:

```text
.tac_state/
├── <task_id>/
│   ├── state.json            ← Current TaskState (atomically replaced each turn)
│   ├── turns.jsonl           ← Append-only turn audit log
│   └── artifacts/            ← Large intermediate files (stored by path reference)
└── jobs/
    └── <batch_id>/
        ├── manifest.json     ← Prompt contract, JSON schema, shard index, expected job IDs
        ├── shard_0.json      ← Disjoint input shard 0 (owned by host or subagent 0)
        ├── shard_1.json      ← Disjoint input shard 1 (owned by subagent 1)
        ├── results_0.json    ← Validated output shard 0
        └── results_1.json    ← Validated output shard 1
```

---

## 4. Keyless Execution Inside Agent Harnesses (Zero External API Keys)

When a developer or user runs a TaC SDK inside an already-authenticated agent harness (**Claude Code, Antigravity, Codex, Cursor, Gemini CLI**), the harness **already is an LLM** and usually does not expose raw provider API keys to child shell processes — nor can a plain Python subprocess call back up into the host agent's private inference loop.

TaC solves this cleanly with **four complementary execution strategies**:

### Strategy A: Staged Yield-and-Resume (`prepare_*` → Host / Subagents → `apply_*`) — *Universal Default*
Inverts the boundary so Python never needs an outbound LLM HTTP connection:
1. **Stage (Python):** `core.py` fetches, filters, and dedupes raw data; `llm.prepare_<op>_jobs(...)` compiles `_PROMPT_*` templates + JSON schema into disjoint `.tac_state/jobs/<batch>/shard_<k>.json` files and prints a tiny manifest summary.
2. **Reason (Host Agent or Parallel Subagents — $0 extra API key):**
   - *Small batches (≤15 items):* Host agent reads `shard_0.json` directly in-context and writes `results_0.json`.
   - *Large batches (20–500+ items):* Host agent spawns N parallel subagents (e.g., Antigravity `invoke_subagent`, Claude Code `Agent`/`Task`, Codex parallel agents), each assigned one disjoint `shard_k.json` → `results_k.json`.
3. **Validate & Continue (Python):** `llm.apply_<op>_results(batch_dir)` parses and strictly validates every shard against the dataclass/Pydantic schema, returns `(typed_results, missing_or_invalid_ids)` for targeted retry, and hands clean objects back to `core.py` and `TaskState`.

**Why this is the default:** Works identically in 100% of agent harnesses, uses existing harness auth/subscriptions, scales horizontally via native subagents, and keeps raw bulk data out of the main context window.

### Strategy B: Core-Only SDKs (`--no-llm`)
When a workflow only needs 1–2 reasoning steps (planning, synthesis) and 90% deterministic Python (`core.py`), omit `llm.py` completely. Python distills 10,000 raw records into a compact table/summary, and the host harness reasons directly over that output.

### Strategy C: Headless Harness CLI Adapter (`TAC_BACKEND=cli`) — *Optional Local Mode*
For local developer machines with an authenticated non-interactive harness CLI (`claude -p`, `codex exec`, `gemini -p`, or custom `TAC_CLI_CMD`), `utils.call_llm()` can invoke that CLI subprocess synchronously.
- **Trade-offs:** Keeps synchronous `*_many()` calls keyless locally, **but** is unavailable in remote/sandboxed VMs without the CLI, adds per-call subprocess startup overhead, and can trigger nested-session guards inside an active CLI session. Keep it opt-in (`TAC_BACKEND=cli`).

### Strategy D: Direct API (`TAC_BACKEND=api`) & Protocol Bridges (MCP Sampling)
- **Direct API:** Used in production services, CI jobs, and headless cloud sandboxes where `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` (or `OPENAI_BASE_URL`), or `GEMINI_API_KEY` is brokered via a gateway.
- **MCP `sampling/createMessage`:** When a TaC SDK is wrapped behind an MCP server, pass a thin callable `client=mcp_sample_fn` into `llm.*` so the MCP server requests completions from the host MCP client without holding API keys.

---

## 5. Sandboxing & Execution Safety

Executing LLM-generated code is **remote code execution by design** — especially when processing untrusted web pages, PDFs, emails, or third-party data (indirect prompt injection). Never run generated TaC scripts directly on a developer workstation or production host with ambient secrets.

### Choosing a Sandbox Runtime
| Runtime | Isolation Mechanism | Best Fit |
|---------|--------------------|----------|
| **E2B / Modal / Daytona** | Ephemeral Firecracker / gVisor microVMs | Production SaaS agents running untrusted Python |
| **Cloudflare Sandboxes** | Isolated container instances alongside Workers | Edge-hosted agent platforms & Code Mode backends |
| **Rootless Docker / Podman** | Namespaces + seccomp + read-only rootfs | Self-hosted internal pipelines and CI runners |
| **Pyodide / WebAssembly (WASM)** | Linear memory sandbox in browser/edge runtime | Pure-Python transforms without native C extensions or sockets |

### Mandatory Hardening Checklist
1. **Zero secrets in sandbox whenever possible:** Prefer **Staged** or **Core-Only** mode inside harnesses so sandboxes hold zero LLM API keys. In Direct API mode, broker calls through a trusted egress proxy with scoped short-lived tokens.
2. **Default-deny egress:** Block cloud metadata IPs (`169.254.169.254`), RFC 1918 internal subnets, and unapproved domains.
3. **Hard resource limits:** Enforce wall-clock timeout, CPU/RAM limits, PID limits, read-only rootfs, and bounded writable workspace.
4. **Output truncation & audit logging:** Cap stdout/stderr returned to the LLM context so noisy scripts cannot trigger context rot.

---

## 6. Task Domain Taxonomy

| Domain Type | Goal | Core Primitives (`core.py`) | Intelligence Primitives (`llm.py`) | Orchestration Shape |
|-------------|------|-----------------------------|------------------------------------|---------------------|
| **Retrieval** | Collect & distill external data | `fetch_*`, `filter_*`, `dedupe_by`, `score_*` | `extract_*`, `verify_*` (+ staged pair) | Fan-out → dedupe → rank → staged/batch extract → verify |
| **Generation** | Produce structured artifacts | `parse_spec_*`, `validate_*`, `assemble_*` | `plan_*`, `generate_*`, `refine_*` (or `--no-llm`) | Parse → plan → generate → validate → refine |
| **Analysis** | Score, classify & synthesize | `load_*`, `profile_*`, `segment_*`, `score_*` | `classify_*`, `summarize_*` (+ staged pair) | Load → profile → segment → staged/batch classify → summarize |
| **Transformation** | Convert schemas & enrich | `read_*`, `validate_schema_*`, `map_*`, `normalize_*`, `write_*` | `enrich_*`, `infer_*` (+ staged pair) | Read → validate → map/normalize → staged/batch enrich → write |

---

## 7. The Control-Plane LLM's Role

The control-plane harness relies on `SKILL.md` to know:
1. **How to run with zero API keys** (`prepare_*_jobs` → host/subagent shard solve → `apply_*_results`, or Core-Only Python calls)
2. **What primitives exist** (complete function tables with exact types)
3. **How to persist and resume state** (`TaskState`, `run_task_loop`, `resume_task_loop`)

---

## 8. Failure Modes to Avoid

1. **Requiring external API keys inside an agent harness:** Forces users to configure redundant keys/billing when the host harness can solve staged shards natively.
2. **Coarse SDK (`do_everything()`):** Gives the control plane nothing to compose. Expose atomic primitives first.
3. **Prompt pollution:** Building prompts inline via f-strings hides them from inspection and evaluation. Keep one `_PROMPT_*` constant per operation at module level and reuse it across staged and direct modes.
4. **Shared mutable output file for parallel subagents:** Causes write races. Always assign each subagent a disjoint `shard_<k>.json` → `results_<k>.json`.
5. **Colliding `sdk` package name:** Always namespace as `<task_name>_sdk`.
6. **Unsandboxed execution / raw secrets in sandbox:** Turns indirect prompt injection into host compromise or credential exfiltration.
