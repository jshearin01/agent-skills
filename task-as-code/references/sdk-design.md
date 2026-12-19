# SDK Design Guide for Task as Code

## Table of Contents
1. Package Layout & Naming Conventions
2. Type Conventions & Structured Outputs
3. Prompt Engineering for SDK Functions
4. Module Implementation Details
5. State Management Patterns
6. Provider-Agnostic LLM Utility
7. Packaging (`pyproject.toml` + `uv`)
8. Testing an SDK

---

## 1. Package Layout & Naming Conventions

### Non-Colliding Package Namespace
Name the Python package `<task_name>_sdk` (snake_case, e.g., `design_system_sdk`, `market_research_sdk`) rather than a generic `sdk` directory so multiple TaC SDKs can be installed in the same virtual environment without import collisions.

### Fixed Module Roles
- `__init__.py` — exports the four submodules (`core`, `llm`, `orchestrate`, `utils`) via `__all__`
- `core.py` — deterministic atomic primitives (pure transforms + explicit-timeout I/O; zero LLM calls)
- `llm.py` — LLM-powered operations; each LLM-calling function owns one module-level `_PROMPT_*` constant
- `orchestrate.py` — `TaskState`, atomic filesystem persistence, `run_task_loop`, `resume_task_loop`
- `utils.py` — standalone helpers: `call_llm`, `parse_json_robust`, `retry`, `batch`, `dedupe_by`, `flatten`

### Function Naming (`verb_noun`)
- **Deterministic (`core.py`):** `fetch_<resource>`, `filter_<criteria>`, `dedupe_by`, `score_<metric>`, `transform_<how>`, `segment_<how>`, `rank_by`
- **LLM-powered (`llm.py`):** `extract_<what>`, `classify_<what>`, `generate_<what>`, `summarize_<what>`, `verify_<what>`, `refine_<what>`
- **Batch variants (`llm.py`):** `<op>_many(items, ..., concurrency=8)` returning `list[Result | None]` aligned 1:1 with `items`

Avoid generic names (`process()`, `handle()`), noun-only names (`classifier()`), or provider-leaking names (`call_gpt()`).

---

## 2. Type Conventions & Structured Outputs

Use clean, JSON-serializable Python 3.10+ types (`X | Y`, built-in generics `list[...]`, `dict[...]`):

### Option A: Lightweight Dataclasses (Zero Extra Boilerplate)
```python
from dataclasses import dataclass

@dataclass
class ClassifyResult:
    category: str
    confidence: float
    reason: str
```

### Option B: Pydantic v2 Models + Native Structured Outputs (Recommended for Complex Schemas)
Because `anthropic`, `openai`, and `google-genai` already require **Pydantic v2** transitively, using `pydantic.BaseModel` adds zero unexpected weight and unlocks native schema-constrained decoding (`client.responses.parse`, Anthropic `output_config`, Gemini `response_schema`) plus runtime validation:

```python
from pydantic import BaseModel, Field

class ClassifyResult(BaseModel):
    category: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str
```

**Always use:**
- Modern union syntax (`ClassifyResult | None`, not `Optional` / `Union`)
- Complete parameter and return annotations on every public function
- Explicit `client: Any = None` injection for testability

---

## 3. Prompt Engineering for SDK Functions

### Single-Prompt-Per-Function Rule
Each LLM-calling function in `llm.py` references a dedicated module-level `_PROMPT_*` constant — never dynamically concatenated inside the function body.

```python
_PROMPT_SCORE_RELEVANCE = """\
Score the relevance of the item to the goal on a scale of 0.0 to 1.0.
Return JSON only: {{"score": <float>, "reason": "<one sentence>"}}
Return {{"score": 0.0, "reason": "not relevant"}} if clearly unrelated.
Goal: {goal}
Item: {item}"""
```

**Prompt rules:** one task per prompt, explicit JSON format (or native Structured Output schema), clear fallback behavior, concise (<300 tokens), zero preamble.

### Graceful Batch Variants (`*_many`)
Individual item failures must degrade to `None` instead of crashing the whole batch:

