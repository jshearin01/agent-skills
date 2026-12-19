---
name: task-as-code
description: >
  Generate a reusable, platform-agnostic Python SDK for any task domain using the Task as
  Code (TaC) pattern — aligned with Perplexity's Search as Code, Cloudflare Code Mode,
  Anthropic Programmatic Tool Calling (PTC) / Code Execution with MCP, and smolagents.
  Use this skill whenever someone wants to make a complex multi-step task reusable and
  programmable: building an SDK for a domain (design systems, data analysis, document
  processing, code review, market research, competitive intelligence), creating a workflow
  that benefits from sandboxed code execution, parallelism, and composable primitives, or
  packaging agentic task logic so any LLM can orchestrate it via generated Python code.
---

# Task as Code (TaC)

A meta-skill for creating domain-specific, reusable Python SDKs that expose typed task primitives for LLM code orchestration — the portable library counterpart to **Perplexity Search as Code (SaC)**, **Cloudflare Code Mode**, **Anthropic Programmatic Tool Calling (PTC) / Code Execution with MCP**, and **Hugging Face `smolagents`**.

## What is Task as Code?

Traditional tool-calling agents loop serially through JSON tool calls, dumping every raw intermediate result into the LLM context window. TaC inverts this: you expose the domain's building blocks as a typed Python SDK (`<task_name>_sdk`), and a control-plane LLM writes short Python orchestration code that runs inside an **isolated sandbox**, filters/transforms/batches data deterministically in Python, and returns only distilled results to the model context.

**The three layers of every TaC SDK:**

1. **Control Plane** — An LLM reads `SKILL.md` and generates request-specific Python code executed in a sandbox.
2. **SDK Layer (`<task_name>_sdk/`)** — Composable Python primitives: deterministic ops (`core.py`), focused LLM sub-calls (`llm.py`), and shared utilities (`utils.py`).
3. **State Layer (`orchestrate.py`)** — Atomic filesystem-backed state (`state.json`, `turns.jsonl`) for multi-turn resumption.

**Read [`references/pattern-theory.md`](references/pattern-theory.md) before starting** for the full TaC theory, 2026 code-execution ecosystem positioning, and sandboxing model.

---

## When to Create a TaC SDK

Use TaC when:
- The task has 5+ repeatable operations (fetch, filter, transform, score, classify, extract, validate)
- Workflows vary per request so a rigid pipeline is too brittle, yet serial JSON tool loops waste tokens
- Intermediate data is large (hundreds of rows, docs, or API records) and should be filtered in Python before hitting the LLM context
- You want a reusable, testable, model-agnostic package consumable by any coding agent

Skip TaC when a single structured LLM call or simple shell script solves the problem.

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
- Never inject long-lived production secrets or cloud admin keys into sandbox environment variables; broker API calls through a least-privilege egress proxy with scoped short-lived tokens.
- Enforce wall-clock timeouts, max memory/CPU, bounded output truncation, and domain allowlists on outbound HTTP.

---

## Step 1: Analyze the Task Domain

Before writing code, identify:
1. **Goal:** What end-to-end outcome does the SDK enable?
2. **Deterministic primitives (`core.py`):** Fetch, parse, filter, dedupe, score, rank, transform.
3. **Intelligence primitives (`llm.py`):** Extract, classify, generate, summarize, verify — each with a single focused prompt and structured output schema.
4. **Data contracts:** Typed dataclasses or Pydantic v2 models flowing cleanly between functions.
5. **Multi-turn state:** What goes into `TaskState.results`, `visited`, and `metadata`.

**Read [`references/sdk-design.md`](references/sdk-design.md) before Step 3 (implementation).**

---

## Step 2: Design the Primitive Hierarchy

- **Tier 1 — Atomic Primitives (`core.py`):** Single-purpose deterministic Python functions (`fetch_`, `filter_`, `dedupe_by`, `score_`, `transform_`, `segment_`). No LLM calls.
- **Tier 2 — LLM Primitives & Composites (`llm.py`):** One focused LLM call per function (`classify_`, `extract_`, `summarize_`, `verify_`), plus a parallel `*_many()` batch variant.

| Domain Type | Example | Core Primitives (`core.py`) | LLM Primitives (`llm.py`) |
|------------|---------|-----------------------------|---------------------------|
| Retrieval | Research | `fetch_`, `filter_`, `dedupe_by`, `score_` | `extract_`, `verify_` |
| Generation | Design systems | `parse_spec_`, `validate_`, `assemble_` | `plan_`, `generate_`, `refine_` |
| Analysis | Code review | `load_`, `profile_`, `segment_`, `score_` | `classify_`, `summarize_` |
| Transformation | ETL | `read_`, `map_`, `normalize_`, `write_` | `enrich_`, `infer_` |

---

## Step 3: Scaffold the SDK Structure

Run the scaffold script (creates a non-colliding package name `<task_name>_sdk` by default, or pass `--package <name>`):

```bash
python3 scripts/scaffold_sdk.py <task-name> [output-dir]
```

This creates:

