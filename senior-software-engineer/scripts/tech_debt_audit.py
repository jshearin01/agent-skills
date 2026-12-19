#!/usr/bin/env python3
"""
tech_debt_audit.py — Scan a codebase for technical debt indicators

Scans a directory and produces a prioritized report of technical debt signals,
using heuristics distilled from the senior-software-engineer skill.

Usage:
    python3 tech_debt_audit.py --dir src/
    python3 tech_debt_audit.py --dir . --exclude tests/ vendor/ node_modules/
    python3 tech_debt_audit.py --dir src/ --json > debt_report.json
    python3 tech_debt_audit.py --dir src/ --top 20  # Show only top 20 issues

Categories scanned:
    COMPLEXITY     - Long files, large functions, high cyclomatic complexity
    DUPLICATION    - Repeated non-trivial code blocks (sliding-window heuristic)
    OBSERVABILITY  - Bare excepts swallowing errors, blocking sleep calls
    COUPLING       - Circular imports (Python), God-object classes
    HYGIENE        - Orphaned TODO/FIXME/HACK markers, commented-out code
    SECURITY       - Hardcoded credentials, SQL string interpolation, unsafe exec
    TESTING        - Missing test files, weakened/skipped test anti-patterns
    DOCUMENTATION  - Undocumented complex public Python functions
"""

import argparse
import ast
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


# ─── Data Structures ──────────────────────────────────────────────────────────

@dataclass
class DebtItem:
    category: str
    priority: str          # "critical", "high", "medium", "low"
    filepath: str
    line: Optional[int]
    message: str
    effort: str            # "minutes", "hours", "days"

    def as_dict(self) -> dict:
        return {
            "category": self.category,
            "priority": self.priority,
            "filepath": self.filepath,
            "line": self.line,
            "message": self.message,
            "effort": self.effort,
        }


@dataclass
class AuditReport:
    root_dir: str
    files_scanned: int = 0
    total_lines: int = 0
    items: List[DebtItem] = field(default_factory=list)

    def by_priority(self) -> Dict[str, List[DebtItem]]:
        grouped = defaultdict(list)
        for item in self.items:
            grouped[item.priority].append(item)
        return dict(grouped)

    def by_category(self) -> Dict[str, List[DebtItem]]:
        grouped = defaultdict(list)
        for item in self.items:
            grouped[item.category].append(item)
        return dict(grouped)


# ─── Patterns ─────────────────────────────────────────────────────────────────

COMMENTED_CODE_PATTERNS = [
    re.compile(r'^\s*#\s+(def |class |import |from |return |if |for |while )', re.MULTILINE),
    re.compile(r'^\s*//\s+(function |class |import |export |const |let |return |if |for |while )', re.MULTILINE),
]

HARDCODED_CREDENTIALS = [
    re.compile(r'(?i)(password|passwd|api_key|apikey|secret_key|secret)\s*[:=]\s*["\'][^"\']{4,}["\']'),
    re.compile(r'(?i)Authorization:\s*Bearer\s+[A-Za-z0-9._-]{20,}'),
]

SQL_INJECTION_PATTERNS = [
    re.compile(r'(?i)\.(?:execute|query)\s*\(\s*f["\']\s*(?:SELECT|INSERT|UPDATE|DELETE)\b'),
    re.compile(r'(?i)\.(?:execute|query)\s*\(\s*["\']\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^"\']*["\']\s*\+'),
    re.compile(r'(?i)\.(?:execute|query)\s*\(\s*`\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^`]*\$\{'),
]

UNSAFE_EXEC_PATTERNS = [
    (re.compile(r'\bshell\s*=\s*True\b'), "subprocess call with shell=True — command injection risk"),
    (re.compile(r'(?<![.\w])eval\s*\('), "Direct eval() call — code injection risk"),
]

TODO_RE = re.compile(r'(?:^|\s)(?:#|//)\s*(TODO|FIXME|HACK)\s*:?\s*(.*)', re.IGNORECASE)
BARE_EXCEPT_RE = re.compile(r'^\s*except\s*:', re.MULTILINE)
SLEEP_LONGWAIT = re.compile(r'time\.sleep\(\s*(\d+(?:\.\d+)?)\s*\)')

TEST_FILE_RE = re.compile(r'(?:^test_.*|_test\.[^.]+$|\.(?:test|spec)\.[^.]+$)', re.IGNORECASE)
WEAK_TEST_PATTERNS = [
    (re.compile(r'^\s*assert\s+True\b'), "Tautological `assert True` in test — replace with behavioral assertion"),
    (re.compile(r'expect\(\s*true\s*\)\.toBe\(\s*true\s*\)'), "Tautological `expect(true).toBe(true)` — replace with real assertion"),
    (re.compile(r'(?:@pytest\.mark\.skip|@unittest\.skip|\b(?:it|test|describe)\.skip\s*\()'), "Skipped test detected — fix or remove dead test"),
]


