#!/usr/bin/env python3
"""
Validate a Task as Code (TaC) SDK for structural completeness, runtime importability,
state JSON roundtrip persistence, and quality.

Usage:
    python3 validate_sdk.py <path-to-sdk> [--strict]
    python3 validate_sdk.py design-system-sdk/
    python3 validate_sdk.py ./my-sdks/web-research-sdk/ --strict

Checks performed:
  STRUCTURE  — Required files and directories exist (supports <task>_sdk/ or sdk/)
  IMPORTS    — SDK package and modules actually import cleanly in isolated sys.path
  FUNCTIONS  — All top-level public sync/async functions have full type hints + docstrings
  PROMPTS    — llm.py exists and every LLM-calling function references a _PROMPT_* constant
  STATE      — TaskState passes a real save_state / load_state JSON roundtrip test
  EXAMPLES   — example files exist and parse without syntax errors
  SKILL      — SKILL.md has valid YAML frontmatter (name + description), <500 lines, no TODOs
  QUALITY    — Deeper checks (--strict only): no NotImplementedError or TODOs anywhere
"""

from __future__ import annotations

import argparse
import ast
import importlib
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path


# ---------------------------------------------------------------------------
# Result Types
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    name: str
    passed: bool
    message: str
    details: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    sdk_path: Path
    package_name: str
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)

    @property
    def pass_count(self) -> int:
        return sum(1 for c in self.checks if c.passed)

    @property
    def fail_count(self) -> int:
        return sum(1 for c in self.checks if not c.passed)


# ---------------------------------------------------------------------------
# Helpers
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

    # Prefer *_sdk packages, then exact 'sdk', then first matching package with core.py
    for cand in candidates:
        if cand.name.endswith("_sdk") and (cand / "core.py").exists():
            return cand.name
    for cand in candidates:
        if cand.name == "sdk":
            return cand.name
    for cand in candidates:
        if (cand / "core.py").exists() or (cand / "orchestrate.py").exists():
            return cand.name
    if candidates:
        return candidates[0].name
    return "sdk"


def _isolated_import(sdk_path: Path, pkg_name: str, module_names: list[str]) -> tuple[dict[str, object], list[str]]:
    """Import package modules with isolated sys.path and clean up sys.modules afterward."""
    sdk_str = str(sdk_path.resolve())
    orig_sys_path = list(sys.path)
    prefixes = (pkg_name, f"{pkg_name}.")
    saved_modules = {
        k: v for k, v in sys.modules.items()
        if k == pkg_name or k.startswith(prefixes[1])
    }
    for k in list(saved_modules):
        sys.modules.pop(k, None)

    imported: dict[str, object] = {}
    errors: list[str] = []

    try:
        sys.path.insert(0, sdk_str)
        importlib.invalidate_caches()
        for mod_name in module_names:
            full_name = f"{pkg_name}.{mod_name}" if mod_name else pkg_name
            try:
                imported[full_name] = importlib.import_module(full_name)
            except Exception as exc:
                errors.append(f"  {full_name}: {type(exc).__name__}: {exc}")
    finally:
        sys.path[:] = orig_sys_path
        for k in list(sys.modules):
            if k == pkg_name or k.startswith(prefixes[1]):
                sys.modules.pop(k, None)
        sys.modules.update(saved_modules)

    return imported, errors


def _parse_frontmatter(content: str) -> tuple[dict[str, str] | None, list[str]]:
    """Parse line-anchored YAML frontmatter (supports simple scalars and block scalars)."""
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, ["  SKILL.md does not start with YAML frontmatter (---)"]

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break

    if end_idx is None:
        return None, ["  SKILL.md frontmatter is not closed (missing closing --- line)"]

    fm_lines = lines[1:end_idx]
    parsed: dict[str, str] = {}
    current_key: str | None = None
    block_lines: list[str] = []

    def _flush() -> None:
        nonlocal current_key, block_lines
        if current_key is not None:
            parsed[current_key] = " ".join(s.strip() for s in block_lines if s.strip()).strip()
        current_key = None
        block_lines = []

    key_re = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
    for raw in fm_lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if current_key is not None and (raw.startswith(" ") or raw.startswith("\t")):
            block_lines.append(raw)
            continue
        _flush()
        m = key_re.match(raw)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val in (">", "|", ">-", "|-"):
                current_key = key
                block_lines = []
            else:
                parsed[key] = val.strip("\"'")

    _flush()
    return parsed, []


