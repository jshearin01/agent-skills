#!/usr/bin/env python3
"""
Scaffold a Task as Code (TaC) SDK folder structure.

Usage:
    python3 scaffold_sdk.py <task-name> [output-dir] [--package <pkg_name>]

Examples:
    python3 scaffold_sdk.py design-system
    python3 scaffold_sdk.py web-research ./my-sdks/
    python3 scaffold_sdk.py code-review /tmp/ --package code_review_sdk

Creates:
    <task-name>-sdk/
    ├── SKILL.md                  (placeholder — generate with gen_consumer_skill.py)
    ├── pyproject.toml            (modern packaging for uv / pip)
    ├── requirements.txt          (direct dependency pins)
    ├── <task_name>_sdk/          (non-colliding Python package namespace)
    │   ├── __init__.py
    │   ├── core.py               (deterministic primitives)
    │   ├── llm.py                (LLM-powered ops + _PROMPT_* constants)
    │   ├── orchestrate.py        (TaskState + atomic persistence + agentic loop)
    │   └── utils.py              (call_llm, parse_json_robust, retry, batch, dedupe_by)
    ├── examples/
    │   ├── simple_usage.py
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
) -> Path:
    """Create the SDK folder structure for a given task name.

    Args:
        task_name: Kebab-case task name (e.g., "design-system").
        output_dir: Parent directory for the SDK folder (default: cwd).
        package_name: Optional Python package name (default: "<task_name>_sdk").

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

    files = {
        sdk_dir / "SKILL.md": _skill_md_placeholder(slug),
        sdk_dir / "pyproject.toml": _pyproject_toml(slug, pkg),
        sdk_dir / "requirements.txt": _requirements(),
        sdk_dir / pkg / "__init__.py": _init_py(slug, pkg),
        sdk_dir / pkg / "core.py": _core_py(slug),
        sdk_dir / pkg / "llm.py": _llm_py(slug),
        sdk_dir / pkg / "orchestrate.py": _orchestrate_py(slug),
        sdk_dir / pkg / "utils.py": _utils_py(),
        sdk_dir / "examples" / "simple_usage.py": _simple_usage(slug, pkg),
        sdk_dir / "examples" / "agentic_usage.py": _agentic_usage(slug, pkg),
        sdk_dir / "prompts" / "system.md": _system_md(slug, pkg),
    }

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


def _pyproject_toml(name: str, pkg: str) -> str:
    return f"""\
        [build-system]
        requires = ["hatchling>=1.25.0"]
        build-backend = "hatchling.build"

        [project]
        name = "{name}-sdk"
        version = "0.1.0"
        description = "{_title(name)} Task-as-Code Python SDK"
        requires-python = ">=3.10"
        dependencies = [
            "pydantic>=2.10.0",
        ]

        [project.optional-dependencies]
        anthropic = ["anthropic>=0.49.0"]
        openai = ["openai>=1.70.0"]
        gemini = ["google-genai>=1.0.0"]
        all = [
            "anthropic>=0.49.0",
            "openai>=1.70.0",
            "google-genai>=1.0.0",
        ]
        dev = ["pytest>=8.0.0"]

        [tool.hatch.build.targets.wheel]
        packages = ["{pkg}"]
        """


def _requirements() -> str:
    return """\
        pydantic>=2.10.0
        anthropic>=0.49.0
        # openai>=1.70.0         # Uncomment if using OpenAI Responses API or OpenAI-compatible base_url
        # google-genai>=1.0.0    # Uncomment if using Google Gemini
        # Add domain-specific dependencies below:
        # httpx>=0.28.0
        """


