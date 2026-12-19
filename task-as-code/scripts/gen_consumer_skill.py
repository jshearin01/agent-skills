#!/usr/bin/env python3
"""
Generate a consumer SKILL.md from a Task as Code (TaC) SDK folder.

Introspects the SDK's Python modules to extract:
  - Package name (<task_name>_sdk or sdk) and whether llm.py exists (Full vs Core-Only)
  - Public sync & async function names, full signatures, and docstrings
  - Prompt constant names (from llm.py, if present)

Generates a consumer SKILL.md that leads with Zero-API-Key execution
(staged host/subagent shards for Full SDKs, or direct host reasoning for Core-Only SDKs).

Usage:
    python3 gen_consumer_skill.py <path-to-sdk> [--output custom-skill.md]
"""

from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass
from pathlib import Path


# ---------------------------------------------------------------------------
# Data Types
# ---------------------------------------------------------------------------

@dataclass
class FunctionInfo:
    name: str
    lineno: int
    args: list[str]
    return_type: str
    docstring: str
    first_line: str
    is_async: bool = False


@dataclass
class ModuleInfo:
    name: str
    functions: list[FunctionInfo]
    prompt_constants: list[str]


# ---------------------------------------------------------------------------
# Helpers & AST Introspection
# ---------------------------------------------------------------------------