# ---------------------------------------------------------------------------
# Individual Checks
# ---------------------------------------------------------------------------

def check_structure(sdk_path: Path, pkg: str) -> CheckResult:
    """Verify required files and directories exist."""
    required = [
        "SKILL.md",
        f"{pkg}/__init__.py",
        f"{pkg}/core.py",
        f"{pkg}/llm.py",
        f"{pkg}/orchestrate.py",
        f"{pkg}/utils.py",
        "examples/simple_usage.py",
        "examples/agentic_usage.py",
        "prompts/system.md",
    ]
    missing = [f for f in required if not (sdk_path / f).exists()]
    has_manifest = (sdk_path / "pyproject.toml").exists() or (sdk_path / "requirements.txt").exists()
    if not has_manifest:
        missing.append("pyproject.toml or requirements.txt")

    if missing:
        return CheckResult(
            "STRUCTURE", False,
            f"{len(missing)} required file(s) missing",
            [f"  Missing: {f}" for f in missing],
        )
    return CheckResult("STRUCTURE", True, f"All required files present (package: {pkg})")


def check_imports(sdk_path: Path, pkg: str) -> CheckResult:
    """Verify SDK package and all core modules actually import cleanly."""
    modules = ["", "core", "llm", "orchestrate", "utils"]
    _, errors = _isolated_import(sdk_path, pkg, modules)
    if errors:
        return CheckResult("IMPORTS", False, f"{len(errors)} module import failure(s)", errors)
    return CheckResult("IMPORTS", True, f"Package '{pkg}' and all 4 modules imported cleanly")


def check_functions(sdk_path: Path, pkg: str) -> CheckResult:
    """Verify all top-level public sync/async functions have full type hints and docstrings."""
    issues: list[str] = []

    for mod_file in [f"{pkg}/core.py", f"{pkg}/llm.py"]:
        path = sdk_path / mod_file
        if not path.exists():
            continue

        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue

        # Top-level definitions only (do not walk nested helper closures)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if node.name.startswith("_"):
                continue

            has_docstring = (
                bool(node.body)
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
                and bool(node.body[0].value.value.strip())
            )
            has_return_type = node.returns is not None

            all_args: list[ast.arg] = (
                list(node.args.posonlyargs)
                + list(node.args.args)
                + list(node.args.kwonlyargs)
            )
            if node.args.vararg is not None:
                all_args.append(node.args.vararg)
            if node.args.kwarg is not None:
                all_args.append(node.args.kwarg)

            unannotated = [
                a.arg for a in all_args
                if a.arg not in ("self", "cls") and a.annotation is None
            ]

            if not has_docstring:
                issues.append(f"  {mod_file}:{node.lineno} {node.name}() — missing docstring")
            if not has_return_type:
                issues.append(f"  {mod_file}:{node.lineno} {node.name}() — missing return type hint")
            if unannotated:
                issues.append(
                    f"  {mod_file}:{node.lineno} {node.name}() — unannotated parameter(s): {', '.join(unannotated)}"
                )

    if issues:
        return CheckResult(
            "FUNCTIONS", False,
            f"{len(issues)} function annotation/docstring issue(s)",
            issues[:15] + (["  ... (truncated)"] if len(issues) > 15 else []),
        )
    return CheckResult("FUNCTIONS", True, "All top-level public functions have docstrings and complete type hints")


def check_prompts(sdk_path: Path, pkg: str) -> CheckResult:
    """Verify llm.py exists and prompt constants follow _PROMPT_* convention."""
    llm_path = sdk_path / pkg / "llm.py"
    if not llm_path.exists():
        return CheckResult("PROMPTS", False, f"{pkg}/llm.py not found")

    try:
        tree = ast.parse(llm_path.read_text(encoding="utf-8"))
    except SyntaxError as exc:
        return CheckResult("PROMPTS", False, f"{pkg}/llm.py has SyntaxError at line {exc.lineno}")

    issues: list[str] = []
    prompt_constants: set[str] = set()

    # Collect module-level _PROMPT_* constants
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.startswith("_PROMPT_"):
                    prompt_constants.add(target.id)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.target.id.startswith("_PROMPT_"):
                prompt_constants.add(node.target.id)

    # Check top-level public functions that call call_llm reference a _PROMPT_* constant
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name.startswith("_"):
            continue

        calls_llm = False
        uses_prompt_const = False
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                func = child.func
                if isinstance(func, ast.Name) and func.id == "call_llm":
                    calls_llm = True
                elif isinstance(func, ast.Attribute) and func.attr == "call_llm":
                    calls_llm = True
            elif isinstance(child, ast.Name) and child.id.startswith("_PROMPT_"):
                uses_prompt_const = True

        if calls_llm and not uses_prompt_const:
            issues.append(
                f"  {node.name}() calls call_llm without referencing a _PROMPT_* constant"
            )

    if not prompt_constants:
        issues.append(f"  No module-level _PROMPT_* constants found in {pkg}/llm.py")

    if issues:
        return CheckResult("PROMPTS", False, "Prompt constant issues found", issues)
    return CheckResult(
        "PROMPTS", True,
        f"Found {len(prompt_constants)} _PROMPT_* constant(s); all LLM functions reference them",
    )