def _init_py(name: str, pkg: str) -> str:
    return f'''\
        """
        {_title(name)} SDK — Task as Code (TaC) package.

        Usage:
            from {pkg} import core, llm, orchestrate, utils

        See SKILL.md for orchestration patterns and examples.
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
        {_title(name)} SDK — LLM-powered operations.

        Rules:
          - Each LLM-calling function owns ONE _PROMPT_* constant at module level
          - Prompts are templates with {{variable}} placeholders, never f-strings in bodies
          - Returns typed dataclass or Pydantic v2 results (or None on failure)
          - Every single-item LLM operation has a resilient _many() batch variant

        TODO: Replace placeholder functions with domain-specific LLM operations.
        """

        from __future__ import annotations

        from concurrent.futures import ThreadPoolExecutor
        from dataclasses import dataclass
        import json
        from typing import Any

        from .utils import call_llm, parse_json_robust


        # ---------------------------------------------------------------------------
        # Prompts — ONE constant per LLM-calling function, at module level
        # ---------------------------------------------------------------------------

        _PROMPT_CLASSIFY = """\\
        Classify the item into exactly one of these categories: {{categories}}.
        Return JSON only (no markdown): {{{{"category": "<choice>", "confidence": <0.0-1.0>, "reason": "<one sentence>"}}}}
        Return {{{{"category": "unknown", "confidence": 0.0, "reason": "cannot classify"}}}} if unsure.
        Item: {{item}}"""


        _PROMPT_SUMMARIZE = """\\
        Summarize the following items into a single concise paragraph (2-4 sentences).
        Focus on patterns, key findings, and actionable insights.
        Items (JSON): {{items_json}}"""


        # ---------------------------------------------------------------------------
        # Result Types
        # ---------------------------------------------------------------------------

        @dataclass
        class ClassifyResult:
            category: str
            confidence: float
            reason: str


        # ---------------------------------------------------------------------------
        # Functions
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
                client: Optional LLM client (uses default env-var client if None).

            Returns:
                ClassifyResult with category, confidence, reason. None on failure.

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


        def classify_many(
            items: list[str],
            categories: list[str],
            concurrency: int = 8,
            client: Any = None,
        ) -> list[ClassifyResult | None]:
            """Batch-classify items using thread-pool concurrency with graceful degradation.

            Args:
                items: List of texts to classify.
                categories: List of valid category labels.
                concurrency: Number of parallel LLM calls.
                client: Optional LLM client (uses default if None).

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
                client: Optional LLM client (uses default if None).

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
        {_title(name)} SDK — Agentic orchestration layer.

        Provides TaskState, atomic filesystem-based state persistence, and
        run_task_loop / resume_task_loop for multi-turn agentic workflows.
        """

        from __future__ import annotations

        import dataclasses
        import json
        import uuid
        from dataclasses import dataclass, field
        from datetime import datetime, timezone
        from pathlib import Path
        from typing import Callable


        DOMAIN_NAME = "{name}"


        def _utcnow() -> str:
            return datetime.now(timezone.utc).isoformat()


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
            task_dir = state_dir / state.task_id
            task_dir.mkdir(parents=True, exist_ok=True)

            state_file = task_dir / "state.json"
            tmp_file = task_dir / "state.json.tmp"
            tmp_file.write_text(
                json.dumps(dataclasses.asdict(state), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp_file.replace(state_file)
            return state_file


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
        '''


