#!/usr/bin/env python3
"""
design_audit.py - SaaS UI/UX Design Auditor

Scans HTML/CSS/JSX/TSX/Vue/Svelte files for AI slop patterns, WCAG 2.2 accessibility
issues, and UX anti-patterns. Produces a prioritized report with concrete fixes.

Usage:
    python design_audit.py <path>           # audit single file
    python design_audit.py <directory>      # audit entire directory
    python design_audit.py <path> --json    # output JSON report
    python design_audit.py <path> --strict  # exit 1 if critical/high issues found
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


# ─────────────────────────────────────────
# Issue definitions
# ─────────────────────────────────────────

@dataclass
class Issue:
    priority: str       # critical | high | medium | low
    category: str       # typography | color | layout | ux | accessibility | motion
    message: str
    fix: str
    line: Optional[int] = None
    evidence: Optional[str] = None


@dataclass
class AuditResult:
    filepath: str
    issues: List[Issue] = field(default_factory=list)

    @property
    def critical(self): return [i for i in self.issues if i.priority == "critical"]
    @property
    def high(self): return [i for i in self.issues if i.priority == "high"]
    @property
    def medium(self): return [i for i in self.issues if i.priority == "medium"]
    @property
    def low(self): return [i for i in self.issues if i.priority == "low"]

    @property
    def score(self):
        weights = {"critical": 10, "high": 4, "medium": 2, "low": 1}
        penalty = sum(weights[i.priority] for i in self.issues)
        return max(0, 100 - penalty)


# ─────────────────────────────────────────
# Helper conditions
# ─────────────────────────────────────────

def _enclosing_tag(content: str, start: int, end: int) -> str:
    tag_start = content.rfind("<", 0, start)
    if tag_start == -1:
        return content[max(0, start - 60):min(len(content), end + 60)]
    tag_end = content.find(">", end)
    if tag_end == -1:
        tag_end = min(len(content), end + 200)
    return content[tag_start:tag_end + 1]


def _is_missing_label_for_placeholder(m: re.Match, content: str) -> bool:
    tag = _enclosing_tag(content, m.start(), m.end())
    if re.search(r'\b(?:aria-label|aria-labelledby)\s*=', tag, re.IGNORECASE):
        return False
    # Check if an id= matches a <label for/htmlFor="id"> nearby
    id_match = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', tag)
    if id_match:
        fid = re.escape(id_match.group(1))
        if re.search(rf'\b(?:for|htmlFor)\s*=\s*["\']{fid}["\']', content):
            return False
    # Check for wrapping or immediately preceding <label>
    before = content[max(0, m.start() - 300):m.start()]
    return "<label" not in before.lower()


def _is_unsafe_outline_removal(m: re.Match, content: str) -> bool:
    """Flag outline: none/0 unless a visible focus-visible ring or custom box-shadow/outline replaces it."""
    # Find enclosing CSS rule block
    block_start = content.rfind("{", 0, m.start())
    block_end = content.find("}", m.end())
    if block_start == -1 or block_end == -1:
        return True
    selector_start = max(content.rfind("}", 0, block_start), content.rfind("\n", 0, block_start))
    selector = content[selector_start + 1:block_start].strip()
    block_body = content[block_start:block_end + 1]

    # If the rule itself sets a visible box-shadow focus ring on :focus / :focus-visible, allow it
    if re.search(r':focus(?:-visible)?\b', selector) and re.search(r'box-shadow\s*:', block_body):
        return False
    # If this is base element styling (not :focus), allow outline: none ONLY when a matching :focus-visible/:focus rule exists
    if not re.search(r':focus', selector):
        if re.search(r':focus(?:-visible)?\s*\{[^}]*(?:box-shadow|outline\s*:\s*[1-9])', content):
            return False
    return True


def _is_img_missing_alt(m: re.Match, _content: str) -> bool:
    tag = m.group(0)
    return not bool(re.search(r'\balt\s*=', tag, re.IGNORECASE))


def _is_svg_missing_a11y(m: re.Match, content: str) -> bool:
    tag = m.group(0)
    if re.search(r'\baria-hidden\s*=\s*(?:["\']true["\']|\{\s*true\s*\})', tag, re.IGNORECASE):
        return False
    if re.search(r'\b(?:aria-label|aria-labelledby)\s*=', tag, re.IGNORECASE):
        return False
    if re.search(r'\brole\s*=\s*["\'](?:presentation|none)["\']', tag, re.IGNORECASE):
        return False
    # Check if SVG contains an accessible <title> child
    close_idx = content.find("</svg>", m.end())
    if close_idx != -1 and "<title" in content[m.end():close_idx].lower():
        return False
    return True


def _is_non_interactive_click(m: re.Match, content: str) -> bool:
    tag = _enclosing_tag(content, m.start(), m.end())
    tag_name_match = re.match(r'<\s*([A-Za-z][A-Za-z0-9._-]*)', tag)
    if not tag_name_match:
        return False
    tag_name = tag_name_match.group(1)
    # Native interactive HTML elements and custom PascalCase React/Vue components are fine
    if tag_name.lower() in {"button", "a", "input", "select", "textarea", "summary", "option", "dialog", "label"}:
        return False
    if tag_name[0].isupper():
        return False
    # If role="button"/"link"/"menuitem"/"option"/"tab" + tabIndex is present, allow
    if re.search(r'\brole\s*=\s*["\'](?:button|link|menuitem|option|tab|checkbox|switch)["\']', tag, re.IGNORECASE):
        return False
    return True


def _is_css_token_definition(m: re.Match, content: str) -> bool:
    """Return True if match sits on a CSS custom property declaration line (--token: value;)."""
    line_start = content.rfind("\n", 0, m.start()) + 1
    line_prefix = content[line_start:m.start()]
    return bool(re.match(r'\s*--[a-zA-Z0-9_-]+\s*:', line_prefix))


def _is_raw_inter_primary(m: re.Match, content: str) -> bool:
    if _is_css_token_definition(m, content):
        return False
    # Flag only when Inter is the PRIMARY (first) font in a font-family list
    line_start = content.rfind("\n", 0, m.start()) + 1
    line_end = content.find("\n", m.end())
    if line_end == -1:
        line_end = len(content)
    line = content[line_start:line_end]
    return bool(re.search(r'font-family\s*:\s*["\']?Inter\b', line, re.IGNORECASE))


def _is_raw_purple_default(m: re.Match, content: str) -> bool:
    # Skip design token definitions (intentional brand tokens)
    return not _is_css_token_definition(m, content)


def _is_raw_pure_white_surface(m: re.Match, content: str) -> bool:
    if _is_css_token_definition(m, content):
        return False
    # Ignore pure white inside explicit button text or print media
    block_start = content.rfind("{", 0, m.start())
    if block_start == -1:
        return True
    selector_start = max(content.rfind("}", 0, block_start), content.rfind("\n", 0, block_start))
    selector = content[selector_start + 1:block_start].strip().lower()
    # Flag page/body/root/main pure white surfaces rather than intentional elevated cards
    return bool(re.search(r'\b(?:html|body|:root|main|\.app|\.page)\b', selector))


# ─────────────────────────────────────────
# Audit rules
# ─────────────────────────────────────────

RULES = [
    # ── Accessibility (Critical) ──
    {
        "priority": "critical",
        "category": "accessibility",
        "pattern": r'placeholder\s*=\s*["\'][^"\']{3,}["\']',
        "condition": _is_missing_label_for_placeholder,
        "message": "Input may be using placeholder as its only label",
        "fix": "Add a visible <label> (or aria-label for search bars). Placeholders disappear on input and fail accessibility.",
    },
    {
        "priority": "critical",
        "category": "accessibility",
        "pattern": r'outline\s*:\s*(?:0|none)\b',
        "condition": _is_unsafe_outline_removal,
        "message": "Focus outline removed without a visible replacement",
        "fix": "Never hide keyboard focus. Use ':focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: 2px; }' (or 'outline: 2px solid transparent' + box-shadow for forced-colors mode).",
    },
    {
        "priority": "critical",
        "category": "accessibility",
        "pattern": r'<img\b[^>]*>',
        "condition": _is_img_missing_alt,
        "message": "<img> element missing alt attribute",
        "fix": "Add alt='descriptive text' for meaningful images, or alt='' for purely decorative images.",
    },
    {
        "priority": "high",
        "category": "accessibility",
        "pattern": r'<svg\b[^>]*>',
        "condition": _is_svg_missing_a11y,
        "message": "<svg> missing accessibility attribute (aria-hidden or aria-label)",
        "fix": "Add aria-hidden='true' on decorative icons, or role='img' + aria-label='...' (or <title>) on meaningful graphics. Never use alt on <svg>.",
    },
    {
        "priority": "critical",
        "category": "accessibility",
        "pattern": r'\bon(?:click|Click|keydown|KeyDown)\s*=\s*(?:["\'][^"\']*["\']|\{[^}]+\})',
        "condition": _is_non_interactive_click,
        "message": "Click/keyboard handler attached to a non-interactive element (e.g., <div>/<span>)",
        "fix": "Use native <button type='button'> or <a href='...'> for interactive actions to get keyboard, focus, and screen reader support automatically.",
    },

    # ── AI Slop: Typography (High/Medium) ──
    {
        "priority": "high",
        "category": "typography",
        "pattern": r"""font-family\s*:\s*['"]?Inter['"]?""",
        "condition": _is_raw_inter_primary,
        "message": "Inter set as sole/primary font — generic AI default",
        "fix": "Choose an intentional typeface pairing (e.g., Plus Jakarta Sans, IBM Plex Sans, Bricolage Grotesque, Instrument Serif). See references/aesthetic-systems.md.",
    },
    {
        "priority": "medium",
        "category": "typography",
        "pattern": r"""font-family\s*:\s*['"]?(?:Roboto|Open Sans|Lato|Nunito)\b""",
        "message": "Generic default web font detected",
        "fix": "Choose a typeface aligned with your product's aesthetic system.",
    },
    {
        "priority": "medium",
        "category": "typography",
        "pattern": r'font-weight\s*:\s*[45]00\b',
        "count_threshold": 5,
        "per_file": True,
        "message": "Mid-range font weights dominating (400-500 only)",
        "fix": "Introduce hierarchy with clear weight contrast (e.g., 600-800 for headings vs 400 for body).",
    },
    {
        "priority": "low",
        "category": "typography",
        "pattern": r'text-transform\s*:\s*uppercase',
        "count_threshold": 3,
        "message": "Repeated all-caps styling detected",
        "fix": "Use uppercase sparingly for tiny metadata/eyebrows only; sentence case reads faster in SaaS UIs.",
    },

    # ── AI Slop: Color (High/Medium) ──
    {
        "priority": "high",
        "category": "color",
        "pattern": r'(?:#6366f1|#4f46e5|#7c3aed|#8b5cf6|rgb\(\s*99[,\s]+102[,\s]+241|rgb\(\s*124[,\s]+58[,\s]+237)',
        "condition": _is_raw_purple_default,
        "message": "Hardcoded indigo/violet default color detected outside design tokens",
        "fix": "Use semantic CSS custom properties (--color-accent) with an intentional brand color.",
    },
    {
        "priority": "medium",
        "category": "color",
        "pattern": r'background(?:-color)?\s*:\s*(?:#fff(?:fff)?|white)\b',
        "condition": _is_raw_pure_white_surface,
        "message": "Pure white (#ffffff) page background — flat and harsh",
        "fix": "Use a semantic off-white surface token (--color-bg-base: #faf8f4 or #f8fafc) and reserve pure white for elevated cards if needed.",
    },
    {
        "priority": "medium",
        "category": "color",
        "pattern": r'(?:background|background-image)\s*:\s*linear-gradient\([^)]*(?:#[0-9a-f]{3,6}[^)]*){3,}',
        "message": "Multi-stop rainbow gradient detected",
        "fix": "Limit gradients to 2 subtle stops or use flat OKLCH surfaces.",
    },

    # ── AI Slop: Layout (Medium/Low) ──
    {
        "priority": "medium",
        "category": "layout",
        "pattern": r'(?:class|className)\s*=\s*["\'][^"\']*(?:grid-cols-3|three-col)[^"\']*["\']',
        "message": "3-column equal grid detected — overused AI layout pattern",
        "fix": "Consider an editorial split, proportional grid, or specification list that matches actual content hierarchy.",
    },
    {
        "priority": "low",
        "category": "layout",
        "pattern": r'border-radius\s*:\s*(?:9999px|999px|50px)',
        "count_threshold": 4,
        "message": "Pill border-radius repeated broadly across components",
        "fix": "Reserve pill radius (--radius-full) for badges/toggles; use consistent --radius-md/lg tokens for buttons and cards.",
    },
    {
        "priority": "medium",
        "category": "layout",
        "pattern": r'box-shadow\s*:\s*0\s+\d+px\s+\d+px\s+\d+px\s+rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*0\.\d+\s*\)',
        "count_threshold": 5,
        "per_file": True,
        "message": "Hardcoded box-shadow repeated many times",
        "fix": "Centralize elevation in CSS tokens (--shadow-sm, --shadow-md, --shadow-lg).",
    },

    # ── UX Anti-patterns & WCAG 2.2 (High/Medium) ──
    {
        "priority": "high",
        "category": "ux",
        "pattern": r'<input\b[^>]+type\s*=\s*["\'](?:text|email|search|password)["\'][^>]*>',
        "condition": lambda m, content: (
            not re.search(r'\b(?:aria-label|aria-labelledby)\s*=', m.group(0), re.IGNORECASE)
            and '<label' not in content[max(0, m.start() - 500):m.start()].lower()
        ),
        "message": "Text input without associated <label> or aria-label",
        "fix": "Pair every input with a visible <label for='...'> (or aria-label for standalone search bars).",
    },
    {
        "priority": "high",
        "category": "ux",
        "pattern": r'<select\b[^>]*>',
        "condition": lambda m, content: (
            'searchable' not in content[m.start():m.start() + 500].lower()
            and len(re.findall(r'<option\b', content[m.start():m.start() + 1500], re.IGNORECASE)) > 8
        ),
        "message": "Long <select> dropdown (8+ options) without search/filter",
        "fix": "Replace long selects (>8 options) with a searchable combobox.",
    },
    {
        "priority": "medium",
        "category": "ux",
        "pattern": r'<(?:button|input)\b[^>]*(?:\bdisabled\b|aria-disabled\s*=\s*["\']true["\'])[^>]*>',
        "condition": lambda m, content: (
            'title=' not in m.group(0).lower()
            and 'aria-describedby=' not in m.group(0).lower()
            and 'aria-busy=' not in m.group(0).lower()
        ),
        "message": "Disabled control lacks an explanation (title or aria-describedby)",
        "fix": "Explain why a control is disabled via title or aria-describedby helper text.",
    },
    {
        "priority": "medium",
        "category": "ux",
        "pattern": r'onmouseover|:hover[^{]*\{[^}]*(?:dropdown|menu|submenu)',
        "message": "Hover-triggered dropdown/menu detected",
        "fix": "Use click-triggered menus or the native HTML Popover API so keyboard and touch users can operate them.",
    },
    {
        "priority": "high",
        "category": "accessibility",
        "pattern": r'onPaste\s*=\s*\{[^}]*preventDefault|onpaste\s*=\s*["\'][^"\']*return\s+false',
        "message": "Blocking paste on form inputs violates WCAG 2.2 (3.3.8 Accessible Authentication)",
        "fix": "Never block paste on password or OTP fields — password managers rely on paste.",
    },

    # ── Motion (Low/Medium) ──
    {
        "priority": "medium",
        "category": "motion",
        "pattern": r'animation[^;]+(?:bounce|shake|wobble|rubber|elastic)',
        "message": "Playful/bouncy animation in potential production UI",
        "fix": "Use subtle spring easing (--ease-expo-out / --ease-bounce) and reserve strong motion for rare delight moments.",
    },
    {
        "priority": "low",
        "category": "motion",
        "pattern": r'transition\s*:\s*all\b',
        "message": "'transition: all' animates layout properties unexpectedly",
        "fix": "Transition only specific properties: e.g., 'transition: background-color 120ms ease, transform 120ms ease, opacity 120ms ease'.",
    },
    {
        "priority": "medium",
        "category": "motion",
        "pattern": r'@keyframes|animation\s*:',
        "condition": lambda m, content: 'prefers-reduced-motion' not in content,
        "per_file": True,
        "message": "Animations defined without a @media (prefers-reduced-motion: reduce) fallback",
        "fix": "Add @media (prefers-reduced-motion: reduce) to disable or simplify animations for motion-sensitive users.",
    },
]


