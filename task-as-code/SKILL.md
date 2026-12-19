---
name: task-as-code
description: >
  Generate a reusable, platform-agnostic Python SDK for any task domain using the Task as
  Code (TaC) pattern — aligned with Perplexity's Search as Code, Cloudflare Code Mode,
  Anthropic Programmatic Tool Calling (PTC) / Code Execution with MCP, and smolagents.
  Works both with zero external LLM API keys inside agent harnesses (Claude Code,
  Antigravity, Codex, Cursor, Gemini CLI) via staged host/subagent execution, headless
  CLI adapters, or Core-Only SDKs, AND with direct provider APIs for production/CI.
  Use this skill whenever someone wants to make a complex multi-step task reusable and
  programmable: building an SDK for a domain (design systems, data analysis, document
  processing, code review, market research, competitive intelligence), creating a workflow
  that benefits from sandboxed code execution, parallelism, and composable primitives, or
  packaging agentic task logic so any LLM or agent harness can orchestrate it via Python.
---

# Task as Code (TaC)

A meta-skill for creating domain-specific, reusable Python SDKs that expose typed task primitives for LLM code orchestration — the portable library counterpart to **Perplexity Search as Code (SaC)**, **Cloudflare Code Mode**, **Anthropic Programmatic Tool Calling (PTC) / Code Execution with MCP**, and **Hugging Face `smolagents`**.

## What is Task as Code?

Traditional tool-calling agents loop serially through JSON tool calls, dumping every raw intermediate result into the LLM context window. TaC inverts this: you expose the domain's building blocks as a typed Python SDK (`<task_name>_sdk`), and a control-plane LLM or agent harness writes short Python orchestration code that runs inside an **isolated sandbox**, filters/transforms/batches data deterministically in Python, and returns only distilled results to the model context.

**The three layers of every TaC SDK:**

1. **Control Plane** — An agent harness (Claude Code, Antigravity, Codex, Cursor, Gemini CLI) or orchestrating LLM reads `SKILL.md` and generates request-specific Python code executed in a sandbox.
2. **SDK Layer (`<task_name>_sdk/`)** — Composable Python primitives: deterministic ops (`core.py`), optional intelligence primitives (`llm.py`) supporting both keyless staged execution and direct API/CLI calls, and shared utilities (`utils.py`).
3. **State Layer (`orchestrate.py`)** — Atomic filesystem-backed state (`state.json`, `turns.jsonl`) plus disjoint job-shard staging (`.tac_state/jobs/<batch>/`) for zero-API-key host/subagent parallelism and multi-turn resumption.

**Read [`references/pattern-theory.md`](references/pattern-theory.md) before starting** for the full TaC theory, keyless execution modes, 2026 ecosystem positioning, and sandboxing model.

---

## Execution Modes (Zero-API-Key First)

TaC SDKs do **not** require an external LLM API key when used inside an authenticated agent harness:

| Mode | Trigger / Setup | How Intelligence Runs | Best For |
|------|-----------------|----------------------|----------|
| **1. Harness-Native / Staged (Default when keyless)** | No API key needed (`TAC_BACKEND=staged` or `auto`) | `llm.prepare_*_jobs()` writes chunked prompt+schema shards → **host agent or parallel subagents** solve shards → `llm.apply_*_results()` validates into typed objects | **Claude Code, Antigravity, Codex, Cursor, Windsurf, Gemini CLI** — zero extra API bills, native subagent parallelism |
| **2. Core-Only (`--no-llm`)** | Scaffold with `--no-llm` (no `llm.py`) | Python handles all deterministic fetch/filter/transform/state; the **host agent itself** does all reasoning directly | Domains needing only 1–2 synthesis/planning steps |
| **3. Headless Harness CLI (Optional local adapter)** | `TAC_BACKEND=cli` (or `TAC_CLI_CMD`) | `utils.call_llm()` invokes local authenticated CLI (`claude -p`, `codex exec`, `gemini -p`) | Local terminal automation when synchronous `*_many()` is preferred without a separate API key |
| **4. Direct Provider API** | `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`/`OPENAI_BASE_URL`, or `GEMINI_API_KEY` (`TAC_BACKEND=api`) | `utils.call_llm()` calls Anthropic Messages, OpenAI Responses API, or Google Gemini (`google-genai`) | Unattended production services, CI pipelines, remote sandboxes |

