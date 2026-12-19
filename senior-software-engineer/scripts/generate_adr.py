#!/usr/bin/env python3
"""
generate_adr.py — Generate a pre-filled Architecture Decision Record (ADR)

Usage:
    python3 generate_adr.py --title "Use PostgreSQL as primary database" \
                             --context "We need a relational database for user data" \
                             --decision "Use PostgreSQL 17 on AWS RDS" \
                             --status Accepted \
                             --output docs/adr/

    python3 generate_adr.py --interactive

The script:
  1. Determines the next ADR number by scanning the output directory
  2. Scaffolds a complete ADR template pre-filled with provided values
  3. Writes it to the correct filename in the ADR directory
  4. Updates (or creates) the ADR index README.md without corrupting footers
"""

import argparse
import os
import re
import sys
from datetime import date


def find_next_adr_number(adr_dir: str) -> int:
    """Scan directory for existing ADRs and return the next available number."""
    if not os.path.exists(adr_dir):
        return 1

    max_num = 0
    pattern = re.compile(r'^ADR-(\d+)-', re.IGNORECASE)

    for filename in os.listdir(adr_dir):
        match = pattern.match(filename)
        if match:
            num = int(match.group(1))
            max_num = max(max_num, num)

    return max_num + 1


def slugify(title: str) -> str:
    """Convert a title to a filename-safe slug."""
    slug = title.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'\s+', '-', slug.strip())
    slug = re.sub(r'-+', '-', slug)
    return slug or "decision"


def generate_adr_content(
    number: int,
    title: str,
    context: str = "",
    decision: str = "",
    decision_makers: str = "Engineering team",
    status: str = "Proposed",
) -> str:
    """Generate the full ADR markdown content."""
    today = date.today().strftime("%Y-%m-%d")
    padded_num = str(number).zfill(3)

    return f"""# ADR-{padded_num}: {title}

## Status

{status}

## Date

{today}

## Decision Makers

{decision_makers}

## Context

{context if context else "[Describe the problem, constraints, and forces at play. What would happen if no decision were made? Write this so someone not in any meetings can understand why this decision was needed.]"}

## Decision

{decision if decision else "[State the decision clearly and directly. Not 'we considered several options' — state the actual choice.]"}

## Alternatives Considered

### Option A: [Name]
**Description:** [What is this option?]
**Pros:** [Why might someone choose this?]
**Cons:** [Why was it rejected?]

### Option B: [Name]
**Description:** [What is this option?]
**Pros:** [Why might someone choose this?]
**Cons:** [Why was it rejected?]

### Option C (Chosen): [Name]
**Description:** [What is this option?]
**Pros:** [Why was this chosen?]
**Cons:** [What are the known downsides?]

## Consequences

### Positive
- [What becomes better, easier, or possible because of this decision?]

### Negative
- [What becomes harder or more constrained because of this decision?]

### Risks
- [What could go wrong? What assumptions could be violated?]

## Related ADRs

- [Link to related ADRs, if any]
"""


def update_index(adr_dir: str, number: int, title: str, status: str, today: str):
    """Create or update the ADR index README safely inside the Markdown table."""
    index_path = os.path.join(adr_dir, "README.md")
    padded_num = str(number).zfill(3)
    slug = slugify(title)
    filename = f"ADR-{padded_num}-{slug}.md"
    safe_title = title.replace("|", "\\|")
    safe_status = status.replace("|", "\\|")
    new_row = f"| [ADR-{padded_num}]({filename}) | {safe_title} | {safe_status} | {today} |"

    if os.path.exists(index_path):
        with open(index_path, 'r', encoding='utf-8') as f:
            existing_lines = f.read().splitlines()

        # Find the last row of the Markdown table so trailing footers are preserved
        last_table_idx = -1
        for idx, line in enumerate(existing_lines):
            if line.lstrip().startswith("|"):
                last_table_idx = idx

        if last_table_idx >= 0:
            updated_lines = (
                existing_lines[:last_table_idx + 1]
                + [new_row]
                + existing_lines[last_table_idx + 1:]
            )
            content = "\n".join(updated_lines).rstrip() + "\n"
        else:
            table_block = (
                "\n| # | Title | Status | Date |\n"
                "|---|---|---|---|\n"
                f"{new_row}\n"
            )
            content = "\n".join(existing_lines).rstrip() + "\n" + table_block
    else:
        content = f"""# Architecture Decision Records

| # | Title | Status | Date |
|---|---|---|---|
{new_row}
"""

    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"  Updated index: {index_path}")


def _read_multiline(prompt: str) -> str:
    """Read lines until the user presses Enter on a blank line (or hits EOF)."""
    print(prompt)
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def interactive_mode() -> dict:
    """Collect ADR details interactively from the user."""
    print("\n=== ADR Generator — Interactive Mode ===\n")

    title = input("Decision title (e.g., 'Use PostgreSQL as primary database'): ").strip()
    if not title:
        print("Error: title is required.")
        sys.exit(1)

    context = _read_multiline("\nContext (what problem are you solving? Press Enter on an empty line when done):")
    decision = _read_multiline("\nDecision (what did you choose? Press Enter on an empty line when done):")

    status = input("\nStatus [Proposed|Accepted|Deprecated|Superseded] (default: 'Proposed'): ").strip()
    if not status:
        status = "Proposed"

    decision_makers = input("\nDecision makers (default: 'Engineering team'): ").strip()
    if not decision_makers:
        decision_makers = "Engineering team"

    output = input("\nOutput directory (default: 'docs/adr'): ").strip()
    if not output:
        output = "docs/adr"

    return {
        "title": title,
        "context": context,
        "decision": decision,
        "status": status,
        "decision_makers": decision_makers,
        "output": output,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate a pre-filled Architecture Decision Record (ADR)"
    )
    parser.add_argument("--title", help="Decision title")
    parser.add_argument("--context", default="", help="Problem context")
    parser.add_argument("--decision", default="", help="The decision made")
    parser.add_argument(
        "--status",
        default="Proposed",
        help="ADR status (e.g., Proposed, Accepted, Deprecated, 'Superseded by ADR-NNN')",
    )
    parser.add_argument("--decision-makers", default="Engineering team")
    parser.add_argument("--output", default="docs/adr", help="Output directory")
    parser.add_argument("--interactive", action="store_true", help="Interactive mode")

    args = parser.parse_args()

    if args.interactive or not args.title:
        params = interactive_mode()
    else:
        params = {
            "title": args.title,
            "context": args.context,
            "decision": args.decision,
            "status": args.status,
            "decision_makers": args.decision_makers,
            "output": args.output,
        }

    adr_dir = params["output"]
    os.makedirs(adr_dir, exist_ok=True)

    number = find_next_adr_number(adr_dir)
    padded_num = str(number).zfill(3)
    slug = slugify(params["title"])
    filename = f"ADR-{padded_num}-{slug}.md"
    filepath = os.path.join(adr_dir, filename)

    content = generate_adr_content(
        number=number,
        title=params["title"],
        context=params["context"],
        decision=params["decision"],
        decision_makers=params["decision_makers"],
        status=params["status"],
    )

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    today = date.today().strftime("%Y-%m-%d")
    update_index(adr_dir, number, params["title"], params["status"], today)

    print(f"\n✓ Created ADR: {filepath}")
    print("  Next step: Fill in the Alternatives Considered and Consequences sections.")
    if params["status"].lower() == "proposed":
        print("  When finalized, change Status from 'Proposed' to 'Accepted'.")


if __name__ == "__main__":
    main()
