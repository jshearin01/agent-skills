# Task as Code (TaC) — Pattern Theory & 2026 Ecosystem

## Table of Contents
1. Origin & 2026 Code-Execution Ecosystem
2. The Generalization
3. Three Architectural Layers
4. Sandboxing & Execution Safety
5. Task Domain Taxonomy
6. The Control-Plane LLM's Role
7. Failure Modes to Avoid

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
- **Native control flow & parallelism:** Loops, conditionals, `ThreadPoolExecutor` / `asyncio.gather`, and early exits come for free from Python.
- **Dynamic adaptation:** The control-plane LLM writes a bespoke pipeline per user request rather than being locked into a static workflow.

---

## 2. The Generalization

Expose domain operations as composable, typed Python SDK primitives (`<task_name>_sdk`), then let a control-plane LLM generate orchestration code:

| Domain | Traditional Approach | TaC Approach |
|--------|---------------------|--------------|
| Web Research | Call search API → dump full results into model context | `core.fetch_pages()`, `core.dedupe_by()`, `llm.extract_fields_many()` |
| Design System Generation | Giant "generate a design system" prompt | `core.validate_contrast()`, `llm.generate_tokens()`, `core.assemble_theme()` |
| Data Analysis | Paste CSV, ask for insights | `core.load_dataset()`, `core.profile_columns()`, `llm.summarize_anomalies()` |
| Code Review | Paste files, ask for feedback | `core.parse_ast()`, `core.score_complexity()`, `llm.classify_smell_many()` |
| Document Processing | "Summarize this corpus" | `core.segment_document()`, `llm.extract_entities_many()`, `llm.synthesize_summary()` |
| Competitive Intelligence | "Research competitor X" | `core.fetch_company_data()`, `llm.extract_features_many()`, `core.rank_by()` |

---

## 3. Three Architectural Layers

### Layer 1: Control Plane (the orchestrating LLM)
The control-plane LLM reads `<task-name>-sdk/SKILL.md` and `prompts/system.md`, then generates Python code that composes SDK primitives for the current request. It delegates domain-heavy logic to the SDK and writes plain Python only for request-specific glue (custom sorting, regexes, aggregations).

### Layer 2: SDK Layer (`<task_name>_sdk/`)
- **`core.py`:** Deterministic atomic primitives (pure transforms and explicit-timeout I/O, zero LLM calls).
- **`llm.py`:** Narrow LLM-powered operations — one module-level `_PROMPT_*` constant per function, typed dataclass or Pydantic v2 output (or native Structured Outputs), plus parallel `*_many()` batch variants.
- **`utils.py`:** Standalone, provider-agnostic `call_llm`, `parse_json_robust`, `retry`, `batch`, `dedupe_by`, `flatten`.

### Layer 3: State Layer (`orchestrate.py` — Filesystem Persistence)
Multi-turn workflows persist explicit `TaskState` JSON checkpoints atomically (`tmp_file.replace(state_file)`) rather than relying on implicit REPL variables:

```text
.tac_state/
└── <task_id>/
    ├── state.json       ← Current TaskState (atomically replaced each turn)
    ├── turns.jsonl      ← Append-only turn audit log
    └── artifacts/       ← Large intermediate files (stored by path reference)
```

Explicit filesystem state prevents cluttered-namespace drift on long trajectories and allows clean recovery via `resume_task_loop()`.

---

## 4. Sandboxing & Execution Safety

Executing LLM-generated code is **remote code execution by design** — especially when the code processes untrusted web pages, PDFs, emails, or third-party data (indirect prompt injection). Never run generated TaC scripts directly on a developer workstation or production host with ambient secrets.

### Choosing a Sandbox Runtime
| Runtime | Isolation Mechanism | Best Fit |
|---------|--------------------|----------|
| **E2B / Modal / Daytona** | Ephemeral Firecracker / gVisor microVMs | Production SaaS agents running untrusted Python |
| **Cloudflare Sandboxes** | Isolated container instances alongside Workers | Edge-hosted agent platforms & Code Mode backends |
| **Rootless Docker / Podman** | Namespaces + seccomp + read-only rootfs | Self-hosted internal pipelines and CI runners |
| **Pyodide / WebAssembly (WASM)** | Linear memory sandbox in browser/edge runtime | Pure-Python transforms without native C extensions or sockets |

### Mandatory Hardening Checklist
1. **Least-privilege secrets (never in sandbox env):** Keep provider API keys and database credentials outside the sandbox. Route LLM and external API calls through a trusted host/egress proxy that attaches scoped credentials and enforces rate/spend limits.
2. **Default-deny egress:** Block cloud metadata IPs (`169.254.169.254`), RFC 1918 internal subnets, and unapproved domains. Allowlist only required endpoints.
3. **Hard resource limits:** Enforce wall-clock timeout, CPU/RAM limits, PID limits, read-only root filesystem, and bounded writable workspace (e.g., `/tmp` quota).
4. **Output truncation & audit logging:** Cap stdout/stderr returned to the LLM context so a noisy script cannot cause context rot or token spikes; log every executed script and exit code.

---

## 5. Task Domain Taxonomy

| Domain Type | Goal | Core Primitives (`core.py`) | LLM Primitives (`llm.py`) | Orchestration Shape |
|-------------|------|-----------------------------|---------------------------|---------------------|
| **Retrieval** | Collect & distill external data | `fetch_*`, `filter_*`, `dedupe_by`, `score_*` | `extract_*`, `verify_*` | Fan-out → dedupe → rank → batch extract → verify |
| **Generation** | Produce structured artifacts | `parse_spec_*`, `validate_*`, `assemble_*` | `plan_*`, `generate_*`, `refine_*` | Parse → plan → parallel generate → validate → refine |
| **Analysis** | Score, classify & synthesize | `load_*`, `profile_*`, `segment_*`, `score_*` | `classify_*`, `summarize_*` | Load → profile → segment → batch classify → summarize |
| **Transformation** | Convert schemas & enrich | `read_*`, `validate_schema_*`, `map_*`, `normalize_*`, `write_*` | `enrich_*`, `infer_*` | Read → validate → map/normalize → batch enrich → write |

---

## 6. The Control-Plane LLM's Role

The control-plane LLM relies on `SKILL.md` to know:
1. **What primitives exist** (complete function tables with exact types)
2. **How to compose them** (2–3 runnable end-to-end patterns first)
3. **How to persist and resume state** (`TaskState`, `run_task_loop`, `resume_task_loop`)

Clear `verb_noun` names, complete type hints, and concise docstrings make the SDK self-describing without trial-and-error runs.

---

## 7. Failure Modes to Avoid

1. **Coarse SDK (`do_everything()`):** Gives the control-plane LLM nothing to compose. Expose atomic primitives first.
2. **Prompt pollution:** Building prompts inline via f-strings hides them from inspection and evaluation. Keep one `_PROMPT_*` constant per LLM function at module level.
3. **Implicit REPL state:** Accumulating hidden globals degrades long runs. Use typed `TaskState` + atomic JSON checkpoints.
4. **Missing `*_many` batch variants:** Forces serial loops over 100 items instead of concurrent execution with graceful per-item failure handling.
5. **Colliding `sdk` package name:** Naming every generated package `sdk` breaks multi-SDK environments. Always namespace as `<task_name>_sdk`.
6. **Unsandboxed execution / raw secrets in sandbox:** Turns indirect prompt injection into host compromise or credential exfiltration.