# ─── AST Complexity Helper ────────────────────────────────────────────────────

def _count_function_branches(func_node: ast.AST) -> int:
    """Count decision branches inside a function without double-counting nested scopes."""
    branches = 0

    def _visit(node: ast.AST) -> None:
        nonlocal branches
        for child in ast.iter_child_nodes(node):
            # Do not descend into nested functions, classes, or lambdas
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue

            if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While,
                                  ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)):
                branches += 1
            elif isinstance(child, ast.BoolOp):
                branches += max(0, len(child.values) - 1)
            elif hasattr(ast, "Match") and isinstance(child, ast.Match):
                branches += len(child.cases)

            _visit(child)

    _visit(func_node)
    return branches


# ─── Per-File Scanners ────────────────────────────────────────────────────────

def _is_test_file(filepath: str) -> bool:
    name = os.path.basename(filepath)
    parts = {p.lower() for p in Path(filepath).parts}
    return bool(TEST_FILE_RE.search(name)) or bool(parts & {"tests", "test", "__tests__"})


def scan_file_generic(filepath: str, content: str, lines: List[str]) -> List[DebtItem]:
    items: List[DebtItem] = []

    # Hardcoded credentials
    for pattern in HARDCODED_CREDENTIALS:
        for i, line in enumerate(lines, 1):
            if pattern.search(line):
                items.append(DebtItem(
                    category="SECURITY",
                    priority="critical",
                    filepath=filepath,
                    line=i,
                    message="Possible hardcoded credential — move to environment variable or secrets manager",
                    effort="minutes",
                ))

    # SQL string interpolation & unsafe exec
    for i, line in enumerate(lines, 1):
        for pattern in SQL_INJECTION_PATTERNS:
            if pattern.search(line):
                items.append(DebtItem(
                    category="SECURITY",
                    priority="critical",
                    filepath=filepath,
                    line=i,
                    message="Potential SQL injection via string interpolation/concatenation — use parameterized queries",
                    effort="minutes",
                ))
                break
        for pattern, msg in UNSAFE_EXEC_PATTERNS:
            if pattern.search(line):
                items.append(DebtItem(
                    category="SECURITY",
                    priority="high",
                    filepath=filepath,
                    line=i,
                    message=msg,
                    effort="hours",
                ))

    # Long files
    if len(lines) > 500:
        items.append(DebtItem(
            category="COMPLEXITY",
            priority="medium",
            filepath=filepath,
            line=None,
            message=f"File is {len(lines)} lines long. Files over 500 lines often have too many responsibilities.",
            effort="days",
        ))

    # Orphaned TODOs (supports # TODO and // TODO)
    for i, line in enumerate(lines, 1):
        m = TODO_RE.search(line)
        if m:
            tag = m.group(1).upper()
            text = m.group(2).strip()[:80]
            priority = "high" if tag == "FIXME" else "low"
            items.append(DebtItem(
                category="HYGIENE",
                priority=priority,
                filepath=filepath,
                line=i,
                message=f"Unresolved {tag}: '{text}' — link to an issue tracker ticket or resolve",
                effort="minutes",
            ))

    # Commented-out code blocks (report at most once per file, across all comment styles)
    found_commented_code = False
    for pattern in COMMENTED_CODE_PATTERNS:
        m = pattern.search(content)
        if m:
            line_num = content[:m.start()].count('\n') + 1
            items.append(DebtItem(
                category="HYGIENE",
                priority="low",
                filepath=filepath,
                line=line_num,
                message="Commented-out code detected — delete it (version control preserves history)",
                effort="minutes",
            ))
            found_commented_code = True
            break
    _ = found_commented_code

    # Test anti-patterns in test files
    if _is_test_file(filepath):
        for i, line in enumerate(lines, 1):
            for pattern, msg in WEAK_TEST_PATTERNS:
                if pattern.search(line):
                    items.append(DebtItem(
                        category="TESTING",
                        priority="medium",
                        filepath=filepath,
                        line=i,
                        message=msg,
                        effort="minutes",
                    ))

    return items


