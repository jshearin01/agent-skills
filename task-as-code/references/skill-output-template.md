# Consumer SKILL.md Output Template

This is the template for the `SKILL.md` that ships with every generated TaC SDK.
It teaches control-plane agent harnesses (**Claude Code, Antigravity, Codex, Cursor, Gemini CLI**) and API-backed runners to orchestrate the SDK — leading with **Zero-API-Key execution**.

---

## Design Rules for the Consumer `SKILL.md`

1. **Stay under 500 lines (target ~130–260 lines / <2,000 tokens)** — concise skills keep control-plane context clean
2. **Lead with Zero-API-Key runnable patterns** — show staged host/subagent execution first (or pure `core` orchestration for `--no-llm` SDKs) before Direct API / CLI patterns
3. **Use the real package name (`<task_name>_sdk`)** — never leave generic `sdk` or placeholder `<...>` tokens
4. **Escape pipe characters in tables (`\|`)** — required for Python union types like `ClassifyResult \| None`
5. **Show state & shard management explicitly** — include `TaskState`, `resume_task_loop`, and disjoint `.tac_state/jobs/` shards
6. **Specific triggering `description`** — include concrete domain nouns and verbs in YAML frontmatter

---

## Template

Copy this template (or generate it via `python3 scripts/gen_consumer_skill.py <task-name>-sdk/`) and replace all `<...>` placeholders with real domain names and functions:

````markdown
---
name: <task-name>-sdk
description: >
  Use the <task-name> SDK (`<task_name>_sdk`) to programmatically <task goal in plain language>.
  Trigger when the user wants to <use case 1>, <use case 2>, or <use case 3>,
  orchestrate `<task_name>_sdk` primitives in Python (keyless via host agent/subagents or
  via API/CLI), or run multi-turn batch workflows for <domain noun> tasks.
---

# <Task Name> SDK

Reusable Task-as-Code Python SDK (`<task_name>_sdk`) for <concise domain description>.
Generate short Python scripts inside an isolated sandbox to filter, transform, and validate
data deterministically — working with **zero external LLM API keys** inside agent harnesses
(Claude Code, Antigravity, Codex, Cursor, Gemini CLI) or with direct API/CLI backends.

## Patterns

### Pattern 1: Zero-API-Key Mode (Host Agent / Parallel Subagents — Default)
Use this whenever no external LLM API key is configured. Python handles heavy data I/O and
validation; the host agent or parallel subagents solve disjoint shard files:

```python
# Step 1 (Python): Fetch, filter, dedupe, and stage chunked prompt+schema shards
from pathlib import Path
from <task_name>_sdk import core, llm

items = core.dedupe_by(core.fetch_<x>(source="...", limit=50), key="id")
batch_dir = Path(".tac_state/jobs/run1")
manifest = llm.prepare_<y>_jobs(
    [i["content"] for i in items],
    categories=["<category_a>", "<category_b>"],
    batch_dir=batch_dir,
    shard_size=15,
    item_ids=[i["id"] for i in items],
)
print(f"Staged manifest: {manifest}")
```

```text
Step 2 (Agent Harness — Zero API Key):
- Small batch (1 shard): Read .tac_state/jobs/run1/shard_0.json and write results_0.json
  matching the embedded JSON schema: {"results": [{"id": "...", "result": {...}}, ...]}.
- Large batch (N shards): Spawn parallel subagents (e.g., invoke_subagent / Task / parallel
  workers), giving each subagent one disjoint shard_k.json -> results_k.json pair.
```

```python
# Step 3 (Python): Validate all shards into typed objects & continue deterministic scoring
from pathlib import Path
from <task_name>_sdk import llm

results, missing_ids = llm.apply_<y>_results(Path(".tac_state/jobs/run1"))
print(f"Validated {len(results) - len(missing_ids)}/{len(results)} items (missing: {missing_ids})")
```

### Pattern 2: Direct API or Headless CLI Mode (`TAC_BACKEND=api` or `cli`)
Use when running in CI/production with an API key, locally with `TAC_BACKEND=cli`
(`claude -p` / `codex exec` / `gemini -p`), or with a custom callable `client=fn`:

```python
from <task_name>_sdk import core, llm

items = core.dedupe_by(core.fetch_<x>(source="...", limit=20), key="id")
results = llm.classify_<y>_many(
    [i["content"] for i in items],
    categories=["<category_a>", "<category_b>"],
    concurrency=8,
)
for item, result in zip(items, results):
    if result and result.confidence > 0.7:
        print(f"{item['id']}: {result.category}")
```

### Pattern 3: Multi-Turn Agentic Loop with Atomic State
```python
from <task_name>_sdk import core, orchestrate

def executor(state: orchestrate.TaskState) -> orchestrate.TaskState:
    new_items = [
        i for i in core.fetch_<x>("...", limit=10)
        if i["id"] not in state.visited
    ]
    state.visited.extend(i["id"] for i in new_items)
    state.results.extend(new_items)
    return state

final = orchestrate.run_task_loop(
    goal="<describe goal>",
    executor_fn=executor,
    goal_met_fn=lambda s: len(s.results) >= 50,
    max_turns=5,
)
print(f"Done: {len(final.results)} results in {final.turn} turns (task_id={final.task_id})")
# Resume if interrupted: orchestrate.resume_task_loop(final.task_id, executor, goal_met_fn)
```