def detect_package_name(sdk_path: Path) -> str:
    """Detect the Python package directory inside an SDK root (<task>_sdk or sdk)."""
    candidates: list[Path] = []
    for child in sorted(sdk_path.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if child.name in ("examples", "prompts", "tests", "__pycache__"):
            continue
        if (child / "__init__.py").exists():
            candidates.append(child)

    for cand in candidates:
        if cand.name.endswith("_sdk") and (cand / "core.py").exists():
            return cand.name
    for cand in candidates:
        if cand.name == "sdk":
            return cand.name
    for cand in candidates:
        if (cand / "core.py").exists() or (cand / "orchestrate.py").exists():
            return cand.name
    return candidates[0].name if candidates else "sdk"


def _escape_md_cell(text: str) -> str:
    """Escape pipe characters and newlines so Markdown tables never corrupt."""
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").strip()


def _get_annotation_str(node: ast.expr | None) -> str:
    """Convert an AST annotation node to a string representation."""
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:
        return "..."


def _get_docstring(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Extract docstring from a sync or async function node."""
    if (
        node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    ):
        return node.body[0].value.value.strip()
    return ""


def _first_line(docstring: str) -> str:
    """Return the first non-empty line of a docstring."""
    for line in docstring.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def _format_args(args_node: ast.arguments) -> list[str]:
    """Format positional-only, standard, *args, keyword-only, and **kwargs parameters."""
    formatted: list[str] = []

    def _fmt(arg: ast.arg, prefix: str = "") -> str:
        ann = _get_annotation_str(arg.annotation) if arg.annotation else ""
        return f"{prefix}{arg.arg}: {ann}" if ann else f"{prefix}{arg.arg}"

    for arg in args_node.posonlyargs:
        if arg.arg not in ("self", "cls"):
            formatted.append(_fmt(arg))
    if args_node.posonlyargs:
        formatted.append("/")

    for arg in args_node.args:
        if arg.arg not in ("self", "cls"):
            formatted.append(_fmt(arg))

    if args_node.vararg is not None:
        formatted.append(_fmt(args_node.vararg, "*"))
    elif args_node.kwonlyargs:
        formatted.append("*")

    for arg in args_node.kwonlyargs:
        formatted.append(_fmt(arg))

    if args_node.kwarg is not None:
        formatted.append(_fmt(args_node.kwarg, "**"))

    return formatted


def extract_module_info(path: Path, module_name: str) -> ModuleInfo:
    """Extract top-level public functions and prompt constants from a module."""
    if not path.exists():
        return ModuleInfo(name=module_name, functions=[], prompt_constants=[])

    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return ModuleInfo(name=module_name, functions=[], prompt_constants=[])

    functions: list[FunctionInfo] = []
    prompt_constants: list[str] = []

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.startswith("_PROMPT_"):
                    prompt_constants.append(target.id)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.target.id.startswith("_PROMPT_"):
                prompt_constants.append(node.target.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("_"):
                continue
            docstring = _get_docstring(node)
            functions.append(FunctionInfo(
                name=node.name,
                lineno=node.lineno,
                args=_format_args(node.args),
                return_type=_get_annotation_str(node.returns),
                docstring=docstring,
                first_line=_first_line(docstring),
                is_async=isinstance(node, ast.AsyncFunctionDef),
            ))

    return ModuleInfo(
        name=module_name,
        functions=functions,
        prompt_constants=prompt_constants,
    )


# ---------------------------------------------------------------------------
# SKILL.md Generator
# ---------------------------------------------------------------------------

def _pick_fn(functions: list[FunctionInfo], predicates: list[str]) -> FunctionInfo | None:
    """Select the first function matching any prefix/substring predicate."""
    for pred in predicates:
        for fn in functions:
            if fn.name.startswith(pred) or pred in fn.name:
                return fn
    return functions[0] if functions else None


def _build_function_table(module: ModuleInfo) -> str:
    """Build a valid Markdown table of functions with escaped pipe characters."""
    if not module.functions:
        return "_No public functions found — implement this module._"

    rows: list[str] = []
    for fn in module.functions:
        args_str = ", ".join(fn.args[:3])
        if len(fn.args) > 3:
            args_str += ", ..."
        prefix = "async " if fn.is_async else ""
        sig = _escape_md_cell(f"{prefix}{fn.name}({args_str})")
        ret = _escape_md_cell(fn.return_type or "Any")
        desc = _escape_md_cell(
            fn.first_line[:70] + ("..." if len(fn.first_line) > 70 else "")
        )
        rows.append(f"| `{sig}` | `{ret}` | {desc} |")

    header = "| Function | Returns | Description |"
    separator = "|----------|---------|-------------|"
    return "\n".join([header, separator] + rows)


def generate_skill_md(sdk_path: Path) -> str:
    """Generate a consumer SKILL.md by introspecting the SDK modules."""
    resolved = sdk_path.resolve()
    pkg = detect_package_name(resolved)
    has_llm = (resolved / pkg / "llm.py").exists()

    raw_dir_name = resolved.name
    sdk_name = raw_dir_name[:-4] if raw_dir_name.endswith("-sdk") else raw_dir_name
    sdk_name = sdk_name.strip("-_") or pkg.removesuffix("_sdk").replace("_", "-")
    title = sdk_name.replace("-", " ").title()
    domain_phrase = sdk_name.replace("-", " ")

    modules = {
        mod: extract_module_info(resolved / pkg / f"{mod}.py", mod)
        for mod in (["core", "llm", "orchestrate", "utils"] if has_llm else ["core", "orchestrate", "utils"])
    }

    core_table = _build_function_table(modules["core"])
    orch_table = _build_function_table(modules["orchestrate"])
    utils_table = _build_function_table(modules["utils"])

    fetch_fn = _pick_fn(modules["core"].functions, ["fetch_", "load_", "read_"])
    filter_fn = _pick_fn(modules["core"].functions, ["filter_", "score_", "rank_"])
    fetch_name = fetch_fn.name if fetch_fn else "fetch_items"
    filter_name = filter_fn.name if filter_fn else "filter_items"

    has_pyproject = (resolved / "pyproject.toml").exists()
    install_keyless = "uv pip install -e ." if has_pyproject else "pip install -r requirements.txt"
    install_all = 'uv pip install -e ".[all]"' if has_pyproject else "pip install -r requirements.txt"

    if not has_llm:
        return f"""\
---
name: {sdk_name}-sdk
description: >
  Use the Core-Only {sdk_name} SDK (`{pkg}`) to programmatically execute {domain_phrase}
  tasks in Python with zero external LLM API keys. Trigger when the user wants to fetch,
  filter, score, or orchestrate {domain_phrase} workflows using `{pkg}.core.*` and
  `{pkg}.orchestrate.*` while the host agent handles reasoning and synthesis directly.
---

# {title} SDK (Core-Only / Zero API Keys)

Reusable deterministic Task-as-Code Python SDK (`{pkg}`) for {domain_phrase} tasks.
No external LLM API keys are required: run short Python scripts to fetch, filter, dedupe,
and score large inputs deterministically, then synthesize the compact stdout directly.

## Patterns

### Pattern 1: Single-Turn Fetch, Dedupe & Deterministic Ranking
```python
from {pkg} import core, utils

items = core.{fetch_name}(source="your_source", limit=50)
items = utils.dedupe_by(items, key="id")
filtered = core.{filter_name}(items, {{"status": "active"}})

for item in filtered[:20]:
    print(f"{{item['id']}}: {{item}}")
```

### Pattern 2: Multi-Turn Agentic Loop with Atomic State
```python
from {pkg} import core, orchestrate

def executor(state: orchestrate.TaskState) -> orchestrate.TaskState:
    new_items = [
        i for i in core.{fetch_name}(source="...", limit=10)
        if i["id"] not in state.visited
    ]
    state.visited.extend(i["id"] for i in new_items)
    state.results.extend(new_items)
    return state

final = orchestrate.run_task_loop(
    goal="collect and distill 50 items",
    executor_fn=executor,
    goal_met_fn=lambda s: len(s.results) >= 50,
    max_turns=10,
)
print(f"Done: {{len(final.results)}} results in {{final.turn}} turns (task_id={{final.task_id}})")
# Resume if interrupted: orchestrate.resume_task_loop(final.task_id, executor, lambda s: len(s.results) >= 50)
```

## Available Primitives

### `{pkg}.core` — Deterministic Operations
{core_table}

### `{pkg}.orchestrate` — Multi-Turn State
{orch_table}

### `{pkg}.utils` — Shared Helpers
{utils_table}

## State Management

State is persisted atomically to `.tac_state/<task_id>/state.json` after every turn.

```python
state.results    # list[dict] — accumulated JSON-serializable output
state.visited    # list[str]  — processed IDs to skip on future turns
state.metadata   # dict       — arbitrary JSON-serializable extras
state.turn       # int        — current turn number (0-indexed)
state.task_id    # str        — pass to resume_task_loop(state.task_id, ...)
state.status     # str        — "running" | "completed" | "incomplete" | "failed"
```

## Setup

```bash
# Zero external LLM API keys required:
{install_keyless}
python3 examples/simple_usage.py
```
"""

    llm_table = _build_function_table(modules["llm"])
    prep_fn = _pick_fn(modules["llm"].functions, ["prepare_"])
    apply_fn = _pick_fn(modules["llm"].functions, ["apply_"])
    batch_llm_fn = _pick_fn(modules["llm"].functions, ["_many"])

    prep_name = prep_fn.name if prep_fn else "prepare_classify_jobs"
    apply_name = apply_fn.name if apply_fn else "apply_classify_results"
    llm_batch_name = batch_llm_fn.name if batch_llm_fn else "classify_many"

    return f"""\
---
name: {sdk_name}-sdk
description: >
  Use the {sdk_name} SDK (`{pkg}`) to programmatically execute {domain_phrase} tasks —
  keyless inside agent harnesses (Claude Code, Antigravity, Codex, Cursor) via staged
  host/subagent shards, or via CLI/API backends. Trigger when the user wants to orchestrate
  {domain_phrase} operations at scale, call `{pkg}.core.*` / `{pkg}.llm.*`, or run
  multi-turn batch workflows with atomic state persistence.
---

# {title} SDK

Reusable Task-as-Code Python SDK (`{pkg}`) for {domain_phrase} tasks. Works with **zero
external LLM API keys** inside agent harnesses (via staged host/subagent shards) as well
as optional Headless CLI (`TAC_BACKEND=cli`) and Direct API (`TAC_BACKEND=api`) modes.

## Patterns

### Pattern 1: Zero-API-Key Mode (Host Agent / Parallel Subagents — Default)
Use this inside Claude Code, Antigravity, Codex, Cursor, or Gemini CLI without setting any
provider API key:

```python
# Step 1 (Python): Fetch, dedupe, and stage chunked prompt+schema shards
from pathlib import Path
from {pkg} import core, llm, utils

items = utils.dedupe_by(core.{fetch_name}(source="your_source", limit=50), key="id")
batch_dir = Path(".tac_state/jobs/run1")
manifest = llm.{prep_name}(
    [i["content"] for i in items],
    categories=["category_a", "category_b"],
    batch_dir=batch_dir,
    shard_size=15,
    item_ids=[i["id"] for i in items],
)
print(f"Staged manifest: {{manifest}}")
```

```text
Step 2 (Agent Harness — Zero API Key):
- Small batch (1 shard): Read .tac_state/jobs/run1/shard_0.json and write results_0.json
  with {{"results": [{{"id": "<job_id>", "result": <object matching schema>}}, ...]}}.
- Large batch (N shards): Spawn parallel subagents, assigning each subagent one disjoint
  shard_<k>.json -> results_<k>.json pair.
```

```python
# Step 3 (Python): Validate shard outputs into typed objects & inspect any missing IDs
from pathlib import Path
from {pkg} import llm

results, missing_ids = llm.{apply_name}(Path(".tac_state/jobs/run1"))
print(f"Validated {{len(results) - len(missing_ids)}}/{{len(results)}} items (missing={{missing_ids}})")
```

### Pattern 2: Direct API or Headless CLI Mode (`TAC_BACKEND=api` or `cli`)
Use in CI/production with an API key, locally with `TAC_BACKEND=cli`, or with an injectable
callable `client=fn`:

```python
from {pkg} import core, llm, utils

items = utils.dedupe_by(core.{fetch_name}(source="your_source", limit=20), key="id")
results = llm.{llm_batch_name}(
    [item["content"] for item in items],
    categories=["category_a", "category_b"],
    concurrency=8,
)
for item, result in zip(items, results):
    if result:
        print(f"{{item['id']}}: {{result}}")
```

### Pattern 3: Multi-Turn Agentic Loop with Atomic State
```python
from {pkg} import core, orchestrate

def executor(state: orchestrate.TaskState) -> orchestrate.TaskState:
    new_items = [
        i for i in core.{fetch_name}(source="...", limit=10)
        if i["id"] not in state.visited
    ]
    state.visited.extend(i["id"] for i in new_items)
    state.results.extend(new_items)
    return state

final = orchestrate.run_task_loop(
    goal="collect and process 50 items",
    executor_fn=executor,
    goal_met_fn=lambda s: len(s.results) >= 50,
    max_turns=10,
)
print(f"Done: {{len(final.results)}} results in {{final.turn}} turns (task_id={{final.task_id}})")
# Resume if interrupted: orchestrate.resume_task_loop(final.task_id, executor, lambda s: len(s.results) >= 50)
```

## Available Primitives

### `{pkg}.core` — Deterministic Operations
{core_table}

### `{pkg}.llm` — Intelligence Operations (Staged Keyless + Direct/CLI)
{llm_table}

### `{pkg}.orchestrate` — Multi-Turn State & Job Staging
{orch_table}

### `{pkg}.utils` — Shared Helpers
{utils_table}

## State & Shard Management

- Multi-turn state: `.tac_state/<task_id>/state.json` (`results`, `visited`, `metadata`, `turn`, `task_id`, `status`)
- Keyless staged batches: `.tac_state/jobs/<batch>/manifest.json` + disjoint `shard_<k>.json` / `results_<k>.json`

## Setup

```bash
# 1) Zero-API-Key Mode (default in agent harnesses — zero provider installs required):
{install_keyless}
python3 examples/staged_usage.py

# 2) Optional Headless CLI Mode (uses local claude / codex / gemini CLI):
export TAC_BACKEND=cli

# 3) Optional Direct Provider API Mode (production / CI):
{install_all}
export ANTHROPIC_API_KEY=<key>   # or OPENAI_API_KEY=<key> / GEMINI_API_KEY=<key>
```
"""


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Introspect a Task as Code (TaC) SDK and generate a consumer SKILL.md."
    )
    parser.add_argument("sdk_path", help="Path to the SDK root directory")
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output file path (default: <sdk_path>/SKILL.md)",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args(sys.argv[1:])
    sdk_path = Path(args.sdk_path).resolve()

    if not sdk_path.exists():
        print(f"Error: {sdk_path} does not exist.", file=sys.stderr)
        sys.exit(1)

    print(f"Introspecting SDK at: {sdk_path}")
    skill_md = generate_skill_md(sdk_path)

    out = Path(args.output).resolve() if args.output else (sdk_path / "SKILL.md")
    out.write_text(skill_md, encoding="utf-8")

    print(f"✓ Generated consumer SKILL.md: {out}")
    print("\nReview and customize the generated file:")
    print("  1. Refine the 'description' frontmatter with domain-specific trigger terms")
    print("  2. Verify Pattern 1-3 arguments match your custom domain functions")
    print(f"  3. Run: python3 scripts/validate_sdk.py {sdk_path} --strict")