def scan_python_file(filepath: str, content: str, lines: List[str]) -> Tuple[List[DebtItem], Set[str]]:
    """Scan Python-specific debt signals and return (items, imported_modules)."""
    items: List[DebtItem] = []
    imported_modules: Set[str] = set()

    # Bare excepts
    for m in BARE_EXCEPT_RE.finditer(content):
        line_num = content[:m.start()].count('\n') + 1
        items.append(DebtItem(
            category="OBSERVABILITY",
            priority="high",
            filepath=filepath,
            line=line_num,
            message="Bare `except:` silently swallows all exceptions — errors become invisible",
            effort="hours",
        ))

    # Blocking long sleeps
    for i, line in enumerate(lines, 1):
        m = SLEEP_LONGWAIT.search(line)
        if m and float(m.group(1)) > 5:
            items.append(DebtItem(
                category="OBSERVABILITY",
                priority="medium",
                filepath=filepath,
                line=i,
                message=f"Long blocking `time.sleep({m.group(1)})` — prefer event-driven waits, queues, or backoff",
                effort="hours",
            ))

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return items, imported_modules

    # Collect imports for circular dependency detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        branches = _count_function_branches(node)
        if branches > 15:
            items.append(DebtItem(
                category="COMPLEXITY",
                priority="high",
                filepath=filepath,
                line=node.lineno,
                message=f"`{node.name}()` has high complexity (~{branches} branches) — hard to test and understand",
                effort="hours",
            ))
        elif branches > 10:
            items.append(DebtItem(
                category="COMPLEXITY",
                priority="medium",
                filepath=filepath,
                line=node.lineno,
                message=f"`{node.name}()` has moderate complexity (~{branches} branches) — consider splitting",
                effort="hours",
            ))

        # Long functions
        if getattr(node, 'end_lineno', None):
            func_len = node.end_lineno - node.lineno
            if func_len > 100:
                items.append(DebtItem(
                    category="COMPLEXITY",
                    priority="high",
                    filepath=filepath,
                    line=node.lineno,
                    message=f"`{node.name}()` is {func_len} lines — very likely doing too much",
                    effort="days",
                ))
            elif func_len > 50:
                items.append(DebtItem(
                    category="COMPLEXITY",
                    priority="medium",
                    filepath=filepath,
                    line=node.lineno,
                    message=f"`{node.name}()` is {func_len} lines — consider splitting for readability",
                    effort="hours",
                ))

        # Missing docstrings on complex public functions
        is_public = not node.name.startswith('_')
        has_docstring = bool(ast.get_docstring(node))
        if is_public and not has_docstring and branches > 3:
            items.append(DebtItem(
                category="DOCUMENTATION",
                priority="low",
                filepath=filepath,
                line=node.lineno,
                message=f"Public function `{node.name}()` with complex logic has no docstring",
                effort="minutes",
            ))

    # Class-level: large classes (God object signal — count direct methods only)
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        if len(methods) > 20:
            items.append(DebtItem(
                category="COUPLING",
                priority="high",
                filepath=filepath,
                line=node.lineno,
                message=f"Class `{node.name}` has {len(methods)} methods — possible God Object, consider decomposing",
                effort="days",
            ))

    return items, imported_modules


# ─── Cross-File Scanners (Duplication, Coupling, Testing) ─────────────────────

def _detect_duplication(file_lines_map: Dict[str, List[str]], window_size: int = 6) -> List[DebtItem]:
    """Detect repeated non-trivial code blocks across scanned files."""
    items: List[DebtItem] = []
    block_occurrences: Dict[str, List[Tuple[str, int]]] = defaultdict(list)

    for filepath, lines in file_lines_map.items():
        # Filter to meaningful code lines (ignore empty, comment, import, and pure-brace lines)
        meaningful: List[Tuple[int, str]] = []
        for idx, raw in enumerate(lines, 1):
            stripped = raw.strip()
            if (
                not stripped
                or len(stripped) < 12
                or stripped.startswith(('#', '//', '/*', '*', 'import ', 'from ', 'using ', 'package '))
                or stripped in {'{', '}', ');', '},', '],', 'else:', 'try:', 'finally:'}
            ):
                continue
            meaningful.append((idx, re.sub(r'\s+', ' ', stripped)))

        if len(meaningful) < window_size:
            continue

        seen_in_file: Set[str] = set()
        for i in range(0, len(meaningful) - window_size + 1):
            chunk = "\n".join(text for _, text in meaningful[i:i + window_size])
            digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:16]
            if digest in seen_in_file:
                continue
            seen_in_file.add(digest)
            block_occurrences[digest].append((filepath, meaningful[i][0]))

    reported_files: Set[Tuple[str, str]] = set()
    for locations in block_occurrences.values():
        if len(locations) < 2:
            continue
        first_file, first_line = locations[0]
        second_file, second_line = locations[1]
        pair_key = (first_file, second_file)
        if pair_key in reported_files:
            continue
        reported_files.add(pair_key)
        items.append(DebtItem(
            category="DUPLICATION",
            priority="medium",
            filepath=second_file,
            line=second_line,
            message=f"Repeated {window_size}+ line code block also seen in `{first_file}:{first_line}` — consider extracting after 3 occurrences",
            effort="hours",
        ))

    return items