```python
from concurrent.futures import ThreadPoolExecutor

def classify_many(
    items: list[str],
    categories: list[str],
    concurrency: int = 8,
    client: Any = None,
) -> list[ClassifyResult | None]:
    """Batch-classify items concurrently; returns None for any failed item."""
    if not items:
        return []

    def _safe_classify(text: str) -> ClassifyResult | None:
        try:
            return classify_item(text, categories, client=client)
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = [pool.submit(_safe_classify, item) for item in items]
        return [f.result() for f in futures]
```

---

## 4. Module Implementation Details

### `core.py` Rules
1. **Deterministic only — zero LLM calls.** Pure Python transformations plus deterministic I/O (HTTP, file, SQL) are allowed; isolate external I/O clearly so pure functions stay unit-testable without network access.
2. Every external I/O helper (HTTP/socket/subprocess) **must** accept an explicit `timeout: float = 30.0` and raise descriptive exceptions on failure.
3. Return materialized `list`s (not lazy generators) so control-plane scripts can inspect `len()`, slice, and serialize cleanly.
4. Reuse shared helpers like `dedupe_by` from `.utils` instead of duplicating implementations.
5. Make sort order explicit and deterministic.

### `llm.py` Rules
1. All prompts live at module top as `_PROMPT_*` constants.
2. Accept injectable `client: Any = None` and forward to `utils.call_llm` (or native Structured Outputs).
3. Return typed dataclasses / Pydantic models (or `None` on failure) — catch `(KeyError, ValueError, TypeError)` when parsing dicts.
4. Pair every single-item operation with a resilient `*_many` batch variant (or async `asyncio.gather` + semaphore variant when building async SDKs).

### `orchestrate.py` Rules
1. `TaskState` must round-trip cleanly through `json.dumps(dataclasses.asdict(state))` and `TaskState(**data)`.
2. `save_state` writes to a `.tmp` file and commits via `tmp_file.replace(state_file)` (atomic on both POSIX and Windows).
3. `run_task_loop` appends structured turn records to `<state_dir>/<task_id>/turns.jsonl`.
4. `executor_fn` signature: `(TaskState) -> TaskState`; `goal_met_fn` signature: `(TaskState) -> bool`.

### `utils.py` Rules
1. Standalone module — zero imports from `core`, `llm`, or `orchestrate`.
2. `call_llm` is provider-agnostic (Anthropic, OpenAI Responses API + `OPENAI_BASE_URL`, Gemini `google-genai`) and **re-raises `LLMConfigError`** instead of swallowing configuration errors.
3. `parse_json_robust` decodes from the **earliest valid `{` or `[`** (so JSON arrays like `[{"a": 1}]` parse as `list`, not `{"a": 1}`).
4. `retry` validates `attempts >= 1` and applies exponential backoff with jitter.

---

## 5. State Management Patterns

```python
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import dataclasses
import json

DOMAIN_NAME = "example-domain"

def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()

@dataclass
class TaskState:
    task_id: str
    goal: str
    domain: str = DOMAIN_NAME
    turn: int = 0
    status: str = "running"  # running | completed | incomplete | failed
    results: list[dict] = field(default_factory=list)
    visited: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    created_at: str = field(default_factory=_utcnow)
    updated_at: str = field(default_factory=_utcnow)

def save_state(state: TaskState, state_dir: Path) -> Path:
    task_dir = state_dir / state.task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    state_file = task_dir / "state.json"
    tmp_file = task_dir / "state.json.tmp"
    tmp_file.write_text(
        json.dumps(dataclasses.asdict(state), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    tmp_file.replace(state_file)  # Cross-platform atomic replace (POSIX + Windows)
    return state_file
```

---

## 6. Provider-Agnostic LLM Utility (`utils.py`)

