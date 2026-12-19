# SDK Design Guide for Task as Code

## Table of Contents
1. Package Layout & Naming Conventions
2. Type Conventions & Structured Outputs
3. Prompt Engineering & Staged vs. Direct Dual Entry Points
4. Module Implementation Details
5. State Management & Disjoint Job-Shard Staging
6. Pluggable LLM Utility (`staged` / `cli` / `api` / Callable)
7. Packaging (`pyproject.toml` + `uv`)
8. Testing an SDK (Including Keyless Staged Roundtrips)

---

## 1. Package Layout & Naming Conventions

### Non-Colliding Package Namespace
Name the Python package `<task_name>_sdk` (snake_case, e.g., `design_system_sdk`, `market_research_sdk`) rather than a generic `sdk` directory so multiple TaC SDKs can be installed in the same virtual environment without import collisions.

### Fixed Module Roles
- `__init__.py` — exports `core`, [`llm`,] `orchestrate`, `utils` via `__all__`
- `core.py` — deterministic atomic primitives (pure transforms + explicit-timeout I/O; zero LLM calls)
- `llm.py` *(optional — omit via `--no-llm` for Core-Only SDKs)* — intelligence operations; each operation owns one module-level `_PROMPT_*` constant, one shared typed parser (`parse_*_result`), a **keyless staged pair** (`prepare_*_jobs` / `apply_*_results`), and a **direct/CLI pair** (`<op>` / `<op>_many`)
- `orchestrate.py` — `TaskState`, atomic filesystem persistence, `run_task_loop`, `resume_task_loop`, plus disjoint job-shard staging (`JobItem`, `stage_job_shards`, `load_result_shards`, `missing_job_ids`)
- `utils.py` — standalone helpers: pluggable `call_llm` (`auto|staged|cli|api`/callable), `StagedExecutionRequired`, `parse_json_robust`, `retry`, `batch`, `dedupe_by`, `flatten`

### Function Naming (`verb_noun`)
- **Deterministic (`core.py`):** `fetch_<resource>`, `filter_<criteria>`, `dedupe_by`, `score_<metric>`, `transform_<how>`, `segment_<how>`, `rank_by`
- **Staged Keyless Pair (`llm.py`):** `prepare_<op>_jobs(...) -> Path`, `apply_<op>_results(...) -> tuple[list[Result | None], list[str]]`
- **Direct / CLI Pair (`llm.py`):** `extract_<what>`, `classify_<what>`, `summarize_<what>`, `verify_<what>` + `<op>_many(items, ..., concurrency=8)` returning `list[Result | None]` aligned 1:1 with `items`

Avoid generic names (`process()`, `handle()`), noun-only names (`classifier()`), or provider-leaking names (`call_gpt()`).

---

## 2. Type Conventions & Structured Outputs

Use clean, JSON-serializable Python 3.10+ types (`X | Y`, built-in generics `list[...]`, `dict[...]`):

### Option A: Lightweight Dataclasses (Zero Required Dependencies)
```python
from dataclasses import dataclass

@dataclass
class ClassifyResult:
    category: str
    confidence: float
    reason: str
```

### Option B: Pydantic v2 Models + JSON Schema / Native Structured Outputs
Using `pydantic.BaseModel` gives you runtime validation, `model_json_schema()` for staged job manifests, and native schema-constrained decoding in Direct API mode (`client.responses.parse`, Anthropic `output_config`, Gemini `response_schema`):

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
- Explicit `client: Any = None` injection on direct LLM functions (accepts API clients OR any callable `fn(prompt, ...)` such as an MCP sampling callback or test stub)

---

## 3. Prompt Engineering & Staged vs. Direct Dual Entry Points

### Single-Prompt-Per-Operation Rule
Every intelligence operation in `llm.py` owns **one** module-level `_PROMPT_*` constant and **one** parser function (`parse_<op>_result`) shared between staged keyless mode and direct API/CLI mode — guaranteeing identical prompt contracts and validation regardless of who executes the inference:

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import orchestrate
from .utils import LLMConfigError, call_llm, parse_json_robust