```text
<task-name>-sdk/
├── SKILL.md                  ← Consumer skill (generate in Step 6)
├── pyproject.toml            ← Modern packaging (uv / pip install -e .)
├── requirements.txt          ← Direct dependency pins
├── <task_name>_sdk/          ← Unique package namespace (avoids `sdk` collisions)
│   ├── __init__.py           ← Exports core, llm, orchestrate, utils submodules
│   ├── core.py               ← Deterministic primitives
│   ├── llm.py                ← LLM-powered operations + _PROMPT_* constants
│   ├── orchestrate.py        ← TaskState + atomic save/load + agentic loop
│   └── utils.py              ← Provider-agnostic call_llm, parse_json_robust, retry, batch
├── examples/
│   ├── simple_usage.py       ← Stateless single-turn example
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

### `<task_name>_sdk/llm.py` — LLM-Powered Operations
Each function owns **one** module-level `_PROMPT_*` constant (never assembled inline), accepts `client: Any = None`, returns a typed dataclass or Pydantic v2 model (or `None` on per-item failure), and pairs with a `*_many()` batch variant.

```python
from dataclasses import dataclass
from typing import Any
from .utils import call_llm, parse_json_robust

_PROMPT_CLASSIFY = """\
Classify the item into one of: {categories}.
Return JSON only: {{"category": "<choice>", "confidence": <0.0-1.0>, "reason": "<one sentence>"}}
Item: {item}"""

@dataclass
class ClassifyResult:
    category: str
    confidence: float
    reason: str

def classify_item(
    item: str,
    categories: list[str],
    client: Any = None,
) -> ClassifyResult | None:
    """Classify an item into one of the provided categories."""
    prompt = _PROMPT_CLASSIFY.format(categories=", ".join(categories), item=item)
    raw = call_llm(prompt, client=client)
    data = parse_json_robust(raw)
    if not isinstance(data, dict):
        return None
    try:
        return ClassifyResult(
            category=str(data["category"]),
            confidence=float(data["confidence"]),
            reason=str(data["reason"]),
        )
    except (KeyError, ValueError, TypeError):
        return None
```

> **Structured Outputs option:** Because `anthropic`, `openai`, and `google-genai` already depend on **Pydantic v2**, you may also define `BaseModel` result schemas and pass `response_schema` / native provider Structured Outputs (see [`references/sdk-design.md`](references/sdk-design.md)).

### `<task_name>_sdk/orchestrate.py` — Agentic Loop + Atomic State
Implements `TaskState`, `save_state` (atomic `tmp_file.replace(state_file)`), `load_state`, `run_task_loop`, and `resume_task_loop`.

### `<task_name>_sdk/utils.py` — Shared Helpers
Implements provider-agnostic `call_llm` (supporting **Anthropic Messages**, **OpenAI Responses API** + `OPENAI_BASE_URL`, and **Google Gemini `google-genai`**, with `TAC_MODEL` env overrides, safe `ThinkingBlock` skipping, and reasoning-safe optional `temperature`), `parse_json_robust` (earliest-bracket JSON decoder), `retry`, `batch`, `dedupe_by`, and `flatten`.

---

## Step 5: Write Examples & Control-Plane Prompt

- **`examples/simple_usage.py`** — Stateless single-turn script runnable with `python3 examples/simple_usage.py`.
- **`examples/agentic_usage.py`** — Multi-turn loop with `.tac_state/` checkpointing and `resume_task_loop`.
- **`prompts/system.md`** — Concise control-plane system prompt (<2,000 tokens) with module overview, function inventory, 2 examples, and state cheatsheet.

---

## Step 6: Validate & Generate Consumer `SKILL.md`

```bash
python3 scripts/gen_consumer_skill.py <task-name>-sdk/
python3 scripts/validate_sdk.py <task-name>-sdk/ --strict
```

Review the generated `SKILL.md` against [`references/skill-output-template.md`](references/skill-output-template.md) and ensure it stays under 500 lines (~2,000 tokens), leads with runnable examples using the actual `<task_name>_sdk` imports, and has no remaining `TODO` placeholders.

---

## Output Checklist

- [ ] `<task_name>_sdk/__init__.py` exports `core`, `llm`, `orchestrate`, `utils` submodules (`__all__`)
- [ ] Every public function in `core.py` and `llm.py` has full parameter + return type hints and docstrings
- [ ] Every LLM-calling function in `llm.py` references a module-level `_PROMPT_*` constant and has a graceful `*_many()` batch variant
- [ ] `orchestrate.py` passes real `TaskState` JSON roundtrip persistence (`tmp.replace()`)
- [ ] `utils.py` supports Anthropic, OpenAI Responses API (and `OPENAI_BASE_URL`), and Gemini (`google-genai`), never swallows `LLMConfigError`, and safely skips `ThinkingBlock`
- [ ] `pyproject.toml` (`uv` / `pip`) and `requirements.txt` declare modern dependency bounds
- [ ] `validate_sdk.py <path> --strict` passes all checks
- [ ] Consumer `SKILL.md` is <500 lines with valid YAML frontmatter and zero broken fences or unescaped table pipes

---

## Reference Files & Scripts

| Path | Purpose |
|------|---------|
| [`references/pattern-theory.md`](references/pattern-theory.md) | TaC theory, 2026 ecosystem (Code Mode, PTC, smolagents), sandboxing & safety, domain taxonomy |
| [`references/sdk-design.md`](references/sdk-design.md) | Naming, dataclasses/Pydantic v2, Structured Outputs, modern `call_llm`, testing fixtures |
| [`references/skill-output-template.md`](references/skill-output-template.md) | Consumer `SKILL.md` template and design rules |
| [`scripts/scaffold_sdk.py`](scripts/scaffold_sdk.py) | Scaffold `<task-name>-sdk/` with `<task_name>_sdk/` package, `pyproject.toml`, and working utilities |
| [`scripts/validate_sdk.py`](scripts/validate_sdk.py) | Import, AST, JSON-roundtrip, frontmatter, and `--strict` quality validator |
| [`scripts/gen_consumer_skill.py`](scripts/gen_consumer_skill.py) | Introspect SDK modules and generate a clean consumer `SKILL.md` |