def check_state(sdk_path: Path, pkg: str) -> CheckResult:
    """Verify orchestrate.py implements required APIs and passes a live JSON roundtrip."""
    orch_path = sdk_path / pkg / "orchestrate.py"
    if not orch_path.exists():
        return CheckResult("STATE", False, f"{pkg}/orchestrate.py not found")

    imported, errors = _isolated_import(sdk_path, pkg, ["orchestrate"])
    if errors:
        return CheckResult("STATE", False, "Failed to import orchestrate module", errors)

    orch = imported[f"{pkg}.orchestrate"]
    required_attrs = ("TaskState", "save_state", "load_state", "run_task_loop", "resume_task_loop")
    missing = [name for name in required_attrs if not hasattr(orch, name)]
    if missing:
        return CheckResult(
            "STATE", False,
            f"Missing required orchestrate exports: {', '.join(missing)}",
        )

    try:
        TaskState = getattr(orch, "TaskState")
        save_state = getattr(orch, "save_state")
        load_state = getattr(orch, "load_state")

        with tempfile.TemporaryDirectory() as tmpdir:
            state_dir = Path(tmpdir)
            state = TaskState(
                task_id="validate-roundtrip-001",
                goal="verify json serialization roundtrip",
            )
            state.results.append({"id": "item-1", "score": 0.95})
            state.visited.append("item-1")
            state.metadata["validated"] = True

            saved_path = save_state(state, state_dir)
            if not Path(saved_path).exists():
                return CheckResult("STATE", False, "save_state did not create state.json")

            loaded = load_state(state_dir, "validate-roundtrip-001")
            if loaded is None:
                return CheckResult("STATE", False, "load_state returned None after save_state")

            if (
                loaded.task_id != state.task_id
                or loaded.goal != state.goal
                or loaded.results != state.results
                or loaded.visited != state.visited
                or loaded.metadata != state.metadata
            ):
                return CheckResult("STATE", False, "Loaded TaskState did not match saved state")
    except Exception as exc:
        return CheckResult("STATE", False, f"TaskState roundtrip failed: {type(exc).__name__}: {exc}")

    return CheckResult("STATE", True, "TaskState save_state/load_state JSON roundtrip passed")


def check_examples(sdk_path: Path, _pkg: str) -> CheckResult:
    """Verify example files exist and are syntactically valid Python."""
    examples = ["examples/simple_usage.py", "examples/agentic_usage.py"]
    issues: list[str] = []

    for example in examples:
        path = sdk_path / example
        if not path.exists():
            issues.append(f"  Missing: {example}")
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            issues.append(f"  {example}: SyntaxError at line {exc.lineno}: {exc.msg}")

    if issues:
        return CheckResult("EXAMPLES", False, "Example file issues found", issues)
    return CheckResult("EXAMPLES", True, "Both example files present and syntactically valid")