# ─────────────────────────────────────────
# Audit engine
# ─────────────────────────────────────────

def audit_file(filepath: Path) -> AuditResult:
    result = AuditResult(filepath=str(filepath))

    try:
        content = filepath.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        result.issues.append(Issue(
            priority="critical",
            category="system",
            message=f"Could not read file: {e}",
            fix="Ensure the file is readable and UTF-8 encoded.",
        ))
        return result

    lines = content.split("\n")

    for rule in RULES:
        pattern = rule["pattern"]
        try:
            matches = list(re.finditer(pattern, content, re.IGNORECASE))
        except re.error:
            continue

        condition = rule.get("condition")
        if condition:
            matches = [m for m in matches if condition(m, content)]

        threshold = rule.get("count_threshold", 1)
        if len(matches) < threshold:
            continue

        limit = 1 if rule.get("per_file") else 3
        for match in matches[:limit]:
            line_num = content[:match.start()].count("\n") + 1
            evidence = lines[line_num - 1].strip() if line_num <= len(lines) else None

            result.issues.append(Issue(
                priority=rule["priority"],
                category=rule["category"],
                message=rule["message"],
                fix=rule["fix"],
                line=line_num,
                evidence=evidence[:120] if evidence else None,
            ))

    return result


def audit_path(path: Path) -> List[AuditResult]:
    extensions = {".html", ".css", ".jsx", ".tsx", ".ts", ".js", ".svelte", ".vue"}
    skip_dirs = {"node_modules", ".git", "dist", "build", ".next", "__pycache__", "vendor"}

    results = []
    if path.is_file():
        if path.suffix in extensions:
            results.append(audit_file(path))
    elif path.is_dir():
        for f in sorted(path.rglob("*")):
            if any(skip in f.parts for skip in skip_dirs):
                continue
            if f.is_file() and f.suffix in extensions:
                results.append(audit_file(f))
    return results