_PROMPT_CLASSIFY = """\
Classify the item into exactly one of these categories: {categories}.
Return JSON only (no markdown): {{"category": "<choice>", "confidence": <0.0-1.0>, "reason": "<one sentence>"}}
Return {{"category": "unknown", "confidence": 0.0, "reason": "cannot classify"}} if unsure.
Item: {item}"""

_CLASSIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "reason": {"type": "string"},
    },
    "required": ["category", "confidence", "reason"],
    "additionalProperties": False,
}

@dataclass
class ClassifyResult:
    category: str
    confidence: float
    reason: str

def parse_classify_result(raw: Any) -> ClassifyResult | None:
    """Parse a raw string or dict into a typed ClassifyResult."""
    data = parse_json_robust(raw) if isinstance(raw, str) else raw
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

### Keyless Staged Pair (`prepare_*_jobs` / `apply_*_results`)
```python
def prepare_classify_jobs(
    items: list[str],
    categories: list[str],
    batch_dir: Path = Path(".tac_state/jobs/classify"),
    shard_size: int = 15,
    item_ids: list[str] | None = None,
) -> Path:
    """Stage classification jobs into disjoint shard files for host agent or parallel subagents."""
    if item_ids is not None and len(item_ids) != len(items):
        raise ValueError("item_ids must have the same length as items")
    ids = item_ids or [str(i) for i in range(len(items))]
    jobs = [
        orchestrate.JobItem(
            id=job_id,
            prompt=_PROMPT_CLASSIFY.format(categories=", ".join(categories), item=text),
            metadata={"index": idx},
        )
        for idx, (job_id, text) in enumerate(zip(ids, items))
    ]
    return orchestrate.stage_job_shards(
        jobs=jobs,
        operation="classify_item",
        schema=_CLASSIFY_SCHEMA,
        batch_dir=batch_dir,
        shard_size=shard_size,
    )


def apply_classify_results(
    batch_dir: Path = Path(".tac_state/jobs/classify"),
) -> tuple[list[ClassifyResult | None], list[str]]:
    """Load, validate, and align shard outputs written by host agent/subagents."""
    manifest = orchestrate.load_job_manifest(batch_dir)
    raw_by_id = orchestrate.load_result_shards(batch_dir)
    results: list[ClassifyResult | None] = []
    failed_ids: list[str] = []
    for job_id in manifest["job_ids"]:
        parsed = parse_classify_result(raw_by_id.get(job_id))
        results.append(parsed)
        if parsed is None:
            failed_ids.append(job_id)
    return results, failed_ids
```

### Graceful Batch Variants (`*_many`) — Always Propagate Config Errors
Individual transient item errors degrade to `None`, **but `LLMConfigError` / `StagedExecutionRequired` must propagate** so a keyless harness immediately learns to use `prepare_*_jobs` / `apply_*_results` instead of silently receiving `[None, None, None]`:

```python
from concurrent.futures import ThreadPoolExecutor

def classify_many(
    items: list[str],
    categories: list[str],
    concurrency: int = 8,
    client: Any = None,
) -> list[ClassifyResult | None]:
    """Batch-classify items concurrently; propagates LLMConfigError/StagedExecutionRequired."""
    if not items:
        return []

    def _safe_classify(text: str) -> ClassifyResult | None:
        try:
            return classify_item(text, categories, client=client)
        except LLMConfigError:
            raise
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = [pool.submit(_safe_classify, item) for item in items]
        return [f.result() for f in futures]
```

---

## 4. Module Implementation Details

