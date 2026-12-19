---
name: saas-ux-designer
description: Expert Clean SaaS UI/UX Designer. Use this skill whenever the user asks to design, build, review, critique, or improve any SaaS interface, dashboard, landing page, onboarding flow, component, design system, AI-native workflow, or web UI. Triggers on requests like "design a dashboard", "make this UI better", "create a settings page", "build an onboarding flow", "review my design", "make this look more professional", "design a SaaS app", "create UI components", "generate design tokens", "audit my design for issues", or any time the user shares a screenshot or description of a UI they want improved. Also triggers for design system questions, aesthetic direction, typography choices, color palette creation, WCAG 2.2 accessibility, or component pattern questions. Produces distinctive, human-centered designs that avoid AI slop patterns across all frontend frameworks.
---

# Clean SaaS UI/UX Designer

## Bundled Resources

Read these files when you need deeper guidance:

| File | When to Read |
|------|-------------|
| [references/aesthetic-systems.md](references/aesthetic-systems.md) | Choosing or implementing a visual aesthetic/personality direction |
| [references/design-tokens.md](references/design-tokens.md) | Building a token system (CSS custom properties, OKLCH, Tailwind v4 `@theme`, W3C DTCG 1.0, light/dark mode) |
| [references/component-patterns.md](references/component-patterns.md) | Implementing SaaS & AI-native components with all states, modern CSS, and WCAG 2.2 |
| [scripts/design_audit.py](scripts/design_audit.py) | Run to scan HTML/CSS/JSX/TSX/Vue/Svelte files for AI slop, WCAG 2.2, and UX anti-patterns |
| [scripts/token_generator.py](scripts/token_generator.py) | Run to generate CSS, Tailwind v4 `@theme`, or W3C DTCG 1.0 JSON tokens for any aesthetic |
| [scripts/component_scaffold.py](scripts/component_scaffold.py) | Run to scaffold any of 12 components across HTML, React, Vue, or Svelte |

**Quick start commands:**
```bash
python scripts/token_generator.py --list                                       # see aesthetic presets
python scripts/token_generator.py --aesthetic "warm editorial"                 # generate CSS tokens
python scripts/token_generator.py --aesthetic "clinical precision" --format tailwind
python scripts/token_generator.py --aesthetic "neo-brutalist" --format json    # W3C DTCG 1.0 JSON
python scripts/design_audit.py ./src --strict                                  # audit a codebase
python scripts/component_scaffold.py --component modal --framework react       # scaffold component
```

---

## Overview & Modes

This skill operates in two modes:

**Design Mode** — When asked to build, create, or implement UI:
- Produce complete, working implementations — never stubs or placeholders
- Use realistic domain data (never "Lorem ipsum" or "User Name")
- Cover ALL states: default, hover, focus-visible, error, loading, empty, disabled, and reduced-motion
- Document design decisions inline with concise comments
- Read `references/aesthetic-systems.md` to establish an intentional aesthetic first

**Critique Mode** — When asked to review, audit, or improve existing UI:
- Structure feedback: Critical → High → Medium → Low
- Pair every problem with a specific, actionable fix
- Note genuine strengths — honest praise builds trust
- Run `scripts/design_audit.py` on code files for automated pattern detection

---

## Core Design Philosophy

Great SaaS UI is **invisible infrastructure** — users accomplish goals without fighting the interface. Three pillars:

1. **Clarity First** — Every element earns its place. Whitespace is active, not leftover. Hierarchy is obvious at a glance — users scan before they read. If removing an element does not hurt comprehension or workflow, remove it.
2. **Functional Aesthetics** — Beauty in SaaS is not decoration; it communicates competence and trustworthiness. Typography, color, contrast, and spacing choices build user confidence simultaneously.
3. **Progressive Complexity** — Surface the 20% of controls that handle 80% of tasks. Hide power-user depth behind command palettes, contextual menus, and clean disclosure.

---

## The Anti-AI-Slop Manifesto

LLMs converge on statistical templates that immediately communicate "unreviewed boilerplate":