# ─────────────────────────────────────────
# Reporting
# ─────────────────────────────────────────

PRIORITY_COLORS = {
    "critical": "\033[91m",
    "high":     "\033[93m",
    "medium":   "\033[94m",
    "low":      "\033[90m",
}
RESET = "\033[0m"
BOLD = "\033[1m"


def print_report(results: List[AuditResult]):
    total_issues = sum(len(r.issues) for r in results)
    total_critical = sum(len(r.critical) for r in results)
    total_high = sum(len(r.high) for r in results)

    print(f"\n{BOLD}{'━' * 60}{RESET}")
    print(f"{BOLD}  SaaS UI/UX Design Audit Report{RESET}")
    print(f"{'━' * 60}\n")

    for result in results:
        if not result.issues:
            print(f"  ✅ {result.filepath} — No issues found (100/100)")
            continue

        print(f"\n{BOLD}📄 {result.filepath}{RESET} (score: {result.score}/100)")
        print(f"   {'─' * 50}")

        for priority in ["critical", "high", "medium", "low"]:
            issues = [i for i in result.issues if i.priority == priority]
            if not issues:
                continue
            color = PRIORITY_COLORS[priority]
            label = priority.upper().ljust(8)
            for issue in issues:
                print(f"\n   {color}{BOLD}[{label}]{RESET} {issue.category.upper()}")
                print(f"   {BOLD}Problem{RESET}: {issue.message}")
                if issue.line:
                    print(f"   {BOLD}Line{RESET}:    {issue.line}")
                if issue.evidence:
                    print(f"   {BOLD}Found{RESET}:   {issue.evidence}")
                print(f"   {BOLD}Fix{RESET}:     {issue.fix}")

    print(f"\n{'━' * 60}")
    print(f"{BOLD}  Summary{RESET}")
    print(f"{'━' * 60}")
    print(f"  Files audited: {len(results)}")
    print(f"  Total issues:  {total_issues}")
    print(
        f"  {PRIORITY_COLORS['critical']}Critical: {total_critical}{RESET}  "
        f"{PRIORITY_COLORS['high']}High: {total_high}{RESET}  "
        f"{PRIORITY_COLORS['medium']}Medium: {sum(len(r.medium) for r in results)}{RESET}  "
        f"{PRIORITY_COLORS['low']}Low: {sum(len(r.low) for r in results)}{RESET}"
    )

    avg_score = sum(r.score for r in results) / len(results) if results else 100
    grade = "A" if avg_score >= 90 else "B" if avg_score >= 75 else "C" if avg_score >= 60 else "D"
    print(f"\n  {BOLD}Average Score: {avg_score:.0f}/100 ({grade}){RESET}")

    if total_critical > 0:
        print(f"\n  {PRIORITY_COLORS['critical']}{BOLD}⚠ {total_critical} CRITICAL issues must be fixed immediately{RESET}")

    print(f"{'━' * 60}\n")