## Available Primitives

### `<task_name>_sdk.core` — Deterministic Operations
| Function | Returns | Description |
|----------|---------|-------------|
| `fetch_<x>(source: str, limit: int)` | `list[dict[str, Any]]` | Fetch domain records with explicit timeout |
| `filter_<x>(items: list[dict[str, Any]], criteria: dict[str, Any])` | `list[dict[str, Any]]` | Filter records by field criteria |
| `dedupe_by(items: list[dict[str, Any]], key: str)` | `list[dict[str, Any]]` | Remove duplicates keeping first occurrence |

### `<task_name>_sdk.llm` — Intelligence Operations (Staged Keyless + Direct/CLI)
| Function | Returns | Description |
|----------|---------|-------------|
| `prepare_<y>_jobs(items: list[str], categories: list[str], ...)` | `Path` | Stage disjoint prompt+schema shards for host/subagents |
| `apply_<y>_results(batch_dir: Path)` | `tuple[list[ClassifyResult \| None], list[str]]` | Validate shard JSON outputs into typed results + missing IDs |
| `classify_<y>(item: str, categories: list[str])` | `ClassifyResult \| None` | Classify a single item via API, CLI, or callable backend |
| `classify_<y>_many(items: list[str], categories: list[str], concurrency: int)` | `list[ClassifyResult \| None]` | Parallel batch classification |
| `summarize_<z>(items: list[dict[str, Any]])` | `str \| None` | Concise synthesis across items |

### `<task_name>_sdk.orchestrate` — Multi-Turn State & Job Staging
| Function | Returns | Description |
|----------|---------|-------------|
| `run_task_loop(goal: str, executor_fn, goal_met_fn, max_turns: int)` | `TaskState` | Run loop with atomic turn checkpoints |
| `save_state(state: TaskState, state_dir: Path)` | `Path` | Atomic JSON state write (`tmp.replace`) |
| `load_state(state_dir: Path, task_id: str)` | `TaskState \| None` | Reload saved task state |
| `resume_task_loop(task_id: str, executor_fn, goal_met_fn)` | `TaskState` | Resume an interrupted run |
| `stage_job_shards(jobs: list[JobItem], operation: str, ...)` | `Path` | Write manifest + disjoint shard files for parallel subagents |
| `load_result_shards(batch_dir: Path)` | `dict[str, Any]` | Merge all completed `results_<k>.json` shard outputs |
| `missing_job_ids(batch_dir: Path)` | `list[str]` | List expected job IDs missing or null in results |

### `<task_name>_sdk.utils` — Shared Helpers
| Function | Returns | Description |
|----------|---------|-------------|
| `call_llm(prompt: str, model: str \| None, client: Any, ...)` | `str \| None` | Pluggable LLM call (`staged` / `cli` / `api` / callable) |
| `parse_json_robust(text: str \| None)` | `dict \| list \| None` | Parse JSON objects or arrays from raw output |
| `retry(fn: Any, attempts: int, base_delay: float)` | `Any` | Exponential backoff with jitter |
| `batch(items: list[T], size: int)` | `Iterator[list[T]]` | Partition list into fixed-size chunks |
| `dedupe_by(items: list[dict], key: str)` | `list[dict]` | Deduplicate dicts by key |
| `flatten(list_of_lists: list[list[T]])` | `list[T]` | Flatten one level of nesting |

## Execution Setup

```bash
# Zero-API-Key Mode (Claude Code, Antigravity, Codex, Cursor — zero provider installs required):
uv pip install -e .          # or run directly from repo root
python3 examples/staged_usage.py

# Optional Headless CLI Mode (uses local claude / codex / gemini CLI auth):
export TAC_BACKEND=cli       # optional: export TAC_CLI_CMD="claude -p"

# Optional Direct Provider API Mode (production / CI):
uv pip install -e ".[all]"
export ANTHROPIC_API_KEY=... # or OPENAI_API_KEY=... / GEMINI_API_KEY=...
```
````

---

## Checklist: Before Shipping the Consumer `SKILL.md`

- [ ] `name` frontmatter matches `<task-name>-sdk`
- [ ] `description` uses concrete domain vocabulary for accurate auto-triggering
- [ ] Leads with **Zero-API-Key** execution (Pattern 1 staged host/subagents, or pure `core` for `--no-llm`)
- [ ] All code examples import the real `<task_name>_sdk` package and real function names
- [ ] All public functions appear in the tables with `|` escaped as `\|`
- [ ] Zero remaining `<...>` or `TODO` placeholders
- [ ] File stays under **500 lines** (target ~130–260 lines / <2,000 tokens)
- [ ] `validate_sdk.py <path> --strict` passes cleanly