def _detect_circular_imports(
    root_dir: str,
    py_imports: Dict[str, Set[str]],
) -> List[DebtItem]:
    """Detect direct/indirect circular imports among scanned Python modules."""
    module_to_path: Dict[str, str] = {}
    path_to_module: Dict[str, str] = {}
    root_path = Path(root_dir).resolve()

    for filepath in py_imports:
        rel = Path(filepath).resolve().relative_to(root_path)
        parts = list(rel.with_suffix("").parts)
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        if not parts:
            continue
        mod_name = ".".join(parts)
        module_to_path[mod_name] = filepath
        path_to_module[filepath] = mod_name

    # Build adjacency graph of internal modules
    graph: Dict[str, Set[str]] = defaultdict(set)
    for filepath, imports in py_imports.items():
        src = path_to_module.get(filepath)
        if not src:
            continue
        src_pkg = src.rsplit(".", 1)[0] if "." in src else ""
        for imp in imports:
            if imp in module_to_path and imp != src:
                graph[src].add(imp)
                continue
            if src_pkg:
                sibling = f"{src_pkg}.{imp}"
                if sibling in module_to_path and sibling != src:
                    graph[src].add(sibling)
                    continue
            # Match unambiguous suffix for src/ or sub-package layouts
            suffix_matches = [
                c for c in module_to_path
                if c != src and c.endswith(f".{imp}")
            ]
            if len(suffix_matches) == 1:
                graph[src].add(suffix_matches[0])

    items: List[DebtItem] = []
    visited: Set[str] = set()
    reported_cycles: Set[frozenset] = set()

    def dfs(node: str, stack: List[str], in_stack: Set[str]) -> None:
        visited.add(node)
        stack.append(node)
        in_stack.add(node)
        for neighbor in graph.get(node, ()):
            if neighbor in in_stack:
                cycle = stack[stack.index(neighbor):]
                cycle_key = frozenset(cycle)
                if cycle_key not in reported_cycles:
                    reported_cycles.add(cycle_key)
                    chain = " -> ".join(cycle + [neighbor])
                    items.append(DebtItem(
                        category="COUPLING",
                        priority="high",
                        filepath=module_to_path[cycle[0]],
                        line=None,
                        message=f"Circular Python import cycle detected: {chain}",
                        effort="hours",
                    ))
            elif neighbor not in visited:
                dfs(neighbor, stack, in_stack)
        stack.pop()
        in_stack.remove(node)

    for mod in list(graph.keys()):
        if mod not in visited:
            dfs(mod, [], set())

    return items


# ─── Directory Scanner ────────────────────────────────────────────────────────

SUPPORTED_EXTENSIONS: Set[str] = {
    '.py', '.js', '.jsx', '.ts', '.tsx', '.go', '.rb', '.java', '.cs', '.rs', '.kt',
}
EXCLUDE_DIRS: Set[str] = {
    'node_modules', '.git', '__pycache__', '.venv', 'venv', 'vendor', 'dist', 'build', 'target',
}