def json_report(results: List[AuditResult]) -> dict:
    return {
        "summary": {
            "files_audited": len(results),
            "total_issues": sum(len(r.issues) for r in results),
            "critical": sum(len(r.critical) for r in results),
            "high": sum(len(r.high) for r in results),
            "medium": sum(len(r.medium) for r in results),
            "low": sum(len(r.low) for r in results),
            "average_score": round(sum(r.score for r in results) / len(results), 1) if results else 100,
        },
        "files": [
            {
                "path": r.filepath,
                "score": r.score,
                "issues": [
                    {
                        "priority": i.priority,
                        "category": i.category,
                        "message": i.message,
                        "fix": i.fix,
                        "line": i.line,
                        "evidence": i.evidence,
                    }
                    for i in r.issues
                ],
            }
            for r in results
        ],
    }


# ─────────────────────────────────────────
# CLI Entry point
# ─────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Audit SaaS UI files for AI slop patterns, WCAG 2.2 issues, and UX anti-patterns"
    )
    parser.add_argument("path", help="File or directory to audit")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if critical/high issues found")
    args = parser.parse_args()

    path = Path(args.path)
    if not path.exists():
        print(f"Error: Path '{path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    results = audit_path(path)
    if not results:
        if args.json:
            print(json.dumps(json_report([]), indent=2))
        else:
            print("No auditable files found (looking for .html, .css, .jsx, .tsx, .js, .svelte, .vue)")
        sys.exit(0)

    if args.json:
        print(json.dumps(json_report(results), indent=2))
    else:
        print_report(results)

    total_critical = sum(len(r.critical) for r in results)
    total_high = sum(len(r.high) for r in results)
    if args.strict and (total_critical > 0 or total_high > 0):
        sys.exit(1)


if __name__ == "__main__":
    main()