Key 2026 invariants for `call_llm()`:
- **Configurable model defaults:** Support `TAC_MODEL` (global override) and per-provider overrides (`TAC_ANTHROPIC_MODEL`, `TAC_OPENAI_MODEL`, `TAC_GEMINI_MODEL`) with current defaults (`claude-sonnet-4-6`, `gpt-5-mini`, `gemini-2.5-flash`).
- **OpenAI Responses API:** Call `client.responses.create(...)` and read `resp.output_text`. Do **not** pass `temperature` unless explicitly specified (`temperature is not None`), so reasoning/GPT-5 models never fail with HTTP 400. Support `OPENAI_BASE_URL` for OpenAI-compatible gateways/local servers.
- **Anthropic Messages API:** Pass `temperature` only when explicitly specified; extract text safely by iterating content blocks (`b.type == "text"`) so `ThinkingBlock` never crashes `resp.content[0].text`.
- **Google Gemini (`google-genai`):** Auto-detect `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) and call `client.models.generate_content(...)`.
- **Never swallow `LLMConfigError`:** Configuration bugs must fail loudly; only transient runtime/API errors return `None`.

```python
import os
import sys
from typing import Any

DEFAULT_MODEL_ANTHROPIC = os.environ.get("TAC_ANTHROPIC_MODEL", "claude-sonnet-4-6")
DEFAULT_MODEL_OPENAI = os.environ.get("TAC_OPENAI_MODEL", "gpt-5-mini")
DEFAULT_MODEL_GEMINI = os.environ.get("TAC_GEMINI_MODEL", "gemini-2.5-flash")


class LLMConfigError(RuntimeError):
    """Raised when no LLM API key is configured or client type is unsupported."""


def _extract_anthropic_text(resp: Any) -> str | None:
    """Safely extract text from Anthropic responses, skipping ThinkingBlock items."""
    parts: list[str] = []
    for block in getattr(resp, "content", []) or []:
        block_type = getattr(block, "type", None)
        if block_type == "text" or (block_type is None and hasattr(block, "text")):
            text = getattr(block, "text", None)
            if isinstance(text, str):
                parts.append(text)
    return "\n".join(parts) if parts else None