> **Custom / MCP Backends:** Any function in `llm.py` also accepts an injectable callable `client=my_fn` (e.g., an MCP `sampling/createMessage` bridge or test stub).

---

## When to Create a TaC SDK

Use TaC when:
- The task has 5+ repeatable operations (fetch, filter, transform, score, classify, extract, validate)
- Workflows vary per request so a rigid pipeline is too brittle, yet serial JSON tool loops waste tokens
- Intermediate data is large (hundreds of rows, docs, or API records) and should be filtered in Python before hitting the LLM context
- You want a reusable, testable, model-agnostic package consumable by any coding agent — with or without external API keys

Skip TaC when a single prompt or simple shell script solves the problem.

---

## Sandboxing & Execution Safety (Mandatory for LLM-Generated Code)

Never execute LLM-generated orchestration code directly on a developer host or production server with ambient credentials. Always run generated scripts inside an isolated sandbox:

| Sandbox Option | Best For | Isolation Boundary |
|----------------|----------|--------------------|
| **E2B / Modal / Daytona** | Managed cloud agent execution | Firecracker / gVisor microVMs |
| **Cloudflare Sandboxes / Code Mode** | Edge/serverless multi-tenant apps | Isolated containers / V8 isolates |
| **Rootless Docker / Podman** | Self-hosted CI & internal services | `--read-only`, `--cap-drop=ALL`, `--pids-limit`, memory/CPU caps, egress proxy |
| **Pyodide / WASM** | Pure-Python data transforms, zero host I/O | WebAssembly linear memory sandbox |

**Credential & egress rules:**
- Prefer **Staged** or **Core-Only** mode inside agent harnesses so no LLM provider keys need to exist inside the execution sandbox at all.
- When Direct API mode is required, broker calls through a least-privilege egress proxy with scoped short-lived tokens — never raw production secrets.
- Enforce wall-clock timeouts, max memory/CPU, bounded output truncation, and domain allowlists on outbound HTTP.

---

## Step 1: Analyze the Task Domain

Before writing code, identify:
1. **Goal:** What end-to-end outcome does the SDK enable?
2. **Deterministic primitives (`core.py`):** Fetch, parse, filter, dedupe, score, rank, transform.
3. **Need `llm.py` or Core-Only (`--no-llm`)?** If the host agent only needs to reason once or twice over distilled Python output, choose `--no-llm`. If the domain needs repeatable per-item classification/extraction/verification across many items, include `llm.py` with both staged (`prepare_*_jobs` / `apply_*_results`) and direct (`<op>` / `<op>_many`) entry points.
4. **Data contracts:** Typed dataclasses or Pydantic v2 models flowing cleanly between functions.
5. **Multi-turn state:** What goes into `TaskState.results`, `visited`, and `metadata`.

**Read [`references/sdk-design.md`](references/sdk-design.md) before Step 3 (implementation).**

---

## Step 2: Design the Primitive Hierarchy

- **Tier 1 — Atomic Primitives (`core.py`):** Single-purpose deterministic Python functions (`fetch_`, `filter_`, `dedupe_by`, `score_`, `transform_`, `segment_`). No LLM calls.
- **Tier 2 — Intelligence Primitives (`llm.py`, optional):** Each operation owns one module-level `_PROMPT_*` constant and exposes:
  - **Keyless Staged Pair (Harness/Subagent Native):** `prepare_<op>_jobs(...)` → writes chunked shard manifests; `apply_<op>_results(...)` → parses & validates shard outputs into typed results + missing/failed IDs.
  - **Direct / CLI Pair:** `<op>(...)` and `<op>_many(...)` for API, CLI (`TAC_BACKEND=cli`), or custom callable backends.

