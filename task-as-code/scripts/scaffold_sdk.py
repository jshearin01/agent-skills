#!/usr/bin/env python3
"""
Scaffold a Task as Code (TaC) SDK folder structure.

Usage:
    python3 scaffold_sdk.py <task-name> [output-dir] [--package <pkg_name>] [--no-llm]

Examples:
    python3 scaffold_sdk.py design-system
    python3 scaffold_sdk.py web-research ./my-sdks/
    python3 scaffold_sdk.py csv-analytics ./my-sdks/ --no-llm
    python3 scaffold_sdk.py code-review /tmp/ --package code_review_sdk

Creates:
    <task-name>-sdk/
    ├── SKILL.md                  (placeholder — generate with gen_consumer_skill.py)
    ├── pyproject.toml            (modern packaging for uv / pip; provider SDKs optional)
    ├── requirements.txt          (optional direct dependency pins)
    ├── <task_name>_sdk/          (non-colliding Python package namespace)
    │   ├── __init__.py
    │   ├── core.py               (deterministic primitives)
    │   ├── llm.py                (staged keyless + direct/CLI ops; omitted with --no-llm)
    │   ├── orchestrate.py        (TaskState + atomic persistence + disjoint job-shard staging)
    │   └── utils.py              (pluggable call_llm, parse_json_robust, retry, batch, dedupe_by)
    ├── examples/
    │   ├── simple_usage.py
    │   ├── staged_usage.py       (zero-API-key staged host/subagent example; omitted with --no-llm)
    │   └── agentic_usage.py
    └── prompts/
        └── system.md
"""