def check_skill_md(sdk_path: Path, _pkg: str) -> CheckResult:
    """Verify SKILL.md has valid YAML frontmatter, <500 lines, and no TODOs."""
    skill_path = sdk_path / "SKILL.md"
    if not skill_path.exists():
        return CheckResult("SKILL", False, "SKILL.md not found")

    content = skill_path.read_text(encoding="utf-8")
    lines = content.splitlines()
    issues: list[str] = []

    fm, fm_errors = _parse_frontmatter(content)
    issues.extend(fm_errors)
    if fm is not None:
        if not fm.get("name"):
            issues.append("  SKILL.md frontmatter missing non-empty 'name:' field")
        if not fm.get("description"):
            issues.append("  SKILL.md frontmatter missing non-empty 'description:' field")

    if len(lines) >= 500:
        issues.append(f"  SKILL.md is {len(lines)} lines (must be < 500 lines)")

    if re.search(r"\bTODO\b", content):
        issues.append("  SKILL.md still contains TODO placeholder text")

    if issues:
        return CheckResult("SKILL", False, "SKILL.md issues found", issues)
    return CheckResult("SKILL", True, f"SKILL.md valid ({len(lines)} lines, name & description present)")


def check_quality(sdk_path: Path, pkg: str) -> CheckResult:
    """Strict quality checks: no NotImplementedError or TODOs in code, docstrings, or prompts."""
    issues: list[str] = []

    py_files = [
        f"{pkg}/core.py",
        f"{pkg}/llm.py",
        f"{pkg}/orchestrate.py",
        f"{pkg}/utils.py",
        "examples/simple_usage.py",
        "examples/agentic_usage.py",
    ]
    todo_re = re.compile(r"(?:#\s*TODO\b|<!--\s*TODO\b|\bTODO\s*:|\bTODO\s+—)", re.IGNORECASE)

    for rel in py_files:
        path = sdk_path / rel
        if not path.exists():
            continue
        source = path.read_text(encoding="utf-8")

        if "NotImplementedError" in source:
            count = source.count("NotImplementedError")
            issues.append(f"  {rel}: {count} NotImplementedError(s) — placeholder function(s) remain")

        todo_hits = [
            i + 1 for i, line in enumerate(source.splitlines())
            if todo_re.search(line)
        ]
        if todo_hits:
            issues.append(f"  {rel}: TODO marker(s) on line(s) {', '.join(map(str, todo_hits[:5]))}")

    for doc_rel in ("prompts/system.md", "SKILL.md"):
        path = sdk_path / doc_rel
        if not path.exists():
            continue
        source = path.read_text(encoding="utf-8")
        todo_hits = [
            i + 1 for i, line in enumerate(source.splitlines())
            if todo_re.search(line)
        ]
        if todo_hits:
            issues.append(f"  {doc_rel}: TODO marker(s) on line(s) {', '.join(map(str, todo_hits[:5]))}")

    if issues:
        return CheckResult(
            "QUALITY", False,
            f"{len(issues)} strict quality issue(s) found",
            issues,
        )
    return CheckResult("QUALITY", True, "No placeholder functions or TODO markers remain")


# ---------------------------------------------------------------------------
# Main Validator
# ---------------------------------------------------------------------------

def validate(sdk_path: Path, strict: bool = False) -> ValidationReport:
    """Run all validation checks on an SDK directory."""
    resolved = sdk_path.resolve()
    pkg = detect_package_name(resolved)
    report = ValidationReport(sdk_path=resolved, package_name=pkg)

    checks = [
        check_structure,
        check_imports,
        check_functions,
        check_prompts,
        check_state,
        check_examples,
        check_skill_md,
    ]
    if strict:
        checks.append(check_quality)

    for check_fn in checks:
        report.checks.append(check_fn(resolved, pkg))

    return report


def print_report(report: ValidationReport) -> None:
    """Print the validation report to stdout."""
    print(f"\nTaC SDK Validation: {report.sdk_path.name} (package: {report.package_name})")
    print("=" * 60)

    for check in report.checks:
        icon = "✓" if check.passed else "✗"
        print(f"  {icon} {check.name:12s} {check.message}")
        for detail in check.details:
            print(f"             {detail}")

    print("-" * 60)
    print(f"  Result: {report.pass_count}/{len(report.checks)} checks passed")
    if report.passed:
        print("  ✓ SDK is valid and ready for use")
    else:
        print(f"  ✗ {report.fail_count} check(s) failed — fix issues before packaging")
    print()


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a Task as Code (TaC) SDK.")
    parser.add_argument("sdk_path", help="Path to the SDK root directory")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Also enforce zero NotImplementedError placeholders and zero TODO markers",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args(sys.argv[1:])
    target = Path(args.sdk_path)
    if not target.exists():
        print(f"Error: {target} does not exist.", file=sys.stderr)
        sys.exit(1)

    report = validate(target, strict=args.strict)
    print_report(report)
    sys.exit(0 if report.passed else 1)