def call_llm(
    prompt: str,
    model: str | None = None,
    client: Any = None,
    max_tokens: int = 1024,
    temperature: float | None = None,
    system: str | None = None,
) -> str | None:
    """Provider-agnostic LLM call supporting Anthropic, OpenAI Responses API, and Gemini."""
    if client is None:
        client = _get_default_client()

    resolved_model = model or os.environ.get("TAC_MODEL")

    try:
        module = type(client).__module__.split(".")[0]

        if module == "anthropic":
            kwargs: dict[str, Any] = {
                "model": resolved_model or DEFAULT_MODEL_ANTHROPIC,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system:
                kwargs["system"] = system
            if temperature is not None:
                kwargs["temperature"] = temperature
            resp = client.messages.create(**kwargs)
            return _extract_anthropic_text(resp)

        elif module == "openai":
            kwargs = {
                "model": resolved_model or DEFAULT_MODEL_OPENAI,
                "input": prompt,
                "max_output_tokens": max_tokens,
            }
            if system:
                kwargs["instructions"] = system
            if temperature is not None:
                kwargs["temperature"] = temperature
            resp = client.responses.create(**kwargs)
            return getattr(resp, "output_text", None)

        elif module == "google":
            from google.genai import types

            cfg_kwargs: dict[str, Any] = {"max_output_tokens": max_tokens}
            if system:
                cfg_kwargs["system_instruction"] = system
            if temperature is not None:
                cfg_kwargs["temperature"] = temperature
            resp = client.models.generate_content(
                model=resolved_model or DEFAULT_MODEL_GEMINI,
                contents=prompt,
                config=types.GenerateContentConfig(**cfg_kwargs),
            )
            return getattr(resp, "text", None)

        else:
            raise LLMConfigError(f"Unsupported client type: {type(client).__name__}")

    except LLMConfigError:
        raise
    except Exception as e:
        print(f"[call_llm] Error: {e}", file=sys.stderr)
        return None


def _get_default_client() -> Any:
    """Auto-detect LLM client from environment variables."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            import anthropic
            return anthropic.Anthropic()
        except ImportError as exc:
            raise LLMConfigError("Install 'anthropic' to use ANTHROPIC_API_KEY.") from exc

    if os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_BASE_URL"):
        try:
            import openai
            base_url = os.environ.get("OPENAI_BASE_URL")
            return openai.OpenAI(base_url=base_url) if base_url else openai.OpenAI()
        except ImportError as exc:
            raise LLMConfigError("Install 'openai' to use OPENAI_API_KEY / OPENAI_BASE_URL.") from exc

    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        try:
            from google import genai
            return genai.Client()
        except ImportError as exc:
            raise LLMConfigError("Install 'google-genai' to use GEMINI_API_KEY.") from exc

    raise LLMConfigError(
        "No LLM API key found. Set ANTHROPIC_API_KEY, OPENAI_API_KEY (or OPENAI_BASE_URL), or GEMINI_API_KEY."
    )
```

---

## 7. Packaging (`pyproject.toml` + `uv`)

Ship `pyproject.toml` alongside `requirements.txt` so downstream users and sandboxes can install cleanly via `uv sync` or `pip install -e .`:

```toml
[build-system]
requires = ["hatchling>=1.25"]
build-backend = "hatchling.build"

[project]
name = "design-system-sdk"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "pydantic>=2.10.0",
]

[project.optional-dependencies]
anthropic = ["anthropic>=0.49.0"]
openai = ["openai>=1.70.0"]
gemini = ["google-genai>=1.0.0"]
all = ["anthropic>=0.49.0", "openai>=1.70.0", "google-genai>=1.0.0"]
dev = ["pytest>=8.0.0"]
```

---

## 8. Testing an SDK

### Minimal Test Layout
```text
tests/
├── test_core.py         ← Unit tests for deterministic primitives (mock external I/O)
├── test_llm.py          ← Unit tests for llm functions using isolated fake clients
├── test_orchestrate.py  ← TaskState JSON roundtrip, loop termination, resume
├── test_utils.py        ← parse_json_robust (objects + arrays), retry, batch, dedupe_by
└── conftest.py          ← Shared fixtures
```

### Clean Test Fixtures (Never Mutate `MagicMock.__module__`)
Mutating `type(MagicMock()).__module__` corrupts every `MagicMock` in the entire pytest process. Instead, define a tiny local fake client class:

```python
from types import SimpleNamespace
import pytest


class _FakeAnthropicClient:
    __module__ = "anthropic.client"

    def __init__(self, payload: str) -> None:
        self.messages = SimpleNamespace(
            create=lambda **kwargs: SimpleNamespace(
                content=[
                    SimpleNamespace(type="thinking", thinking="internal reasoning"),
                    SimpleNamespace(type="text", text=payload),
                ]
            )
        )


@pytest.fixture
def fake_anthropic_client() -> _FakeAnthropicClient:
    return _FakeAnthropicClient('{"category": "A", "confidence": 0.9, "reason": "test"}')
```

### State Roundtrip Test
```python
def test_state_roundtrip(tmp_path):
    state = TaskState(task_id="test-123", goal="test goal", domain="test-domain")
    state.results.append({"id": 1, "data": "value"})
    save_state(state, tmp_path)
    loaded = load_state(tmp_path, "test-123")
    assert loaded is not None
    assert loaded.task_id == state.task_id
    assert loaded.domain == "test-domain"
    assert loaded.results == state.results
```

### Batch Alignment & Fault-Tolerance Test
```python
def test_classify_many_preserves_order(fake_anthropic_client):
    items = ["item_a", "item_b", "item_c"]
    results = classify_many(items, ["X", "Y"], client=fake_anthropic_client)
    assert len(results) == len(items)
```

### Quality Checklist
- [ ] `python3 -c "from <task_name>_sdk import core, llm, orchestrate, utils"` succeeds
- [ ] `python3 scripts/validate_sdk.py <path> --strict` passes all checks
- [ ] `examples/simple_usage.py` and `examples/agentic_usage.py` run cleanly
- [ ] Every `_PROMPT_*` constant is referenced by its LLM function
- [ ] Zero hardcoded API keys or unsandboxed `eval`/`exec` calls