def scan_directory(root_dir: str, exclude: Optional[List[str]] = None, top_n: Optional[int] = None) -> AuditReport:
    report = AuditReport(root_dir=root_dir)
    normalized_excludes = {
        e.strip().rstrip('/\\')
        for e in (exclude or [])
        if e and e.strip().rstrip('/\\')
    }
    exclude_set = EXCLUDE_DIRS | normalized_excludes

    file_lines_map: Dict[str, List[str]] = {}
    py_imports: Dict[str, Set[str]] = {}
    non_test_files = 0
    test_files = 0

    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Prune excluded directories (matches directory basename or relative path)
        pruned = []
        for d in dirnames:
            rel_d = os.path.relpath(os.path.join(dirpath, d), root_dir).rstrip('/\\')
            if d in exclude_set or rel_d in exclude_set:
                continue
            pruned.append(d)
        dirnames[:] = pruned

        for filename in filenames:
            ext = Path(filename).suffix
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            filepath = os.path.join(dirpath, filename)

            try:
                with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
            except (IOError, OSError):
                continue

            lines = content.splitlines()
            report.files_scanned += 1
            report.total_lines += len(lines)
            file_lines_map[filepath] = lines

            if _is_test_file(filepath):
                test_files += 1
            else:
                non_test_files += 1

            # Generic checks for all files
            report.items.extend(scan_file_generic(filepath, content, lines))

            # Language-specific checks
            if ext == '.py':
                py_items, imports = scan_python_file(filepath, content, lines)
                report.items.extend(py_items)
                py_imports[filepath] = imports

    # Cross-file checks: duplication, circular imports, test presence
    report.items.extend(_detect_duplication(file_lines_map))
    report.items.extend(_detect_circular_imports(root_dir, py_imports))

    if non_test_files >= 3 and test_files == 0:
        report.items.append(DebtItem(
            category="TESTING",
            priority="high",
            filepath=root_dir,
            line=None,
            message=f"Scanned {non_test_files} source files with 0 test files found in `{root_dir}` — add unit/integration tests",
            effort="days",
        ))

    # Sort by priority then category
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    report.items.sort(key=lambda x: (priority_order.get(x.priority, 99), x.category, x.filepath, x.line or 0))

    if top_n:
        report.items = report.items[:top_n]

    return report


# ─── Output Formatters ────────────────────────────────────────────────────────

PRIORITY_EMOJI = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}


def print_report(report: AuditReport):
    print(f"\n{'='*70}")
    print(f"Technical Debt Audit: {report.root_dir}")
    print(f"{'='*70}")
    print(f"Files scanned: {report.files_scanned:,}   Total lines: {report.total_lines:,}")
    print(f"Issues found:  {len(report.items):,}\n")

    by_cat = report.by_category()
    by_pri = report.by_priority()

    print("By category:")
    for cat, items in sorted(by_cat.items()):
        counts = defaultdict(int)
        for item in items:
            counts[item.priority] += 1
        summary = "  ".join(f"{PRIORITY_EMOJI[p]}{counts[p]}" for p in ["critical", "high", "medium", "low"] if counts[p])
        print(f"  {cat:<16} {len(items):>3}  {summary}")

    print()
    for priority in ["critical", "high", "medium", "low"]:
        items = by_pri.get(priority, [])
        if not items:
            continue

        emoji = PRIORITY_EMOJI[priority]
        print(f"\n{emoji} {priority.upper()} ({len(items)} items)")
        print("-" * 60)

        for item in items:
            loc = f":{item.line}" if item.line else ""
            print(f"  [{item.category}] {item.filepath}{loc}")
            print(f"    {item.message}")
            print(f"    Effort: ~{item.effort}")

    critical_count = len(by_pri.get("critical", []))
    high_count = len(by_pri.get("high", []))

    print(f"\n{'='*70}")
    if critical_count > 0:
        print(f"⛔ {critical_count} CRITICAL issues require immediate attention.")
    elif high_count > 0:
        print(f"⚠️  {high_count} high-priority issues worth addressing soon.")
    else:
        print("✅ No critical or high-priority debt detected.")

    print("\nRecommendation: Address critical issues immediately. Schedule high-priority")
    print("items in the next 2 sprints. Track medium/low items in your backlog.")


def print_json_report(report: AuditReport):
    output = {
        "root_dir": report.root_dir,
        "files_scanned": report.files_scanned,
        "total_lines": report.total_lines,
        "summary": {
            "total": len(report.items),
            "critical": len([i for i in report.items if i.priority == "critical"]),
            "high": len([i for i in report.items if i.priority == "high"]),
            "medium": len([i for i in report.items if i.priority == "medium"]),
            "low": len([i for i in report.items if i.priority == "low"]),
        },
        "items": [item.as_dict() for item in report.items],
    }
    print(json.dumps(output, indent=2))


# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Technical debt audit — scan a codebase for debt indicators"
    )
    parser.add_argument("--dir", default=".", help="Directory to scan (default: current)")
    parser.add_argument("--exclude", nargs="*", default=[], help="Additional directories to exclude")
    parser.add_argument("--top", type=int, help="Show only the top N issues")
    parser.add_argument("--json", action="store_true", help="Output JSON")

    args = parser.parse_args()

    if not os.path.isdir(args.dir):
        print(f"Error: '{args.dir}' is not a directory.", file=sys.stderr)
        sys.exit(1)

    print(f"Scanning {args.dir}...", file=sys.stderr)
    report = scan_directory(args.dir, exclude=args.exclude, top_n=args.top)

    if args.json:
        print_json_report(report)
    else:
        print_report(report)


if __name__ == "__main__":
    main()
