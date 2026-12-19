# Consumer SKILL.md Output Template

This is the template for the `SKILL.md` that ships with every generated TaC SDK.
It teaches control-plane LLMs to orchestrate the SDK via runnable few-shot examples and concise reference tables.

---

## Design Rules for the Consumer `SKILL.md`

1. **Stay under 500 lines (target ~120–250 lines / <2,000 tokens)** — concise skills keep control-plane context clean
2. **Lead with runnable examples, not prose** — show 2–3 complete orchestration patterns before the reference tables
3. **Use the real package name (`<task_name>_sdk`)** — never leave generic `sdk` or placeholder `<...>` tokens
4. **Escape pipe characters in tables (`\|`)** — required for Python union types like `ClassifyResult \| None`
5. **Show state management explicitly** — include `TaskState`, `run_task_loop`, and `resume_task_loop`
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
  orchestrate `<task_name>_sdk` primitives in Python, or run multi-turn batch workflows
  for <domain noun> tasks.
---

# <Task Name> SDK

Reusable Task-as-Code Python SDK for <concise domain description>. Generate Python scripts
that import `<task_name>_sdk` inside an isolated execution sandbox and print or persist
structured outputs.

## Patterns

### Pattern 1: Single-Turn Fetch, Dedupe & Batch LLM Processing
```python
from <task_name>_sdk import core, llm

items = core.fetch_<x>(source="...", limit=20)
items = core.dedupe_by(items, key="id")

results = llm.classify_<y>_many(
    [i["content"] for i in items],
    categories=["<category_a>", "<category_b>"],
    concurrency=8,
)
for item, result in zip(items, results):
    if result and result.confidence > 0.7:
        print(f"{item['id']}: {result.category}")
```

### Pattern 2: Chunked Fan-Out & Synthesis
```python
from <task_name>_sdk import core, llm, utils

all_items = []
for src in ["source_a", "source_b"]:
    all_items.extend(core.fetch_<x>(source=src, limit=10))
all_items = core.dedupe_by(all_items, key="id")

classified = []
for chunk in utils.batch(all_items, size=10):
    classified.extend(llm.classify_<y>_many([i["content"] for i in chunk], ["a", "b"]))

summary = llm.summarize_<z>([
    {**item, "result": r.__dict__ if r else None}
    for item, r in zip(all_items, classified)
])
print(summary)
```

### Pattern 3: Multi-Turn Agentic Loop with Atomic State
```python
from <task_name>_sdk import core, llm, orchestrate

def executor(state: orchestrate.TaskState) -> orchestrate.TaskState:
    new_items = [
        i for i in core.fetch_<x>("...", limit=10)
        if i["id"] not in state.visited
    ]
    state.visited.extend(i["id"] for i in new_items)
    processed = llm.classify_<y>_many([i["content"] for i in new_items], ["a", "b"])
    state.results.extend([
        {**item, "result": r.__dict__ if r else None}
        for item, r in zip(new_items, processed)
    ])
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

### `<task_name>_sdk.llm` — LLM-Powered Operations
| Function | Returns | Description |
|----------|---------|-------------|
| `classify_<y>(item: str, categories: list[str])` | `ClassifyResult \| None` | Classify a single item |
| `classify_<y>_many(items: list[str], categories: list[str], concurrency: int)` | `list[ClassifyResult \| None]` | Parallel batch classification |
| `summarize_<z>(items: list[dict[str, Any]])` | `str \| None` | Concise synthesis across items |

### `<task_name>_sdk.orchestrate` — Multi-Turn State
| Function | Returns | Description |
|----------|---------|-------------|
| `run_task_loop(goal: str, executor_fn, goal_met_fn, max_turns: int)` | `TaskState` | Run loop with atomic turn checkpoints |
| `save_state(state: TaskState, state_dir: Path)` | `Path` | Atomic JSON state write (`tmp.replace`) |
| `load_state(state_dir: Path, task_id: str)` | `TaskState \| None` | Reload saved task state |
| `resume_task_loop(task_id: str, executor_fn, goal_met_fn)` | `TaskState` | Resume an interrupted run |

### `<task_name>_sdk.utils` — Shared Helpers
| Function | Returns | Description |
|----------|---------|-------------|
| `call_llm(prompt: str, model: str \| None, client: Any)` | `str \| None` | Provider-agnostic LLM call (Anthropic / OpenAI Responses / Gemini) |
| `parse_json_robust(text: str \| None)` | `dict \| list \| None` | Parse JSON objects or arrays from raw LLM output |
| `retry(fn: Any, attempts: int, base_delay: float)` | `Any` | Exponential backoff with jitter |
| `batch(items: list[T], size: int)` | `Iterator[list[T]]` | Partition list into fixed-size chunks |
| `dedupe_by(items: list[dict], key: str)` | `list[dict]` | Deduplicate dicts by key |
| `flatten(list_of_lists: list[list[T]])` | `list[T]` | Flatten one level of nesting |

## State Management

Persisted atomically to `.tac_state/<task_id>/state.json` after every turn:

```python
state.results    # list[dict] — accumulated JSON-serializable output
state.visited    # list[str]  — IDs already processed
state.metadata   # dict       — domain-specific JSON-serializable extras
state.turn       # int        — current turn (0-indexed)
state.status     # str        — "running" | "completed" | "incomplete" | "failed"
```

## Setup

```bash
uv pip install -e ".[all]"   # or: pip install -r requirements.txt
export ANTHROPIC_API_KEY=... # or OPENAI_API_KEY=... / GEMINI_API_KEY=...
# Optional model override: export TAC_MODEL=...
python3 examples/simple_usage.py
```
````

---

## Checklist: Before Shipping the Consumer `SKILL.md`

- [ ] `name` frontmatter matches `<task-name>-sdk`
- [ ] `description` uses concrete domain vocabulary for accurate auto-triggering
- [ ] All code examples import the real `<task_name>_sdk` package and real function names
- [ ] Pattern 3 includes `resume_task_loop`
- [ ] All public functions appear in the tables with `|` escaped as `\|`
- [ ] Zero remaining `<...>` or `TODO` placeholders
- [ ] File stays under **500 lines** (target ~120–250 lines / <2,000 tokens)
- [ ] `validate_sdk.py <path> --strict` passes cleanly