from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _normalize_task_name(raw_name: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", raw_name.strip().lower().replace("_", "-")).strip("-")
    if not slug:
        raise ValueError(f"Invalid task name: {raw_name!r}")
    return slug


def _default_package_name(task_name: str) -> str:
    pkg = task_name.replace("-", "_")
    if not pkg.endswith("_sdk"):
        pkg = f"{pkg}_sdk"
    if pkg[0].isdigit():
        pkg = f"tac_{pkg}"
    return pkg


def scaffold(
    task_name: str,
    output_dir: Path | None = None,
    package_name: str | None = None,
    include_llm: bool = True,
) -> Path:
    """Create the SDK folder structure for a given task name.

    Args:
        task_name: Kebab-case task name (e.g., "design-system").
        output_dir: Parent directory for the SDK folder (default: cwd).
        package_name: Optional Python package name (default: "<task_name>_sdk").
        include_llm: If False (--no-llm), scaffold a Core-Only SDK without llm.py.

    Returns:
        Path to the created SDK directory.
    """
    slug = _normalize_task_name(task_name)
    pkg = package_name or _default_package_name(slug)
    if not pkg.isidentifier():
        raise ValueError(f"Package name {pkg!r} is not a valid Python identifier.")

    if output_dir is None:
        output_dir = Path.cwd()

    sdk_dir = output_dir / f"{slug}-sdk"
    if sdk_dir.exists():
        print(f"Error: {sdk_dir} already exists.", file=sys.stderr)
        sys.exit(1)

    sdk_dir.mkdir(parents=True)
    (sdk_dir / pkg).mkdir()
    (sdk_dir / "examples").mkdir()
    (sdk_dir / "prompts").mkdir()

    files: dict[Path, str] = {
        sdk_dir / "SKILL.md": _skill_md_placeholder(slug),
        sdk_dir / "pyproject.toml": _pyproject_toml(slug, pkg, include_llm=include_llm),
        sdk_dir / "requirements.txt": _requirements(include_llm=include_llm),
        sdk_dir / pkg / "__init__.py": _init_py(slug, pkg, include_llm=include_llm),
        sdk_dir / pkg / "core.py": _core_py(slug),
        sdk_dir / pkg / "orchestrate.py": _orchestrate_py(slug),
        sdk_dir / pkg / "utils.py": _utils_py(),
        sdk_dir / "examples" / "simple_usage.py": _simple_usage(slug, pkg, include_llm=include_llm),
        sdk_dir / "examples" / "agentic_usage.py": _agentic_usage(slug, pkg),
        sdk_dir / "prompts" / "system.md": _system_md(slug, pkg, include_llm=include_llm),
    }
    if include_llm:
        files[sdk_dir / pkg / "llm.py"] = _llm_py(slug)
        files[sdk_dir / "examples" / "staged_usage.py"] = _staged_usage(slug, pkg)

    for path, content in files.items():
        path.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")

    return sdk_dir


# ---------------------------------------------------------------------------
# File content generators
# ---------------------------------------------------------------------------

def _skill_md_placeholder(name: str) -> str:
    return f"""\
        ---
        name: {name}-sdk
        description: TODO — Replace with a description of what this SDK does and when to use it.
        ---

        # {_title(name)} SDK

        > **TODO:** Generate this file after implementing the SDK modules:
        > `python3 scripts/gen_consumer_skill.py {name}-sdk/`
        """


def _pyproject_toml(name: str, pkg: str, include_llm: bool = True) -> str:
    if not include_llm:
        return f"""\
            [build-system]
            requires = ["hatchling>=1.25.0"]
            build-backend = "hatchling.build"

            [project]
            name = "{name}-sdk"
            version = "0.1.0"
            description = "{_title(name)} Core-Only Task-as-Code Python SDK"
            requires-python = ">=3.10"
            dependencies = []

            [project.optional-dependencies]
            dev = ["pytest>=8.0.0"]

            [tool.hatch.build.targets.wheel]
            packages = ["{pkg}"]
            """
    return f"""\
        [build-system]
        requires = ["hatchling>=1.25.0"]
        build-backend = "hatchling.build"

        [project]
        name = "{name}-sdk"
        version = "0.1.0"
        description = "{_title(name)} Task-as-Code Python SDK"
        requires-python = ">=3.10"
        # Keep core dependencies minimal so agent harnesses run Staged keyless mode with zero installs
        dependencies = []

        [project.optional-dependencies]
        pydantic = ["pydantic>=2.10.0"]
        anthropic = ["anthropic>=0.49.0"]
        openai = ["openai>=1.70.0"]
        gemini = ["google-genai>=1.0.0"]
        all = [
            "pydantic>=2.10.0",
            "anthropic>=0.49.0",
            "openai>=1.70.0",
            "google-genai>=1.0.0",
        ]
        dev = ["pytest>=8.0.0"]

        [tool.hatch.build.targets.wheel]
        packages = ["{pkg}"]
        """


def _requirements(include_llm: bool = True) -> str:
    if not include_llm:
        return """\
            # Core-Only TaC SDK — zero external LLM dependencies required.
            # Add domain-specific deterministic dependencies below as needed:
            # httpx>=0.28.0
            """
    return """\
        # Zero external dependencies required for Keyless Staged Mode (host agent / subagents)
        # or Headless CLI Mode (TAC_BACKEND=cli).
        #
        # Uncomment provider SDKs only if using Direct API Mode (TAC_BACKEND=api):
        # pydantic>=2.10.0
        # anthropic>=0.49.0
        # openai>=1.70.0         # OpenAI Responses API or OpenAI-compatible OPENAI_BASE_URL
        # google-genai>=1.0.0    # Google Gemini
        #
        # Add domain-specific dependencies below:
        # httpx>=0.28.0
        """


def _init_py(name: str, pkg: str, include_llm: bool = True) -> str:
    if not include_llm:
        return f'''\
            """
            {_title(name)} SDK — Core-Only Task as Code (TaC) package.

            Usage:
                from {pkg} import core, orchestrate, utils

            See SKILL.md for orchestration patterns and examples.
            """

            from . import core, orchestrate, utils

            __all__ = ["core", "orchestrate", "utils"]
            __version__ = "0.1.0"
            '''
    return f'''\
        """
        {_title(name)} SDK — Task as Code (TaC) package.

        Usage:
            from {pkg} import core, llm, orchestrate, utils

        See SKILL.md for zero-API-key staged patterns and direct API/CLI examples.
        """

        from . import core, llm, orchestrate, utils

        __all__ = ["core", "llm", "orchestrate", "utils"]
        __version__ = "0.1.0"
        '''


def _core_py(name: str) -> str:
    return f'''\
        """
        {_title(name)} SDK — Atomic deterministic primitives.

        Rules:
          - Deterministic operations only (zero LLM calls)
          - Every function: full type hints + docstring with Args/Returns/Example
          - External I/O functions must accept an explicit `timeout` parameter
          - Raise descriptive exceptions, never silently fail

        TODO: Replace placeholder functions with domain-specific primitives
        following the naming convention: verb_noun(params) -> typed_result
        """

        from __future__ import annotations

        from typing import Any

        from .utils import dedupe_by

        __all__ = ["fetch_items", "filter_items", "dedupe_by", "score_items"]


        def fetch_items(
            source: str,
            limit: int = 10,
            filters: dict[str, str] | None = None,
            timeout: float = 30.0,
        ) -> list[dict[str, Any]]:
            """Fetch items from source with optional filtering.

            Args:
                source: URL or identifier for the data source.
                limit: Maximum number of items to return.
                filters: Optional key-value filters to apply.
                timeout: Network/I/O timeout in seconds.

            Returns:
                List of item dicts with at minimum {{"id", "content"}} keys.

            Example:
                items = fetch_items("https://api.example.com/data", limit=20)
            """
            raise NotImplementedError("Implement domain-specific fetch logic here")


        def filter_items(
            items: list[dict[str, Any]],
            criteria: dict[str, Any],
        ) -> list[dict[str, Any]]:
            """Filter items by exact field match criteria.

            Args:
                items: List of item dicts to filter.
                criteria: Dict of field: value pairs; items must match all criteria.

            Returns:
                Filtered list of items.

            Example:
                active = filter_items(items, {{"status": "active"}})
            """
            return [
                item for item in items
                if all(item.get(k) == v for k, v in criteria.items())
            ]


        def score_items(
            items: list[dict[str, Any]],
            score_field: str = "score",
            reverse: bool = True,
        ) -> list[dict[str, Any]]:
            """Sort items by a numeric score field.

            Args:
                items: List of item dicts with a numeric score field.
                score_field: Name of the field containing the score.
                reverse: If True, highest scores first (default True).

            Returns:
                Items sorted by score.

            Example:
                ranked = score_items(items, score_field="relevance_score")
            """
            return sorted(items, key=lambda x: x.get(score_field, 0), reverse=reverse)
        '''


def _llm_py(name: str) -> str:
    return f'''\
        """
        {_title(name)} SDK — Intelligence operations (keyless staged + direct/CLI).

        Supports two seamless execution paths sharing identical prompts & parsers:
          1. Keyless Staged Mode (default inside agent harnesses — zero API keys):
             prepare_classify_jobs(...) -> host agent or parallel subagents solve shards
             -> apply_classify_results(...)
          2. Direct / CLI / Custom Callable Mode:
             classify_item(..., client=...) / classify_many(..., client=...)

        Rules:
          - Each LLM operation owns ONE _PROMPT_* constant at module level
          - Prompts are templates with {{variable}} placeholders, never f-strings in bodies
          - Share one parser (parse_*_result) across staged and direct modes
          - Propagate LLMConfigError / StagedExecutionRequired loudly in *_many()

        TODO: Replace placeholder functions with domain-specific intelligence operations.
        """

        from __future__ import annotations

        from concurrent.futures import ThreadPoolExecutor
        from dataclasses import dataclass
        import json
        from pathlib import Path
        from typing import Any

        from . import orchestrate
        from .utils import LLMConfigError, call_llm, parse_json_robust


        # ---------------------------------------------------------------------------
        # Prompts & Schemas — ONE _PROMPT_* constant per operation, at module level
        # ---------------------------------------------------------------------------

        _PROMPT_CLASSIFY = """\\
        Classify the item into exactly one of these categories: {{categories}}.
        Return JSON only (no markdown): {{{{"category": "<choice>", "confidence": <0.0-1.0>, "reason": "<one sentence>"}}}}
        Return {{{{"category": "unknown", "confidence": 0.0, "reason": "cannot classify"}}}} if unsure.
        Item: {{item}}"""

        _CLASSIFY_SCHEMA: dict[str, Any] = {{
            "type": "object",
            "properties": {{
                "category": {{"type": "string"}},
                "confidence": {{"type": "number", "minimum": 0.0, "maximum": 1.0}},
                "reason": {{"type": "string"}},
            }},
            "required": ["category", "confidence", "reason"],
            "additionalProperties": False,
        }}


        _PROMPT_SUMMARIZE = """\\
        Summarize the following items into a single concise paragraph (2-4 sentences).
        Focus on patterns, key findings, and actionable insights.
        Items (JSON): {{items_json}}"""


        # ---------------------------------------------------------------------------
        # Result Types & Shared Parsers
        # ---------------------------------------------------------------------------

        @dataclass
        class ClassifyResult:
            category: str
            confidence: float
            reason: str


        def parse_classify_result(raw: Any) -> ClassifyResult | None:
            """Parse raw LLM text or dict into a typed ClassifyResult.

            Args:
                raw: Raw JSON string or pre-parsed dict from API, CLI, or staged shard.

            Returns:
                ClassifyResult on valid payload, None otherwise.
            """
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


        # ---------------------------------------------------------------------------
        # Keyless Staged Entry Points (Host Agent / Parallel Subagents)
        # ---------------------------------------------------------------------------

        def prepare_classify_jobs(
            items: list[str],
            categories: list[str],
            batch_dir: Path = Path(".tac_state/jobs/classify"),
            shard_size: int = 15,
            item_ids: list[str] | None = None,
        ) -> Path:
            """Stage classification jobs into disjoint shard files for keyless execution.

            Args:
                items: List of texts to classify.
                categories: Valid category labels.
                batch_dir: Directory where manifest.json and shard_<k>.json are written.
                shard_size: Maximum number of items per shard file.
                item_ids: Optional stable IDs aligned 1:1 with items.

            Returns:
                Path to the staged manifest.json file.
            """
            if item_ids is not None and len(item_ids) != len(items):
                raise ValueError("item_ids must match the length of items")
            ids = item_ids or [str(i) for i in range(len(items))]
            jobs = [
                orchestrate.JobItem(
                    id=job_id,
                    prompt=_PROMPT_CLASSIFY.format(
                        categories=", ".join(categories),
                        item=text,
                    ),
                    metadata={{"index": idx}},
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
            """Load and validate staged classification shard outputs into typed results.

            Args:
                batch_dir: Directory containing manifest.json and results_<k>.json files.

            Returns:
                Tuple of (results aligned 1:1 with manifest job_ids, missing_or_invalid_ids).
            """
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


        # ---------------------------------------------------------------------------
        # Direct / CLI / Custom Callable Entry Points
        # ---------------------------------------------------------------------------

        def classify_item(
            item: str,
            categories: list[str],
            client: Any = None,
        ) -> ClassifyResult | None:
            """Classify an item into one of the provided categories.

            Args:
                item: Text content to classify.
                categories: List of valid category labels.
                client: Optional API client or callable backend (uses TAC_BACKEND if None).

            Returns:
                ClassifyResult with category, confidence, reason. None on parse/runtime failure.

            Example:
                result = classify_item("Revenue grew 20%", ["positive", "negative", "neutral"])
            """
            prompt = _PROMPT_CLASSIFY.format(
                categories=", ".join(categories),
                item=item,
            )
            raw = call_llm(prompt, client=client)
            if raw is None:
                return None
            return parse_classify_result(raw)


        def classify_many(
            items: list[str],
            categories: list[str],
            concurrency: int = 8,
            client: Any = None,
        ) -> list[ClassifyResult | None]:
            """Batch-classify items concurrently; propagates LLMConfigError/StagedExecutionRequired.

            Args:
                items: List of texts to classify.
                categories: List of valid category labels.
                concurrency: Number of parallel LLM calls.
                client: Optional API client or callable backend (uses TAC_BACKEND if None).

            Returns:
                List of ClassifyResult (or None for failed items), preserving input order.

            Example:
                results = classify_many(texts, ["positive", "negative"])
            """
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


        def summarize_items(
            items: list[dict[str, Any]],
            client: Any = None,
        ) -> str | None:
            """Summarize a list of items into a concise paragraph.

            Args:
                items: List of item dicts to summarize.
                client: Optional API client or callable backend (uses TAC_BACKEND if None).

            Returns:
                Summary string, or None on failure.

            Example:
                summary = summarize_items(results[:20])
            """
            prompt = _PROMPT_SUMMARIZE.format(
                items_json=json.dumps(items[:50], ensure_ascii=False),
            )
            return call_llm(prompt, client=client)
        '''


def _orchestrate_py(name: str) -> str:
    return f'''\
        """
        {_title(name)} SDK — Agentic orchestration & keyless job-shard staging layer.

        Provides:
          - TaskState, atomic save_state/load_state, run_task_loop, resume_task_loop
          - Disjoint job-shard staging (JobItem, stage_job_shards, load_job_manifest,
            load_result_shards, missing_job_ids) so host agents and parallel subagents
            can solve LLM steps with zero external API keys and zero write contention.
        """

        from __future__ import annotations

        import dataclasses
        import json
        import uuid
        from dataclasses import dataclass, field
        from datetime import datetime, timezone
        from pathlib import Path
        from typing import Any, Callable


        DOMAIN_NAME = "{name}"


        def _utcnow() -> str:
            return datetime.now(timezone.utc).isoformat()


        def _atomic_write_json(path: Path, payload: Any) -> Path:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = path.with_suffix(path.suffix + ".tmp")
            tmp_file.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp_file.replace(path)
            return path


        # ---------------------------------------------------------------------------
        # Multi-Turn TaskState
        # ---------------------------------------------------------------------------

        @dataclass
        class TaskState:
            """Serializable state for a multi-turn TaC task."""
            task_id: str
            goal: str
            domain: str = DOMAIN_NAME
            turn: int = 0
            status: str = "running"
            results: list[dict] = field(default_factory=list)
            visited: list[str] = field(default_factory=list)
            metadata: dict = field(default_factory=dict)
            created_at: str = field(default_factory=_utcnow)
            updated_at: str = field(default_factory=_utcnow)


        def save_state(state: TaskState, state_dir: Path) -> Path:
            """Persist TaskState to filesystem atomically across POSIX and Windows.

            Args:
                state: TaskState to persist.
                state_dir: Root directory for state storage.

            Returns:
                Path to the saved state.json file.
            """
            state_file = state_dir / state.task_id / "state.json"
            return _atomic_write_json(state_file, dataclasses.asdict(state))


        def load_state(state_dir: Path, task_id: str) -> TaskState | None:
            """Load TaskState from filesystem.

            Args:
                state_dir: Root directory for state storage.
                task_id: ID of the task to load.

            Returns:
                TaskState if found and valid, None otherwise.
            """
            state_file = state_dir / task_id / "state.json"
            if not state_file.exists():
                return None
            try:
                data = json.loads(state_file.read_text(encoding="utf-8"))
                return TaskState(**data)
            except Exception as e:
                print(f"[load_state] Failed to load {{state_file}}: {{e}}")
                return None


        def _log_turn(state: TaskState, state_dir: Path) -> None:
            """Append a structured turn entry to the task log."""
            log_file = state_dir / state.task_id / "turns.jsonl"
            log_file.parent.mkdir(parents=True, exist_ok=True)
            with log_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps({{
                    "turn": state.turn,
                    "status": state.status,
                    "result_count": len(state.results),
                    "visited_count": len(state.visited),
                    "timestamp": state.updated_at,
                }}) + "\\n")


        def run_task_loop(
            goal: str,
            executor_fn: Callable[[TaskState], TaskState],
            goal_met_fn: Callable[[TaskState], bool],
            max_turns: int = 10,
            state_dir: Path = Path(".tac_state"),
        ) -> TaskState:
            """Run an agentic task loop until the goal is met or max_turns is reached.

            Args:
                goal: Natural language description of what to achieve.
                executor_fn: Callable(TaskState) -> TaskState executed each turn.
                goal_met_fn: Callable(TaskState) -> bool returning True when done.
                max_turns: Maximum number of turns before stopping with "incomplete".
                state_dir: Root directory for persisting task state.

            Returns:
                Final TaskState with status "completed" or "incomplete".
            """
            state = TaskState(task_id=str(uuid.uuid4()), goal=goal)

            while state.turn < max_turns and not goal_met_fn(state):
                state = executor_fn(state)
                state.turn += 1
                state.updated_at = _utcnow()
                save_state(state, state_dir)
                _log_turn(state, state_dir)

            state.status = "completed" if goal_met_fn(state) else "incomplete"
            state.updated_at = _utcnow()
            save_state(state, state_dir)
            return state


        def resume_task_loop(
            task_id: str,
            executor_fn: Callable[[TaskState], TaskState],
            goal_met_fn: Callable[[TaskState], bool],
            max_additional_turns: int = 5,
            state_dir: Path = Path(".tac_state"),
        ) -> TaskState:
            """Resume an interrupted task loop from saved state.

            Args:
                task_id: ID of the task to resume.
                executor_fn: Same executor function used in the original run.
                goal_met_fn: Same goal predicate used in the original run.
                max_additional_turns: Number of additional turns to allow.
                state_dir: Directory containing saved state.

            Returns:
                Updated TaskState after resuming.
            """
            state = load_state(state_dir, task_id)
            if state is None:
                raise ValueError(
                    f"No saved state found for task_id={{task_id!r}} in {{state_dir}}"
                )

            state.status = "running"
            max_turn = state.turn + max_additional_turns

            while state.turn < max_turn and not goal_met_fn(state):
                state = executor_fn(state)
                state.turn += 1
                state.updated_at = _utcnow()
                save_state(state, state_dir)
                _log_turn(state, state_dir)

            state.status = "completed" if goal_met_fn(state) else "incomplete"
            state.updated_at = _utcnow()
            save_state(state, state_dir)
            return state


        # ---------------------------------------------------------------------------
        # Keyless Disjoint Job-Shard Staging (Host Agent / Parallel Subagents)
        # ---------------------------------------------------------------------------

        @dataclass
        class JobItem:
            """One unit of staged intelligence work for a host agent or subagent."""
            id: str
            prompt: str
            metadata: dict[str, Any] = field(default_factory=dict)


        def stage_job_shards(
            jobs: list[JobItem],
            operation: str,
            schema: dict[str, Any],
            batch_dir: Path,
            shard_size: int = 15,
            system: str | None = None,
        ) -> Path:
            """Write a manifest and disjoint shard_<k>.json files for keyless execution.

            Each shard pairs an input file (`shard_<k>.json`) with a dedicated output file
            (`results_<k>.json`) so parallel subagents can write without lock contention.

            Args:
                jobs: Ordered list of JobItem objects to stage.
                operation: Name of the SDK operation (e.g., "classify_item").
                schema: JSON Schema each job result must satisfy.
                batch_dir: Output directory for manifest.json and shard files.
                shard_size: Maximum number of jobs per shard (must be >= 1).
                system: Optional system instruction shared across all jobs.

            Returns:
                Path to the written manifest.json file.
            """
            if shard_size < 1:
                raise ValueError(f"shard_size must be >= 1, got {{shard_size}}")

            batch_dir = Path(batch_dir)
            batch_dir.mkdir(parents=True, exist_ok=True)

            shards_meta: list[dict[str, Any]] = []
            for shard_idx, start in enumerate(range(0, len(jobs), shard_size)):
                chunk = jobs[start:start + shard_size]
                input_name = f"shard_{{shard_idx}}.json"
                output_name = f"results_{{shard_idx}}.json"
                shard_payload = {{
                    "shard_index": shard_idx,
                    "operation": operation,
                    "system": system,
                    "schema": schema,
                    "output_file": output_name,
                    "output_format": '{{"results": [{{"id": "<job_id>", "result": <object matching schema>}}]}}',
                    "jobs": [dataclasses.asdict(j) for j in chunk],
                }}
                _atomic_write_json(batch_dir / input_name, shard_payload)
                shards_meta.append({{
                    "shard_index": shard_idx,
                    "input_file": input_name,
                    "output_file": output_name,
                    "job_ids": [j.id for j in chunk],
                    "count": len(chunk),
                }})

            manifest = {{
                "domain": DOMAIN_NAME,
                "operation": operation,
                "system": system,
                "schema": schema,
                "total_jobs": len(jobs),
                "shard_size": shard_size,
                "shard_count": len(shards_meta),
                "job_ids": [j.id for j in jobs],
                "shards": shards_meta,
                "created_at": _utcnow(),
            }}
            return _atomic_write_json(batch_dir / "manifest.json", manifest)


        def load_job_manifest(batch_dir: Path) -> dict[str, Any]:
            """Load and return manifest.json from a staged job batch directory.

            Args:
                batch_dir: Directory previously created by stage_job_shards().

            Returns:
                Parsed manifest dict.
            """
            manifest_path = Path(batch_dir) / "manifest.json"
            if not manifest_path.exists():
                raise FileNotFoundError(f"No job manifest found at {{manifest_path}}")
            return json.loads(manifest_path.read_text(encoding="utf-8"))


        def load_result_shards(batch_dir: Path) -> dict[str, Any]:
            """Merge all completed results_<k>.json shard files into a job_id -> result map.

            Accepts any of three common agent output shapes per shard file:
              - {{"results": [{{"id": "...", "result": ...}}, ...]}}
              - [{{"id": "...", "result": ...}}, ...]
              - {{"<job_id>": <result>, ...}}

            Args:
                batch_dir: Directory containing manifest.json and results_<k>.json files.

            Returns:
                Dict mapping job_id -> raw result object.
            """
            batch_dir = Path(batch_dir)
            manifest = load_job_manifest(batch_dir)
            merged: dict[str, Any] = {{}}

            for shard in manifest.get("shards", []):
                out_path = batch_dir / shard["output_file"]
                if not out_path.exists():
                    continue
                payload = json.loads(out_path.read_text(encoding="utf-8"))
                entries: list[Any] | None = None
                if isinstance(payload, dict) and isinstance(payload.get("results"), list):
                    entries = payload["results"]
                elif isinstance(payload, list):
                    entries = payload
                elif isinstance(payload, dict):
                    for k, v in payload.items():
                        merged[str(k)] = v

                if entries is not None:
                    for entry in entries:
                        if isinstance(entry, dict) and "id" in entry:
                            merged[str(entry["id"])] = entry.get("result")

            return merged


        def missing_job_ids(batch_dir: Path) -> list[str]:
            """Return expected manifest job IDs that are missing or null in result shards.

            Args:
                batch_dir: Directory containing manifest.json and results_<k>.json files.

            Returns:
                Ordered list of missing or null job IDs.
            """
            manifest = load_job_manifest(batch_dir)
            results = load_result_shards(batch_dir)
            return [
                job_id for job_id in manifest.get("job_ids", [])
                if job_id not in results or results[job_id] is None
            ]
        '''


def _utils_py() -> str:
    return '''\
        """
        Task as Code (TaC) — Shared utilities.

        Provides:
          - Pluggable call_llm supporting:
              * Injectable callables (tests, MCP sampling/createMessage, custom wrappers)
              * Keyless staged mode guidance (StagedExecutionRequired)
              * Optional headless harness CLI adapter (TAC_BACKEND=cli: claude / codex / gemini)
              * Direct provider APIs (Anthropic Messages, OpenAI Responses API + OPENAI_BASE_URL, Gemini)
          - Robust JSON parsing (objects and arrays), retry, batch, dedupe_by, flatten.

        All utilities are standalone (zero dependencies on other SDK modules).
        """

        from __future__ import annotations

        import inspect
        import json
        import os
        import random
        import shlex
        import shutil
        import subprocess
        import sys
        import time
        from typing import Any, Iterator, TypeVar

        T = TypeVar("T")


        # ---------------------------------------------------------------------------
        # LLM Configuration (configurable via environment variables)
        # ---------------------------------------------------------------------------

        DEFAULT_MODEL_ANTHROPIC = os.environ.get("TAC_ANTHROPIC_MODEL", "claude-sonnet-4-6")
        DEFAULT_MODEL_OPENAI = os.environ.get("TAC_OPENAI_MODEL", "gpt-5-mini")
        DEFAULT_MODEL_GEMINI = os.environ.get("TAC_GEMINI_MODEL", "gemini-2.5-flash")
        DEFAULT_CLI_TIMEOUT = float(os.environ.get("TAC_CLI_TIMEOUT", "120"))


        class LLMConfigError(RuntimeError):
            """Raised when LLM backend configuration is missing or unsupported."""


        class StagedExecutionRequired(LLMConfigError):
            """Raised when running keyless so agent harnesses use prepare_*_jobs / apply_*_results."""


        def _extract_anthropic_text(resp: Any) -> str | None:
            """Extract text blocks from an Anthropic response, skipping ThinkingBlock items."""
            parts: list[str] = []
            for block in getattr(resp, "content", []) or []:
                block_type = getattr(block, "type", None)
                if block_type == "text" or (block_type is None and hasattr(block, "text")):
                    text = getattr(block, "text", None)
                    if isinstance(text, str):
                        parts.append(text)
            return "\\n".join(parts) if parts else None


        def _invoke_callable_backend(
            fn: Any,
            prompt: str,
            model: str | None,
            system: str | None,
            max_tokens: int,
            temperature: float | None,
        ) -> str | None:
            """Invoke an injectable callable client (test stub, MCP sampling callback, etc.)."""
            sig = inspect.signature(fn)
            params = sig.parameters
            accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
            optional_args = {
                "model": model,
                "system": system,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            call_kwargs = {
                k: v for k, v in optional_args.items()
                if accepts_kwargs or k in params
            }
            result = fn(prompt, **call_kwargs)
            return result if result is None or isinstance(result, str) else str(result)


        def _resolve_cli_command(model: str | None) -> list[str]:
            """Resolve a headless harness CLI command for TAC_BACKEND=cli."""
            custom = os.environ.get("TAC_CLI_CMD")
            if custom:
                return shlex.split(custom)

            if shutil.which("claude"):
                cmd = ["claude", "-p"]
                if model:
                    cmd.extend(["--model", model])
                return cmd
            if shutil.which("codex"):
                cmd = ["codex", "exec", "-"]
                if model:
                    cmd.extend(["-m", model])
                return cmd
            if shutil.which("gemini"):
                cmd = ["gemini", "-p", ""]
                if model:
                    cmd.extend(["-m", model])
                return cmd

            raise LLMConfigError(
                "TAC_BACKEND=cli requested, but no supported CLI (claude, codex, gemini) "
                "was found on PATH and TAC_CLI_CMD is unset."
            )


        def _call_harness_cli(
            prompt: str,
            model: str | None = None,
            system: str | None = None,
            timeout: float = DEFAULT_CLI_TIMEOUT,
        ) -> str | None:
            """Invoke a local authenticated harness CLI without needing a separate API key."""
            cmd = _resolve_cli_command(model)
            full_prompt = f"{system}\\n\\n{prompt}" if system else prompt
            env = dict(os.environ)
            # Clear common nested-session guard vars only when explicitly opting into CLI mode
            env.pop("CLAUDECODE", None)

            proc = subprocess.run(
                cmd,
                input=full_prompt,
                text=True,
                capture_output=True,
                timeout=timeout,
                env=env,
                check=False,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout).strip()
                raise RuntimeError(f"CLI backend {cmd[0]!r} failed (exit {proc.returncode}): {err[:300]}")
            out = proc.stdout.strip()
            return out or None


        def _has_api_credentials() -> bool:
            return any(
                os.environ.get(var)
                for var in (
                    "ANTHROPIC_API_KEY",
                    "OPENAI_API_KEY",
                    "OPENAI_BASE_URL",
                    "GEMINI_API_KEY",
                    "GOOGLE_API_KEY",
                )
            )


        def call_llm(
            prompt: str,
            model: str | None = None,
            client: Any = None,
            max_tokens: int = 1024,
            temperature: float | None = None,
            system: str | None = None,
            backend: str | None = None,
        ) -> str | None:
            """Call an LLM using a pluggable backend (callable, staged, cli, or direct api).

            Backend resolution (`backend` arg -> `TAC_BACKEND` env -> "auto"):
              - If `client` is callable -> invoked directly (test stub / MCP sampling / wrapper)
              - "staged" -> raises StagedExecutionRequired (use prepare_*_jobs / apply_*_results)
              - "cli"    -> invokes local harness CLI (TAC_CLI_CMD or claude / codex / gemini)
              - "api"    -> requires provider SDK client / API key
              - "auto"   -> uses API key if set, else TAC_CLI_CMD if set, else raises
                            StagedExecutionRequired so agent harnesses run keyless staged mode

            Args:
                prompt: User message content.
                model: Model identifier override (falls back to TAC_MODEL env var).
                client: Pre-initialized provider client OR callable backend.
                max_tokens: Maximum output tokens in the response.
                temperature: Optional sampling temperature (omit for reasoning models).
                system: Optional system / developer instruction prompt.
                backend: Optional backend override ("auto" | "staged" | "cli" | "api").

            Returns:
                Response text string, or None on transient runtime failure.

            Raises:
                StagedExecutionRequired: When running keyless in staged/auto mode.
                LLMConfigError: If backend configuration or client type is invalid.
            """
            resolved_model = model or os.environ.get("TAC_MODEL")

            if client is not None and callable(client):
                try:
                    return _invoke_callable_backend(
                        client,
                        prompt=prompt,
                        model=resolved_model,
                        system=system,
                        max_tokens=max_tokens,
                        temperature=temperature,
                    )
                except LLMConfigError:
                    raise
                except Exception as e:
                    print(f"[call_llm] Callable backend error: {e}", file=sys.stderr)
                    return None

            resolved_backend = (backend or os.environ.get("TAC_BACKEND", "auto")).strip().lower()
            if resolved_backend not in ("auto", "staged", "cli", "api"):
                raise LLMConfigError(
                    f"Unsupported TAC_BACKEND={resolved_backend!r}. Expected auto, staged, cli, or api."
                )

            if client is None:
                if resolved_backend == "staged":
                    raise StagedExecutionRequired(
                        "TAC_BACKEND=staged is active. Use llm.prepare_*_jobs() -> host agent "
                        "or parallel subagents -> llm.apply_*_results() for zero-API-key execution."
                    )
                if resolved_backend == "cli":
                    try:
                        return _call_harness_cli(prompt, model=resolved_model, system=system)
                    except LLMConfigError:
                        raise
                    except Exception as e:
                        print(f"[call_llm] CLI backend error: {e}", file=sys.stderr)
                        return None
                if resolved_backend == "auto" and not _has_api_credentials():
                    if os.environ.get("TAC_CLI_CMD"):
                        try:
                            return _call_harness_cli(prompt, model=resolved_model, system=system)
                        except LLMConfigError:
                            raise
                        except Exception as e:
                            print(f"[call_llm] CLI backend error: {e}", file=sys.stderr)
                            return None
                    raise StagedExecutionRequired(
                        "No LLM API key configured. Inside an agent harness (Claude Code, "
                        "Antigravity, Codex, Cursor), use keyless staged mode: "
                        "llm.prepare_*_jobs() -> host agent/subagents -> llm.apply_*_results(), "
                        "pass a callable client=fn, set TAC_BACKEND=cli, or set an API key."
                    )
                client = _get_default_client()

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
            """Auto-detect and return a direct provider API client from environment variables."""
            if os.environ.get("ANTHROPIC_API_KEY"):
                try:
                    import anthropic
                    return anthropic.Anthropic()
                except ImportError as exc:
                    raise LLMConfigError(
                        "ANTHROPIC_API_KEY is set but 'anthropic' is not installed. "
                        "Run: pip install anthropic"
                    ) from exc

            if os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_BASE_URL"):
                try:
                    import openai
                    base_url = os.environ.get("OPENAI_BASE_URL")
                    return openai.OpenAI(base_url=base_url) if base_url else openai.OpenAI()
                except ImportError as exc:
                    raise LLMConfigError(
                        "OPENAI_API_KEY/OPENAI_BASE_URL is set but 'openai' is not installed. "
                        "Run: pip install openai"
                    ) from exc

            if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
                try:
                    from google import genai
                    return genai.Client()
                except ImportError as exc:
                    raise LLMConfigError(
                        "GEMINI_API_KEY is set but 'google-genai' is not installed. "
                        "Run: pip install google-genai"
                    ) from exc

            raise LLMConfigError(
                "No LLM API key found. Set ANTHROPIC_API_KEY, OPENAI_API_KEY "
                "(or OPENAI_BASE_URL), or GEMINI_API_KEY — or use keyless staged mode."
            )


        # ---------------------------------------------------------------------------
        # JSON Parsing
        # ---------------------------------------------------------------------------

        def parse_json_robust(text: str | None) -> dict | list | None:
            """Parse JSON object or array from LLM output robustly.

            Attempts in order:
              1. Direct json.loads()
              2. Strip ```json or ``` fences
              3. Decode starting from the earliest valid '{' or '[' in text so arrays
                 of objects (e.g. '[{"a": 1}]') parse as list, not dict.

            Args:
                text: Raw LLM output string.

            Returns:
                Parsed Python dict or list, or None if all attempts fail.
            """
            if not text:
                return None

            try:
                parsed = json.loads(text)
                if isinstance(parsed, (dict, list)):
                    return parsed
            except json.JSONDecodeError:
                pass

            stripped = text.strip()
            for fence in ("```json", "```"):
                if stripped.startswith(fence):
                    inner = stripped[len(fence):]
                    if inner.endswith("```"):
                        inner = inner[:-3]
                    try:
                        parsed = json.loads(inner.strip())
                        if isinstance(parsed, (dict, list)):
                            return parsed
                    except json.JSONDecodeError:
                        pass

            decoder = json.JSONDecoder()
            candidates = [idx for idx, ch in enumerate(text) if ch in ("{", "[")]
            for idx in candidates:
                try:
                    parsed, _ = decoder.raw_decode(text, idx)
                    if isinstance(parsed, (dict, list)):
                        return parsed
                except json.JSONDecodeError:
                    continue

            return None


        # ---------------------------------------------------------------------------
        # Retry
        # ---------------------------------------------------------------------------

        def retry(fn: Any, attempts: int = 3, base_delay: float = 1.0) -> Any:
            """Retry a zero-argument callable with exponential backoff and jitter.

            Args:
                fn: Zero-argument callable to retry.
                attempts: Maximum number of attempts (must be >= 1).
                base_delay: Base delay in seconds; doubles each attempt with jitter.

            Returns:
                Return value of fn() on success.

            Raises:
                ValueError: If attempts < 1.
                Exception: Last raised exception if all attempts fail.
            """
            if attempts < 1:
                raise ValueError(f"attempts must be >= 1, got {attempts}")

            last_exc: Exception | None = None
            for attempt in range(attempts):
                try:
                    return fn()
                except Exception as exc:
                    last_exc = exc
                    if attempt < attempts - 1:
                        delay = base_delay * (2 ** attempt) + random.uniform(0, base_delay)
                        time.sleep(delay)
            assert last_exc is not None
            raise last_exc


        # ---------------------------------------------------------------------------
        # Collection Utilities
        # ---------------------------------------------------------------------------

        def batch(items: list[T], size: int) -> Iterator[list[T]]:
            """Yield successive non-overlapping batches of `size` from items.

            Args:
                items: List to partition into batches.
                size: Maximum items per batch (must be >= 1).

            Yields:
                Lists of at most `size` items.
            """
            if size < 1:
                raise ValueError(f"size must be >= 1, got {size}")
            for i in range(0, len(items), size):
                yield items[i:i + size]


        def dedupe_by(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
            """Deduplicate a list of dicts by a field key, keeping first occurrence.

            Args:
                items: List of dicts to deduplicate.
                key: Field to use as the deduplication key.

            Returns:
                List with duplicate-key items removed.
            """
            seen: set[Any] = set()
            result: list[dict[str, Any]] = []
            for item in items:
                val = item.get(key)
                if val not in seen:
                    seen.add(val)
                    result.append(item)
            return result


        def flatten(list_of_lists: list[list[T]]) -> list[T]:
            """Flatten exactly one level of list nesting.

            Args:
                list_of_lists: A list whose elements are lists.

            Returns:
                Single flat list combining all inner items.
            """
            return [item for sublist in list_of_lists for item in sublist]
        '''


def _simple_usage(name: str, pkg: str, include_llm: bool = True) -> str:
    title = _title(name)
    if not include_llm:
        return f'''\
            """
            {title} SDK — Simple Core-Only usage example (zero external LLM API keys).

            Run: python3 examples/simple_usage.py
            """

            from __future__ import annotations

            import sys
            from pathlib import Path

            sys.path.insert(0, str(Path(__file__).parent.parent))

            from {pkg} import core


            def main() -> None:
                print("=== {title} SDK — Core-Only Usage ===\\n")

                items = [
                    {{"id": "1", "content": "Revenue increased 20%", "status": "active", "score": 0.92}},
                    {{"id": "1", "content": "Duplicate record", "status": "active", "score": 0.92}},
                    {{"id": "2", "content": "Supply delay reported", "status": "active", "score": 0.65}},
                    {{"id": "3", "content": "Archived notice", "status": "archived", "score": 0.10}},
                ]

                deduped = core.dedupe_by(items, key="id")
                active = core.filter_items(deduped, {{"status": "active"}})
                ranked = core.score_items(active, score_field="score")

                for item in ranked:
                    print(f"  [{{item['score']:.2f}}] {{item['id']}}: {{item['content']}}")

                print("\\n✓ Core-Only usage complete (host agent synthesizes directly from stdout)")


            if __name__ == "__main__":
                main()
            '''
    return f'''\
        """
        {title} SDK — Simple stateless usage example (Direct API or Headless CLI mode).

        For Zero-API-Key execution inside an agent harness, see examples/staged_usage.py.
        Run:
            TAC_BACKEND=cli python3 examples/simple_usage.py
            # or: ANTHROPIC_API_KEY=<key> python3 examples/simple_usage.py
        """

        from __future__ import annotations

        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).parent.parent))

        from {pkg} import core, llm


        def main() -> None:
            print("=== {title} SDK — Simple Usage ===\\n")

            print("Step 1: Fetching items...")
            items = [
                {{"id": "1", "content": "This quarter revenue increased significantly"}},
                {{"id": "2", "content": "Product launch was delayed due to supply chain"}},
                {{"id": "3", "content": "Customer satisfaction scores hit record high"}},
            ]
            print(f"  Fetched {{len(items)}} items")

            print("\\nStep 2: Deduplicating items...")
            items = core.dedupe_by(items, key="id")
            print(f"  {{len(items)}} items after deduplication")

            print("\\nStep 3: Classifying items with LLM...")
            results = llm.classify_many(
                [item["content"] for item in items],
                categories=["positive", "negative", "neutral"],
                concurrency=4,
            )

            print("\\nStep 4: Results:")
            for item, result in zip(items, results):
                if result:
                    print(f"  [{{result.category:8s}}] {{result.confidence:.2f}} — {{item['content'][:50]}}")
                else:
                    print(f"  [FAILED  ]       — {{item['id']}}")

            print("\\n✓ Simple usage complete")


        if __name__ == "__main__":
            main()
        '''


def _staged_usage(name: str, pkg: str) -> str:
    title = _title(name)
    return f'''\
        """
        {title} SDK — Zero-API-Key staged execution example (Host Agent / Parallel Subagents).

        Demonstrates the full prepare -> solve shards -> apply loop with ZERO API keys.
        Run: python3 examples/staged_usage.py
        """

        from __future__ import annotations

        import json
        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).parent.parent))

        from {pkg} import core, llm, orchestrate


        def main() -> None:
            print("=== {title} SDK — Zero-API-Key Staged Usage ===\\n")

            items = core.dedupe_by([
                {{"id": "item-1", "content": "Quarterly revenue increased 24% YoY"}},
                {{"id": "item-2", "content": "Major supplier shipment delayed by 3 weeks"}},
                {{"id": "item-3", "content": "Routine compliance check completed on time"}},
            ], key="id")

            batch_dir = Path(".tac_state/jobs/example_classify")

            # Step 1 (Python): Stage disjoint shards for host agent or parallel subagents
            manifest_path = llm.prepare_classify_jobs(
                [i["content"] for i in items],
                categories=["positive", "negative", "neutral"],
                batch_dir=batch_dir,
                shard_size=2,
                item_ids=[i["id"] for i in items],
            )
            manifest = orchestrate.load_job_manifest(batch_dir)
            print(f"Step 1: Staged {{manifest['total_jobs']}} jobs across {{manifest['shard_count']}} shard(s)")
            print(f"  Manifest: {{manifest_path}}")

            # Step 2 (Simulated Host Agent / Parallel Subagents — zero external API key):
            # In a real harness (Claude Code, Antigravity, Codex, Cursor), the agent or
            # parallel subagents read shard_<k>.json and write results_<k>.json.
            sample_answers = {{
                "item-1": {{"category": "positive", "confidence": 0.96, "reason": "Strong YoY revenue growth."}},
                "item-2": {{"category": "negative", "confidence": 0.91, "reason": "Supply chain delay."}},
                "item-3": {{"category": "neutral", "confidence": 0.88, "reason": "Routine operational update."}},
            }}
            for shard in manifest["shards"]:
                shard_results = [
                    {{"id": jid, "result": sample_answers[jid]}}
                    for jid in shard["job_ids"]
                ]
                (batch_dir / shard["output_file"]).write_text(
                    json.dumps({{"results": shard_results}}, indent=2),
                    encoding="utf-8",
                )
            print("Step 2: Completed disjoint shard result files (results_0.json, ...)")

            # Step 3 (Python): Validate all shard outputs into typed ClassifyResult objects
            results, failed_ids = llm.apply_classify_results(batch_dir)
            print(f"Step 3: Validated {{len(results) - len(failed_ids)}}/{{len(results)}} items (failed={{failed_ids}})\\n")
            for item, res in zip(items, results):
                if res:
                    print(f"  [{{res.category:8s}}] {{res.confidence:.2f}} — {{item['id']}}: {{res.reason}}")

            print("\\n✓ Zero-API-key staged usage complete")


        if __name__ == "__main__":
            main()
        '''


def _agentic_usage(name: str, pkg: str) -> str:
    title = _title(name)
    return f'''\
        """
        {title} SDK — Multi-turn agentic usage example.

        Demonstrates multi-turn orchestration with atomic state persistence and resume.
        Run: python3 examples/agentic_usage.py
        """

        from __future__ import annotations

        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).parent.parent))

        from {pkg} import orchestrate


        GOAL = "Collect 5 example items across multiple turns"


        def executor(state: orchestrate.TaskState) -> orchestrate.TaskState:
            """Execute one turn of the agentic loop."""
            print(f"  Turn {{state.turn}}: collecting items...")

            batch_size = 2
            start = state.turn * batch_size
            new_items = [
                {{"id": str(start + i), "content": f"Item {{start + i}}", "turn": state.turn}}
                for i in range(batch_size)
                if str(start + i) not in state.visited
            ]

            state.visited.extend(item["id"] for item in new_items)
            state.results.extend(new_items)

            print(f"    Added {{len(new_items)}} items (total: {{len(state.results)}})")
            return state


        def goal_met(state: orchestrate.TaskState) -> bool:
            """Return True when we have enough results."""
            return len(state.results) >= 5


        def main() -> None:
            print("=== {title} SDK — Agentic Usage ===\\n")

            print(f"Goal: {{GOAL}}")
            print("Starting task loop...\\n")

            final = orchestrate.run_task_loop(
                goal=GOAL,
                executor_fn=executor,
                goal_met_fn=goal_met,
                max_turns=5,
            )

            print(f"\\n✓ Task {{final.status}} in {{final.turn}} turn(s)")
            print(f"  Results: {{len(final.results)}} items")
            print(f"  Task ID: {{final.task_id}}")
            print(f"  State saved to: .tac_state/{{final.task_id}}/")

            print("\\nTo resume this task if interrupted, call:")
            print("  orchestrate.resume_task_loop(")
            print(f"      task_id={{final.task_id!r}},")
            print("      executor_fn=executor,")
            print("      goal_met_fn=goal_met,")
            print("  )")


        if __name__ == "__main__":
            main()
        '''


def _system_md(name: str, pkg: str, include_llm: bool = True) -> str:
    title = _title(name)
    if not include_llm:
        return f"""\
            # {title} SDK — Control-Plane System Prompt (Core-Only / Zero API Keys)

            You are an AI agent with access to the `{pkg}` deterministic Python library for
            {name.replace('-', ' ')} tasks. No external LLM API keys are needed: use Python
            for heavy data fetching, filtering, scoring, and state persistence, and perform
            all reasoning and synthesis directly in your own context.

            ## Available Modules

            - `{pkg}.core` — Deterministic atomic operations (fetch, filter, dedupe, score)
            - `{pkg}.orchestrate` — Multi-turn state management (`TaskState`, `run_task_loop`, `resume_task_loop`)
            - `{pkg}.utils` — Collection & retry helpers (`parse_json_robust`, `retry`, `batch`, `dedupe_by`, `flatten`)

            ## Available Functions

            ### `{pkg}.core`
            <!-- TODO: Update with domain-specific functions after implementing core.py -->
            - `fetch_items(source, limit, filters, timeout)` -> `list[dict[str, Any]]`
            - `filter_items(items, criteria)` -> `list[dict[str, Any]]`
            - `dedupe_by(items, key)` -> `list[dict[str, Any]]`
            - `score_items(items, score_field, reverse)` -> `list[dict[str, Any]]`

            ### `{pkg}.orchestrate`
            - `run_task_loop(goal, executor_fn, goal_met_fn, max_turns, state_dir)` -> `TaskState`
            - `save_state(state, state_dir)` -> `Path`
            - `load_state(state_dir, task_id)` -> `TaskState | None`
            - `resume_task_loop(task_id, executor_fn, goal_met_fn, max_additional_turns, state_dir)` -> `TaskState`
            """
    return f"""\
        # {title} SDK — Control-Plane System Prompt

        You are an AI agent with access to the `{pkg}` Python library providing
        composable primitives for {name.replace('-', ' ')} tasks.

        ## How to Use This SDK (Zero-API-Key First)

        1. **Keyless Staged Mode (Default in Agent Harnesses):** Run Python `core.*` to
           fetch/filter/dedupe data, call `llm.prepare_*_jobs(...)` to write disjoint
           `.tac_state/jobs/<batch>/shard_<k>.json` files, solve shards inline (small batch)
           or via parallel subagents (large batch) into `results_<k>.json`, then call
           `llm.apply_*_results(...)` to validate into typed objects.
        2. **Direct / CLI Mode:** If `TAC_BACKEND=cli` or a provider API key is configured,
           you may call `llm.classify_many(...)` / `llm.summarize_items(...)` directly.

        ## Available Modules

        - `{pkg}.core` — Deterministic atomic operations (fetch, filter, dedupe, score)
        - `{pkg}.llm` — Staged keyless (`prepare_*_jobs` / `apply_*_results`) + direct/CLI ops
        - `{pkg}.orchestrate` — `TaskState`, atomic persistence, and disjoint job-shard staging
        - `{pkg}.utils` — Pluggable `call_llm` (`staged`/`cli`/`api`/callable), `parse_json_robust`, `retry`, `batch`, `dedupe_by`

        ## Available Functions

        ### `{pkg}.core`
        <!-- TODO: Update with domain-specific functions after implementing core.py -->
        - `fetch_items(source, limit, filters, timeout)` -> `list[dict[str, Any]]`
        - `filter_items(items, criteria)` -> `list[dict[str, Any]]`
        - `dedupe_by(items, key)` -> `list[dict[str, Any]]`
        - `score_items(items, score_field, reverse)` -> `list[dict[str, Any]]`

        ### `{pkg}.llm`
        <!-- TODO: Update with domain-specific functions after implementing llm.py -->
        - `prepare_classify_jobs(items, categories, batch_dir, shard_size, item_ids)` -> `Path`
        - `apply_classify_results(batch_dir)` -> `tuple[list[ClassifyResult | None], list[str]]`
        - `classify_item(item, categories, client)` -> `ClassifyResult | None`
        - `classify_many(items, categories, concurrency, client)` -> `list[ClassifyResult | None]`
        - `summarize_items(items, client)` -> `str | None`

        ### `{pkg}.orchestrate`
        - `run_task_loop(goal, executor_fn, goal_met_fn, max_turns, state_dir)` -> `TaskState`
        - `save_state(state, state_dir)` -> `Path`
        - `load_state(state_dir, task_id)` -> `TaskState | None`
        - `resume_task_loop(task_id, executor_fn, goal_met_fn, max_additional_turns, state_dir)` -> `TaskState`
        - `stage_job_shards(jobs, operation, schema, batch_dir, shard_size, system)` -> `Path`
        - `load_result_shards(batch_dir)` -> `dict[str, Any]`
        - `missing_job_ids(batch_dir)` -> `list[str]`

        ## Pattern: Keyless Staged (Host Agent / Parallel Subagents)
        ```python
        from pathlib import Path
        from {pkg} import core, llm

        items = core.dedupe_by(core.fetch_items(source="...", limit=30), key="id")
        batch_dir = Path(".tac_state/jobs/run1")
        manifest = llm.prepare_classify_jobs(
            [i["content"] for i in items],
            categories=["category_a", "category_b"],
            batch_dir=batch_dir,
            shard_size=15,
            item_ids=[i["id"] for i in items],
        )
        # Solve shard_<k>.json -> results_<k>.json via host agent or parallel subagents, then:
        results, missing = llm.apply_classify_results(batch_dir)
        ```
        """


# ---------------------------------------------------------------------------
# Helpers & Entry Point
# ---------------------------------------------------------------------------

def _title(name: str) -> str:
    return name.replace("-", " ").title()


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scaffold a Task as Code (TaC) Python SDK."
    )
    parser.add_argument("task_name", help="Kebab-case task name (e.g., design-system)")
    parser.add_argument(
        "output_dir",
        nargs="?",
        default=None,
        help="Parent directory for the scaffolded SDK (default: current directory)",
    )
    parser.add_argument(
        "--package",
        dest="package_name",
        default=None,
        help="Optional Python package name (default: <task_name>_sdk)",
    )
    parser.add_argument(
        "--no-llm",
        dest="no_llm",
        action="store_true",
        help="Scaffold a Core-Only SDK without llm.py (host agent performs all reasoning directly)",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args(sys.argv[1:])
    out_dir = Path(args.output_dir) if args.output_dir else None
    include_llm = not args.no_llm

    try:
        sdk_path = scaffold(
            args.task_name,
            out_dir,
            package_name=args.package_name,
            include_llm=include_llm,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    pkg = args.package_name or _default_package_name(_normalize_task_name(args.task_name))
    mode_label = "Core-Only (--no-llm)" if not include_llm else "Full (Staged Keyless + CLI + API)"
    print(f"✓ Scaffolded {mode_label} SDK at: {sdk_path} (package: {pkg})")
    print("\nNext steps:")
    print(f"  1. Implement {pkg}/core.py  — domain-specific deterministic primitives")
    if include_llm:
        print(f"  2. Implement {pkg}/llm.py   — domain-specific prompts, prepare/apply & direct ops")
    print("  3. Update examples/         — replace placeholder logic with real domain examples")
    print("  4. Update prompts/system.md — replace TODO comments with real function inventory")
    print(f"  5. python3 scripts/gen_consumer_skill.py {sdk_path}")
    print(f"  6. python3 scripts/validate_sdk.py {sdk_path} --strict")