### `core.py` Rules
1. **Deterministic only — zero LLM calls.** Pure Python transforms plus deterministic I/O (HTTP, file, SQL) are allowed; isolate external I/O clearly so pure functions stay unit-testable without network access.
2. Every external I/O helper (HTTP/socket/subprocess) **must** accept an explicit `timeout: float = 30.0` and raise descriptive exceptions on failure.
3. Return materialized `list`s (not lazy generators) so control-plane scripts can inspect `len()`, slice, and serialize cleanly.
4. Reuse shared helpers like `dedupe_by` from `.utils` instead of duplicating implementations.

### `llm.py` Rules (Omitted in `--no-llm` Core-Only SDKs)
1. All prompts live at module top as `_PROMPT_*` constants.
2. Every LLM operation shares one typed parser across `prepare_*_jobs`/`apply_*_results` and `<op>`/`<op>_many`.
3. Accept injectable `client: Any = None` (API client OR callable) and forward to `utils.call_llm`.
4. Never swallow `LLMConfigError` or `StagedExecutionRequired`.

### `orchestrate.py` Rules
1. `TaskState` round-trips cleanly through `json.dumps(dataclasses.asdict(state))` and `TaskState(**data)`.
2. `save_state` and `stage_job_shards` write to `.tmp` files and commit via `tmp_file.replace(target)` (atomic on POSIX and Windows).
3. `stage_job_shards` splits work into **disjoint** `shard_<k>.json` → `results_<k>.json` pairs so parallel subagents never overwrite each other.
4. `load_result_shards` accepts `{job_id: result}`, `[{"id": job_id, "result": ...}]`, or `{"results": [...]}` so any harness/subagent output layout works cleanly.

### `utils.py` Rules
1. Standalone module — zero imports from `core`, `llm`, or `orchestrate`.
2. `call_llm` supports `TAC_BACKEND=auto|staged|cli|api`, injectable callables (`client=fn`), headless harness CLIs (`claude -p`, `codex exec`, `gemini -p`, or `TAC_CLI_CMD`), and provider APIs (Anthropic, OpenAI Responses API + `OPENAI_BASE_URL`, Gemini `google-genai`).
3. `parse_json_robust` decodes from the **earliest valid `{` or `[`** (so `[{"a": 1}]` parses as `list`, not `dict`).
4. `retry` validates `attempts >= 1` and applies exponential backoff with jitter.

---

## 5. State Management & Disjoint Job-Shard Staging

### Multi-Turn TaskState
`save_state` writes `.tac_state/<task_id>/state.json` atomically (`tmp_file.replace(state_file)`) and appends turn summaries to `turns.jsonl`.

### Disjoint Job Shards for Parallel Subagents
When staging 60 items with `shard_size=15`, `stage_job_shards()` writes:
- `manifest.json` — `operation`, `schema`, `job_ids`, `shards: [{shard_index, input_file, output_file, job_ids, count}, ...]`
- `shard_0.json` .. `shard_3.json` — each containing 15 self-contained `{id, prompt, metadata}` jobs

The host harness spawns 4 parallel subagents (one per shard); each subagent reads its `shard_k.json` and writes ONLY its assigned `results_k.json`:

```json
{
  "results": [
    {"id": "0", "result": {"category": "positive", "confidence": 0.92, "reason": "Strong revenue growth."}}
  ]
}
```

Then Python runs `apply_classify_results(batch_dir)` to validate every item and return any missing/malformed IDs for targeted retry (`orchestrate.missing_job_ids(batch_dir)`).

---

## 6. Pluggable LLM Utility (`utils.py`)

Key invariants for `call_llm()`:
- **Backend resolution (`backend` arg → `TAC_BACKEND` env → `"auto"`):**
  - `callable(client)` → invoke directly (great for tests, MCP `sampling/createMessage`, or custom wrappers).
  - `staged` → raise `StagedExecutionRequired` immediately with instructions to use `prepare_*_jobs` / `apply_*_results`.
  - `cli` → invoke configured headless harness CLI (`TAC_CLI_CMD`, or auto-detected `claude`, `codex`, `gemini` on `PATH`) with explicit timeout and nested-session awareness.
  - `api` → require an API key/client (Anthropic, OpenAI Responses API, or Gemini `google-genai`).
  - `auto` → use API client if an API key is set, else use `TAC_CLI_CMD` if explicitly configured, else raise `StagedExecutionRequired` (never silently spawns unexpected recursive CLIs).