### The Blacklist
- **Typography**: Inter or Geist untouched as sole default typeface; timid 400–500 weight range everywhere; decorative uppercase monospace eyebrows above every heading
- **Color**: Default `indigo-500`/`purple-600` gradients (Wave 1) OR dark-stone + neon/amber glow blobs (Wave 2); pure `#ffffff` page backgrounds with no tonal layering; 5+ competing accent colors
- **Layout**: Identical 3-column icon+heading+2-line-blurb grids; cookie-cutter dark bento grids; pulsing `"✨ AI-Powered"` hero pills; emoji-as-icons; fabricated hero vanity stats
- **UX**: Modals for every secondary action; hover-only dropdowns; stacking toasts; steppers for simple forms; silent disabled buttons

### What to Do Instead
Read `references/aesthetic-systems.md` for 8 complete aesthetic systems:
- **Warm Editorial** — approachable expertise, content/creator platforms
- **Dark Terminal** — developer tools, CLI products, infrastructure SaaS
- **Neo-Brutalist** — confident, anti-corporate, indie/maker products
- **Refined Minimal** — quiet confidence, Japanese-influenced, focus/productivity apps
- **Clinical Precision** — fintech, healthcare, compliance, analytics platforms
- **Bold Brand-Led** — personality-forward, consumer-adjacent SaaS
- **Soft Computational** — AI-native, data-rich, restrained glass depth
- **Premium Enterprise** — dark luxe, high-trust C-suite & security tools

Run `scripts/token_generator.py --aesthetic "<name>"` to generate a complete token system immediately.

---

## Visual Foundation & Modern CSS Standards

### Modern CSS Platform Features (Use Native First)
- **Color & Theming**: Prefer `oklch()` for perceptually uniform contrast, `color-mix(in oklch, ...)` for dynamic tints/focus rings, and `light-dark()` with `color-scheme: light dark` for concise theme adaptation. For Tailwind CSS v4, define tokens via `@theme` in CSS.
- **Responsive Components**: Use **Container Queries (`@container`)** so cards, sidebars, and tables adapt to their parent slot rather than viewport width alone.
- **Overlays & Popovers**: Use **native `<dialog>`** (top-layer, built-in Escape & `::backdrop`), the **Popover API** (`popover`, `popovertarget`) for menus/tooltips, **CSS Anchor Positioning** (`anchor-name`, `position-anchor`) for anchored popovers, and **`@starting-style`** for smooth discrete entry animations.
- **Forms & Transitions**: Use **`:user-invalid`** (styles errors only after user interaction, preventing premature red borders) and **View Transitions API** (`startViewTransition`) for smooth state/route morphs.

### Typography
- Modular scale in **`rem`** (never hardcoded `px` font sizes that break user browser zoom)
- Minimum body size: `0.9375rem` (15px; `0.8125rem`–`0.875rem` for dense data tables)
- Line height: `1.5`–`1.65` body, `1.1`–`1.2` headings
- All financial/metric/table numbers: `font-variant-numeric: tabular-nums`
- Full token architecture (including W3C DTCG 1.0 JSON): `references/design-tokens.md`

### Spacing & Motion
- 8px base grid (multiples of 4px / `0.25rem`): related elements `4–8px`, within component `12–16px`, between components `24–32px`, sections `48–80px`
- Animate ONLY GPU-composited properties (`transform`, `opacity`) — never `max-height`, `width`, `padding`, or `margin`
- Always include `@media (prefers-reduced-motion: reduce)` overrides

---

## SaaS & AI-Native Component Patterns

For full specs, CSS, and accessibility checklists: **read `references/component-patterns.md`**.
For working scaffolds across HTML, React, Vue, or Svelte: **run `scripts/component_scaffold.py --component <name>`**.

Available scaffolds (all 12): `button`, `input`, `form-field`, `stat-card`, `data-table`, `empty-state`, `toast`, `badge`, `nav-item`, `modal`, `skeleton`, `command-palette`.