| Domain Type | Example | Core Primitives (`core.py`) | Intelligence Primitives (`llm.py`) |
|------------|---------|-----------------------------|------------------------------------|
| Retrieval | Research | `fetch_`, `filter_`, `dedupe_by`, `score_` | `extract_`, `verify_` (+ `prepare_*_jobs` / `apply_*_results`) |
| Generation | Design systems | `parse_spec_`, `validate_`, `assemble_` | `plan_`, `generate_`, `refine_` (or Core-Only) |
| Analysis | Code review | `load_`, `profile_`, `segment_`, `score_` | `classify_`, `summarize_` (+ staged shard pair) |
| Transformation | ETL | `read_`, `map_`, `normalize_`, `write_` | `enrich_`, `infer_` (+ staged shard pair) |

---

## Step 3: Scaffold the SDK Structure

Run the scaffold script (creates `<task_name>_sdk` by default; pass `--no-llm` for a zero-dependency Core-Only SDK):

```bash
# Full SDK (supports Staged keyless mode, CLI backend, and Direct API mode)
python3 scripts/scaffold_sdk.py <task-name> [output-dir]

# Core-Only SDK (deterministic Python only — host harness does all reasoning directly)
python3 scripts/scaffold_sdk.py <task-name> [output-dir] --no-llm
```

Full SDK layout:

```text
<task-name>-sdk/
├── SKILL.md                  ← Consumer skill (generate in Step 6)
├── pyproject.toml            ← Modern packaging (uv / pip install -e .)
├── requirements.txt          ← Direct dependency pins
├── <task_name>_sdk/          ← Unique package namespace (avoids `sdk` collisions)
│   ├── __init__.py           ← Exports core, [llm,] orchestrate, utils submodules
│   ├── core.py               ← Deterministic primitives
│   ├── llm.py                ← Prompts + staged (prepare/apply) + direct/CLI ops (omitted with --no-llm)
│   ├── orchestrate.py        ← TaskState + atomic save/load + job-shard staging + loop
│   └── utils.py              ← Pluggable call_llm (staged/cli/api/callable), parse_json_robust, retry, batch
├── examples/
│   ├── simple_usage.py       ← Stateless single-turn example
│   ├── staged_usage.py       ← Zero-API-key staged host/subagent example (full SDK)
│   └── agentic_usage.py      ← Multi-turn agentic example with state persistence
└── prompts/
    └── system.md             ← Control-plane system prompt (<2,000 tokens)
```

---

## Step 4: Implement the SDK Modules

### `<task_name>_sdk/core.py` — Deterministic Primitives
- Deterministic Python + explicit I/O timeouts (`timeout: float = 30.0` for HTTP/file reads); zero LLM calls.
- Every public function has full type annotations (all parameters + return type) and a docstring with Args/Returns/Example.
- Reuse `dedupe_by` from `.utils` instead of duplicating logic.

### `<task_name>_sdk/llm.py` — Intelligence Operations (Skip for `--no-llm`)
Each operation owns **one** module-level `_PROMPT_*` constant and shares **one** typed parser (`parse_<op>_result`) across both keyless staged execution and direct API/CLI execution:

```python
from pathlib import Path
from typing import Any
from . import orchestrate
from .utils import call_llm, parse_json_robust

# 1) Keyless Staged Execution (works in Claude Code, Antigravity, Codex, Cursor with zero API keys):
#    manifest = llm.prepare_classify_jobs(texts, categories, batch_dir=Path(".tac_state/jobs/run1"))
#    -> Host agent or parallel subagents solve shard_k.json -> results_k.json
#    results, missing = llm.apply_classify_results(batch_dir=Path(".tac_state/jobs/run1"))
#
# 2) Direct / CLI / Custom Callable Execution:
#    results = llm.classify_many(texts, categories, client=my_client_or_callable)
```

> **Structured Outputs option:** Because `anthropic`, `openai`, and `google-genai` depend on **Pydantic v2**, you may define `BaseModel` result schemas for both staged JSON Schema manifests and native provider Structured Outputs (see [`references/sdk-design.md`](references/sdk-design.md)).

### `<task_name>_sdk/orchestrate.py` — Atomic State & Disjoint Job Shards
Implements `TaskState`, `save_state` (`tmp_file.replace(state_file)`), `load_state`, `run_task_loop`, `resume_task_loop`, plus **disjoint shard staging** (`JobItem`, `stage_job_shards`, `load_result_shards`, `missing_job_ids`) so parallel subagents write separate `results_<k>.json` files without lock contention.