def _utils_py() -> str:
    return '''\
        """
        Task as Code (TaC) — Shared utilities.

        Provider-agnostic LLM caller (Anthropic, OpenAI Responses API + compatible
        base_url, Google Gemini), robust JSON parsing, retry, and collection helpers.
        All utilities are standalone (zero dependencies on other SDK modules).
        """

        from __future__ import annotations

        import json
        import os
        import random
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


        class LLMConfigError(RuntimeError):
            """Raised when no LLM API key is configured or client type is unsupported."""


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


        def call_llm(
            prompt: str,
            model: str | None = None,
            client: Any = None,
            max_tokens: int = 1024,
            temperature: float | None = None,
            system: str | None = None,
        ) -> str | None:
            """Call an LLM with a prompt, auto-detecting provider from environment variables.

            Provider detection order:
              1. Use `client` if provided
              2. ANTHROPIC_API_KEY -> anthropic.Anthropic()
              3. OPENAI_API_KEY / OPENAI_BASE_URL -> openai.OpenAI() (Responses API)
              4. GEMINI_API_KEY / GOOGLE_API_KEY -> google.genai.Client()

            Model resolution order:
              `model` arg -> TAC_MODEL env var -> provider-specific default.

            Args:
                prompt: User message content.
                model: Model identifier override.
                client: Pre-initialized LLM client (overrides env detection).
                max_tokens: Maximum output tokens in the response.
                temperature: Optional sampling temperature (omit for reasoning models).
                system: Optional system / developer instruction prompt.

            Returns:
                Response text string, or None on transient runtime failure.

            Raises:
                LLMConfigError: If no API key is configured or client type is unsupported.
            """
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
            """Auto-detect and return an LLM client from environment variables."""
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
                "(or OPENAI_BASE_URL), or GEMINI_API_KEY."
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

            # Attempt 1: direct parse
            try:
                parsed = json.loads(text)
                if isinstance(parsed, (dict, list)):
                    return parsed
            except json.JSONDecodeError:
                pass

            # Attempt 2: strip markdown fences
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

            # Attempt 3: raw_decode starting at earliest '{' or '[' candidate positions
            decoder = json.JSONDecoder()
            candidates = [
                idx for idx, ch in enumerate(text) if ch in ("{", "[")
            ]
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


def _simple_usage(name: str, pkg: str) -> str:
    title = _title(name)
    return f'''\
        """
        {title} SDK — Simple stateless usage example.

        Demonstrates single-turn use of core and llm primitives.
        Run: ANTHROPIC_API_KEY=<key> python3 examples/simple_usage.py
        """

        from __future__ import annotations

        import sys
        from pathlib import Path

        # Add parent dir to path for direct script execution
        sys.path.insert(0, str(Path(__file__).parent.parent))

        from {pkg} import core, llm


        def main() -> None:
            print("=== {title} SDK — Simple Usage ===\\n")

            # Step 1: Fetch raw items (replace with real domain source)
            print("Step 1: Fetching items...")
            items = [
                {{"id": "1", "content": "This quarter revenue increased significantly"}},
                {{"id": "2", "content": "Product launch was delayed due to supply chain"}},
                {{"id": "3", "content": "Customer satisfaction scores hit record high"}},
            ]
            print(f"  Fetched {{len(items)}} items")

            # Step 2: Deduplicate
            print("\\nStep 2: Deduplicating items...")
            items = core.dedupe_by(items, key="id")
            print(f"  {{len(items)}} items after deduplication")

            # Step 3: LLM-powered classification
            print("\\nStep 3: Classifying items with LLM...")
            results = llm.classify_many(
                [item["content"] for item in items],
                categories=["positive", "negative", "neutral"],
                concurrency=4,
            )

            # Step 4: Display results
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