- **Configurable model defaults:** `model` arg → `TAC_MODEL` → provider default (`TAC_ANTHROPIC_MODEL`, `TAC_OPENAI_MODEL`, `TAC_GEMINI_MODEL`).
- **Reasoning-safe parameters:** Only send `temperature` when explicitly passed (`temperature is not None`); safely skip Anthropic `ThinkingBlock` items when extracting text.

```python
class LLMConfigError(RuntimeError):
    """Raised when LLM backend configuration is missing or invalid."""

class StagedExecutionRequired(LLMConfigError):
    """Raised in keyless harness mode to guide callers to prepare_*_jobs / apply_*_results."""
```

---

## 7. Packaging (`pyproject.toml` + `uv`)

Keep external LLM provider SDKs in **`optional-dependencies`** so agent harnesses using **Staged** or **Core-Only** mode install with **zero provider SDK dependencies**:

```toml
[build-system]
requires = ["hatchling>=1.25.0"]
build-backend = "hatchling.build"

[project]
name = "design-system-sdk"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []

[project.optional-dependencies]
pydantic = ["pydantic>=2.10.0"]
anthropic = ["anthropic>=0.49.0"]
openai = ["openai>=1.70.0"]
gemini = ["google-genai>=1.0.0"]
all = ["pydantic>=2.10.0", "anthropic>=0.49.0", "openai>=1.70.0", "google-genai>=1.0.0"]
dev = ["pytest>=8.0.0"]
```

---

## 8. Testing an SDK (Including Keyless Staged Roundtrips)

### Test Keyless Staged Execution (Zero API Keys)
```python
import json

def test_staged_classify_roundtrip(tmp_path):
    batch_dir = tmp_path / "jobs"
    manifest_path = prepare_classify_jobs(["Revenue up 20%", "Supply delay"], ["positive", "negative"], batch_dir=batch_dir)
    assert manifest_path.exists()

    # Simulate host agent or subagent solving shard_0.json -> results_0.json
    (batch_dir / "results_0.json").write_text(json.dumps({
        "results": [
            {"id": "0", "result": {"category": "positive", "confidence": 0.95, "reason": "Growth"}},
            {"id": "1", "result": {"category": "negative", "confidence": 0.88, "reason": "Delay"}},
        ]
    }))

    results, failed_ids = apply_classify_results(batch_dir)
    assert failed_ids == []
    assert [r.category for r in results] == ["positive", "negative"]
```

### Test Injectable Callable Backend (Zero Mocks Needed)
```python
def test_callable_backend():
    fake_backend = lambda prompt, **kwargs: '{"category": "positive", "confidence": 0.9, "reason": "ok"}'
    result = classify_item("Great quarter", ["positive", "negative"], client=fake_backend)
    assert result is not None and result.category == "positive"
```

### Clean Provider Client Fixture (Never Mutate `MagicMock.__module__`)
```python
from types import SimpleNamespace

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
```

### Quality Checklist
- [ ] `python3 -c "from <task_name>_sdk import core, orchestrate, utils"` succeeds with zero provider packages installed
- [ ] `python3 scripts/validate_sdk.py <path> --strict` passes all checks (including keyless `STAGED` roundtrip)
- [ ] `examples/staged_usage.py` and `examples/agentic_usage.py` run cleanly with zero API keys
- [ ] Every `_PROMPT_*` constant is shared across staged and direct functions
- [ ] Zero hardcoded API keys or unsandboxed `eval`/`exec` calls