### `<task_name>_sdk/utils.py` — Pluggable LLM Caller & Shared Helpers
Implements `call_llm` with `TAC_BACKEND=auto|staged|cli|api`, injectable callables (`client=fn`), headless harness CLI adapter (`claude -p`, `codex exec`, `gemini -p`, or `TAC_CLI_CMD`), Anthropic Messages / OpenAI Responses API / Google Gemini, `StagedExecutionRequired` guidance when keyless, `parse_json_robust`, `retry`, `batch`, `dedupe_by`, and `flatten`.

---

## Step 5: Write Examples & Control-Plane Prompt

- **`examples/staged_usage.py`** (full SDK) — Zero-API-key staged workflow runnable immediately without secrets.
- **`examples/simple_usage.py`** — Stateless single-turn script (`core` + `llm` or pure `core` for `--no-llm`).
- **`examples/agentic_usage.py`** — Multi-turn loop with `.tac_state/` checkpointing and `resume_task_loop`.
- **`prompts/system.md`** — Concise control-plane prompt (<2,000 tokens) covering both keyless staged mode and direct execution.

---

## Step 6: Validate & Generate Consumer `SKILL.md`

```bash
python3 scripts/gen_consumer_skill.py <task-name>-sdk/
python3 scripts/validate_sdk.py <task-name>-sdk/ --strict
```

Review the generated `SKILL.md` against [`references/skill-output-template.md`](references/skill-output-template.md) and ensure it stays under 500 lines (~2,000 tokens), documents Zero-API-Key execution clearly, uses the real `<task_name>_sdk` imports, and has no remaining `TODO` placeholders.

---

## Output Checklist

- [ ] `<task_name>_sdk/__init__.py` exports `core`, [`llm`,] `orchestrate`, `utils` submodules (`__all__`)
- [ ] Every public function in `core.py` (and `llm.py` if present) has full parameter + return type hints and docstrings
- [ ] If `llm.py` is present: every LLM op references a module-level `_PROMPT_*` constant, shares its parser across `prepare_*_jobs` / `apply_*_results` and direct `<op>` / `<op>_many`, and propagates `StagedExecutionRequired` / `LLMConfigError`
- [ ] `orchestrate.py` passes real `TaskState` JSON roundtrip persistence (`tmp.replace()`) and disjoint job-shard staging
- [ ] `utils.py` supports `TAC_BACKEND=auto|staged|cli|api`, injectable callables, Anthropic/OpenAI Responses/Gemini, and `StagedExecutionRequired`
- [ ] `pyproject.toml` (`uv` / `pip`) and `requirements.txt` keep provider SDKs optional so keyless harnesses need zero provider installs
- [ ] `validate_sdk.py <path> --strict` passes all checks (including keyless `STAGED` roundtrip)
- [ ] Consumer `SKILL.md` is <500 lines with valid YAML frontmatter, Zero-API-Key pattern, and zero broken fences or unescaped table pipes

---

## Reference Files & Scripts

| Path | Purpose |
|------|---------|
| [`references/pattern-theory.md`](references/pattern-theory.md) | TaC theory, keyless execution modes (Staged, Core-Only, CLI, MCP Sampling), 2026 ecosystem, sandboxing |
| [`references/sdk-design.md`](references/sdk-design.md) | Naming, dataclasses/Pydantic v2, staged job shards, pluggable `call_llm` (`staged`/`cli`/`api`/callable), testing |
| [`references/skill-output-template.md`](references/skill-output-template.md) | Consumer `SKILL.md` template with Zero-API-Key host/subagent pattern |
| [`scripts/scaffold_sdk.py`](scripts/scaffold_sdk.py) | Scaffold `<task-name>-sdk/` (`--package`, `--no-llm`) with staged & direct utilities |
| [`scripts/validate_sdk.py`](scripts/validate_sdk.py) | Import, AST, state roundtrip, keyless staged roundtrip, frontmatter, and `--strict` validator |
| [`scripts/gen_consumer_skill.py`](scripts/gen_consumer_skill.py) | Introspect SDK modules (full or Core-Only) and generate a clean consumer `SKILL.md` |