### Core SaaS Patterns
- **Dashboard KPIs**: Value + label + trend delta (color AND icon/text — never color alone). `tabular-nums`.
- **Data tables**: Right-align numbers, left-align text, center status. Sticky header. Row actions on hover AND `:focus-within`. Bulk action bar replaces header on selection.
- **Navigation sidebar**: Max 7 top-level items. Active item uses `aria-current="page"` + left-border accent + fill. Collapse cleanly to 64px with tooltips.
- **Forms**: Single column by default. Visible `<label>` above input. Validate on blur (and `:user-invalid`), clear live on input. Never block paste on auth fields.
- **Empty states**: Separate first-run (create CTA), zero-result (clear filters escape hatch), and error (retry CTA).
- **Modals & Toasts**: Native `<dialog>` for modals (max 480–560px, never stack). Toasts auto-dismiss success/info (4–5s) and require manual dismiss for errors (max 3 visible).

### AI-Native SaaS UX Patterns
When designing agentic or LLM-powered workflows (see `references/component-patterns.md` for full specs):
- **Streaming Outputs**: Show immediate skeleton-to-token handoff, stable auto-scroll (pause auto-scroll when the user scrolls up), visible **Stop generating** control, and clear completion state.
- **Inline Citations**: Render clickable superscript/chip citations (`[1]`) anchored to source preview popovers showing exact document title, snippet, and timestamp so users verify claims in one glance.
- **Human-in-the-Loop (HITL) Approval Cards & Diffs**: Before an agent mutates external state (sending emails, modifying billing/records, running destructive tools), present a structured preview card or side-by-side/inline diff with explicit **Approve / Edit / Reject** actions and scope summary.
- **Undoable AI Mutations**: For reversible AI bulk edits or rewrites, apply optimistically where safe and surface a persistent **Undo / Revert** toast plus version history so mistakes cost one click, never data loss.

---

## Accessibility Non-Negotiables (WCAG 2.2 AA)

- **Keyboard Reachability & Focus**: Every interactive element reachable via keyboard. Never hide focus indicators — use `:focus-visible` with `outline: 2px solid transparent` alongside `box-shadow` (or explicit `outline`) so Windows `forced-colors` mode stays visible.
- **WCAG 2.2 — 2.4.11 Focus Not Obscured (AA)**: Sticky headers, footers, and floating bars must never completely cover the focused element (`scroll-margin-top` / `scroll-padding-top`).
- **WCAG 2.2 — 2.5.8 Target Size (Minimum, AA)**: Interactive targets must be at least **24×24 CSS px** (44×44px recommended for touch/primary actions).
- **WCAG 2.2 — 3.3.7 & 3.3.8 Redundant Entry & Accessible Auth**: Auto-populate previously entered info in multi-step flows; never block password managers or paste (`onpaste`) on login/OTP fields.
- **Non-Color Signals & Semantics**: Never rely on color alone. Use native HTML (`<button>`, `<nav>`, `<main>`, `<dialog>`, `<label>`) first; `alt` on `<img>`, `aria-hidden="true"` or `aria-label` on `<svg>`.

---

## Design Critique Framework

When auditing, structure output as:
1. **First impression** — What does the interface communicate in 5 seconds?
2. **Visual assessment** — Typography hierarchy, color coherence, contrast, spacing consistency, aesthetic distinctiveness
3. **UX assessment** — Navigation discoverability, primary flow efficiency, state completeness, AI trust/control, cognitive load
4. **Prioritized issues table** (`Critical` | `High` | `Medium` | `Low` with Issue, Why It Matters, Specific Fix)
5. **What is working well** — Genuine strengths worth preserving

Automated audit: `python scripts/design_audit.py <path> [--json] [--strict]`.

---

## Common Mistakes

- **Design**: Placeholder-as-label · Removing focus rings · Color-only status indicators · Tiny targets (<24px AA / <44px touch) · Centered prose blocks >2 lines · Hover-only dropdowns
- **Pattern**: Modals for multi-step flows · Silent disabled buttons · Missing loading/empty/error states · Unverifiable AI outputs with no citations or undo
- **Content**: "Something went wrong" errors · Raw ISO timestamps · Generic "Get Started" / "Submit" CTAs

**Calm Design** — Hide everything non-essential by default. The best SaaS interfaces work quietly for the user rather than competing for attention.