def _system_md(name: str, pkg: str) -> str:
    title = _title(name)
    return f"""\
        # {title} SDK — Control-Plane System Prompt

        You are an AI agent with access to the `{pkg}` Python library providing
        composable primitives for {name.replace('-', ' ')} tasks.

        ## How to Use This SDK

        Generate Python code that imports and calls `{pkg}` functions inside an isolated
        sandbox. Use `print()` to emit concise summaries you want to inspect. Write any
        request-specific glue directly in Python.

        ## Available Modules

        - `{pkg}.core` — Deterministic atomic operations (fetch, filter, dedupe, score)
        - `{pkg}.llm` — LLM-powered operations with module-level `_PROMPT_*` constants
        - `{pkg}.orchestrate` — Multi-turn state management (`TaskState`, `run_task_loop`, `resume_task_loop`)
        - `{pkg}.utils` — Shared helpers (`call_llm`, `parse_json_robust`, `retry`, `batch`, `dedupe_by`, `flatten`)

        ## Available Functions

        ### `{pkg}.core`
        <!-- TODO: Update with domain-specific functions after implementing core.py -->
        - `fetch_items(source, limit, filters, timeout)` -> `list[dict[str, Any]]`
        - `filter_items(items, criteria)` -> `list[dict[str, Any]]`
        - `dedupe_by(items, key)` -> `list[dict[str, Any]]`
        - `score_items(items, score_field, reverse)` -> `list[dict[str, Any]]`

        ### `{pkg}.llm`
        <!-- TODO: Update with domain-specific functions after implementing llm.py -->
        - `classify_item(item, categories, client)` -> `ClassifyResult | None`
        - `classify_many(items, categories, concurrency, client)` -> `list[ClassifyResult | None]`
        - `summarize_items(items, client)` -> `str | None`

        ### `{pkg}.orchestrate`
        - `run_task_loop(goal, executor_fn, goal_met_fn, max_turns, state_dir)` -> `TaskState`
        - `save_state(state, state_dir)` -> `Path`
        - `load_state(state_dir, task_id)` -> `TaskState | None`
        - `resume_task_loop(task_id, executor_fn, goal_met_fn, max_additional_turns, state_dir)` -> `TaskState`

        ### `{pkg}.utils`
        - `call_llm(prompt, model, client, max_tokens, temperature, system)` -> `str | None`
        - `parse_json_robust(text)` -> `dict | list | None`
        - `retry(fn, attempts, base_delay)` -> `Any`
        - `batch(items, size)` -> `Iterator[list[T]]`
        - `dedupe_by(items, key)` -> `list[dict[str, Any]]`
        - `flatten(list_of_lists)` -> `list[T]`

        ## Pattern: Single-Turn
        ```python
        from {pkg} import core, llm

        items = core.fetch_items(source="...", limit=20)
        items = core.dedupe_by(items, key="id")

        results = llm.classify_many(
            [i["content"] for i in items],
            categories=["category_a", "category_b"],
            concurrency=8,
        )

        for item, result in zip(items, results):
            if result and result.confidence > 0.7:
                print(f"{{item['id']}}: {{result.category}}")
        ```

        ## Pattern: Multi-Turn Agentic
        ```python
        from {pkg} import core, llm, orchestrate

        def executor(state: orchestrate.TaskState) -> orchestrate.TaskState:
            new_items = [
                i for i in core.fetch_items("...", limit=10)
                if i["id"] not in state.visited
            ]
            state.visited.extend(i["id"] for i in new_items)
            classified = llm.classify_many([i["content"] for i in new_items], ["a", "b"])
            state.results.extend([
                {{**item, "category": r.category if r else None}}
                for item, r in zip(new_items, classified)
            ])
            return state

        final = orchestrate.run_task_loop(
            goal="collect and classify 50 items",
            executor_fn=executor,
            goal_met_fn=lambda s: len(s.results) >= 50,
            max_turns=10,
        )
        ```

        ## State Management Cheatsheet
        ```python
        state.results    # list[dict] — accumulate JSON-serializable output here
        state.visited    # list[str]  — track processed IDs for dedup
        state.metadata   # dict       — domain-specific JSON-serializable data
        state.turn       # int        — current turn (0-indexed)
        state.task_id    # str        — resume via resume_task_loop(state.task_id, ...)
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
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args(sys.argv[1:])
    out_dir = Path(args.output_dir) if args.output_dir else None

    try:
        sdk_path = scaffold(args.task_name, out_dir, package_name=args.package_name)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    pkg = args.package_name or _default_package_name(_normalize_task_name(args.task_name))
    print(f"✓ Scaffolded SDK at: {sdk_path} (package: {pkg})")
    print("\nNext steps:")
    print(f"  1. Implement {pkg}/core.py  — domain-specific deterministic primitives")
    print(f"  2. Implement {pkg}/llm.py   — domain-specific LLM operations + _PROMPT_* constants")
    print("  3. Update examples/         — replace placeholder logic with real domain examples")
    print("  4. Update prompts/system.md — replace TODO comments with real function inventory")
    print(f"  5. python3 scripts/gen_consumer_skill.py {sdk_path}")
    print(f"  6. python3 scripts/validate_sdk.py {sdk_path} --strict")
