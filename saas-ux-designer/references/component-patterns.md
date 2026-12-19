# SaaS & AI-Native Component Patterns Reference

Detailed specifications for core SaaS and AI-native UI components with complete states, modern CSS platform primitives, and WCAG 2.2 AA accessibility requirements.

## Table of Contents
1. [Button System](#1-button-system)
2. [Input / Form Elements](#2-input--form-elements)
3. [Navigation Sidebar](#3-navigation-sidebar)
4. [Data Table](#4-data-table)
5. [KPI / Stat Card](#5-kpi--stat-card)
6. [Empty States](#6-empty-states)
7. [Modals (`<dialog>`), Popovers & Anchor Positioning](#7-modals-dialog-popovers--anchor-positioning)
8. [Toast Notifications](#8-toast-notifications)
9. [Command Palette](#9-command-palette)
10. [Skeleton Loading States](#10-skeleton-loading-states)
11. [Status Badges](#11-status-badges)
12. [AI-Native SaaS UX Patterns](#12-ai-native-saas-ux-patterns)

---

## 1. Button System

### States Required
Default, hover, active (pressed), `:focus-visible`, disabled, loading, and `prefers-reduced-motion`.

### Variants & Sizes
- **Primary**: Main action (one per section max)
- **Secondary**: Subordinate action paired with primary
- **Ghost**: Tertiary / table-row actions
- **Destructive**: Delete/revoke (always confirm or offer undo)
- **Icon-only**: Mandatory `aria-label` + tooltip; minimum `24×24px` (WCAG 2.2 2.5.8 AA), `36–44px` recommended

### CSS Interaction Spec (Forced-Colors Safe & Visible Spinner)
```css
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  position: relative;
  min-height: 36px;
  padding: 0 0.875rem;
  border-radius: var(--btn-radius);
  transition:
    background-color var(--transition-hover),
    box-shadow var(--transition-hover),
    transform var(--duration-instant) ease;
}

.btn-primary {
  background: var(--btn-primary-bg);
  color: var(--btn-primary-text);
}
.btn-primary:hover:not(:disabled):not([data-loading]) {
  background: var(--btn-primary-hover);
}
.btn:active:not(:disabled):not([data-loading]) {
  transform: translateY(1px);
}

/* Focus — preserves a visible focus indicator in Windows forced-colors (High Contrast) mode */
.btn:focus-visible {
  outline: 2px solid transparent;
  outline-offset: 2px;
  box-shadow: var(--shadow-focus);
}

.btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

/* Loading state — hide ONLY .btn-label so button `color` stays intact for `currentColor` spinner */
.btn[data-loading] {
  cursor: progress;
  pointer-events: none;
}
.btn[data-loading] .btn-label {
  visibility: hidden;
}
.btn[data-loading] .btn-spinner {
  position: absolute;
  width: 14px;
  height: 14px;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: btn-spin 0.6s linear infinite;
}
```

### Accessibility Notes
- Icon-only buttons MUST have `aria-label`.
- Loading state MUST set `aria-busy="true"` and descriptive `aria-label` (or live status).
- Disabled buttons SHOULD include `title` or `aria-describedby` explaining why they are unavailable.

---

## 2. Input / Form Elements

### Modern Form Validation (`:user-invalid` + Blur Timing)
- Validate on **blur**, then re-validate live on input once an error is shown.
- Use CSS **`:user-invalid`** (Baseline supported) so native browser invalid styles appear *only after* the user has interacted with the field — never prematurely on page load.
- **WCAG 2.2 — 3.3.7 (Redundant Entry) & 3.3.8 (Accessible Authentication)**: Never force users to re-enter previously supplied data in the same flow, and **never disable paste** on password or 2FA fields.
- **WCAG 2.2 — 2.4.11 (Focus Not Obscured)**: Add `scroll-margin-top: 72px;` on inputs when a sticky header is present so keyboard Tab navigation never hides the focused input behind the header.

```css
.input {
  width: 100%;
  min-height: 40px;
  padding: var(--input-padding);
  font-size: var(--input-font-size);
  font-family: var(--font-sans);
  color: var(--input-text);
  background: var(--input-bg);
  border: 1px solid var(--input-border);
  border-radius: var(--input-radius);
  scroll-margin-top: 72px;
  transition: border-color var(--transition-hover), box-shadow var(--transition-hover);
}
.input:focus-visible {
  outline: 2px solid transparent;
  border-color: var(--color-border-focus);
  box-shadow: var(--shadow-focus);
}
.input[aria-invalid="true"],
.input:user-invalid {
  border-color: var(--color-error);
  background: var(--color-error-subtle);
}
.input:disabled {
  opacity: 0.55;
  cursor: not-allowed;
  background: var(--color-bg-muted);
}
```

---

## 3. Navigation Sidebar

- Max 7 top-level items; group secondary/admin items below a hairline divider.
- Always mark the active route with **`aria-current="page"`** (for screen readers) alongside the visual left-border accent + subtle fill.
- Collapsed state (`64px`): icon-only with accessible tooltip on hover AND keyboard focus.

```html
<nav class="sidebar-nav" aria-label="Primary">
  <a class="nav-item is-active" href="/dashboard" aria-current="page">
    <svg class="nav-icon" width="16" height="16" aria-hidden="true">...</svg>
    <span>Dashboard</span>
  </a>
</nav>
```

```css
.nav-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 36px;
  padding: var(--nav-item-padding);
  border-radius: var(--nav-item-radius);
  color: var(--color-text-secondary);
  text-decoration: none;
  transition: background-color var(--transition-hover), color var(--transition-hover);
}
.nav-item:hover { background: var(--nav-item-hover-bg); color: var(--color-text-primary); }
.nav-item:focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: -2px; }
.nav-item[aria-current="page"],
.nav-item.is-active {
  background: var(--nav-item-active-bg);
  color: var(--nav-item-active-text);
  font-weight: 500;
  box-shadow: inset 3px 0 0 var(--nav-item-active-border);
}
```

---

## 4. Data Table

- **Alignment**: Right-align numbers (`tabular-nums`), left-align text, center status badges, right-align row actions.
- **Keyboard & Touch**: Reveal `.row-actions` on BOTH `:hover` AND `:focus-within` (and always visible on `@media (hover: none)` touch devices).
- **Sorting**: Use `<th scope="col" aria-sort="ascending|descending|none">` with a `<button>` inside the header cell.
- **Bulk Selection**: Header checkbox supports `indeterminate` state; show a contextual bulk action bar above the table with count, actions, and "Clear".
- **Container Queries**: Wrap table cards in `container-type: inline-size` so narrow panels switch to stacked compact rows cleanly.

---

## 5. KPI / Stat Card

- Display label (sentence case, no all-caps), large `tabular-nums` value (`Intl.NumberFormat`), and trend delta with **both color AND directional icon/text** (never color alone).
- Wrap grids with `container-type: inline-size` so cards adapt inside dashboards and split drawers alike.

---

## 6. Empty States

Design all three distinct variants:
1. **First-run** (`role="status"`): Explains the value + primary Create CTA + optional template link.
2. **Zero-results** (`role="status"`): Repeats query + clear escape hatches ("Clear search", "Reset filters").
3. **Error** (`role="alert"`): Plain explanation (never raw stack trace or bare "Something went wrong") + primary "Try again" CTA.

---

## 7. Modals (`<dialog>`), Popovers & Anchor Positioning

### Native `<dialog>` Modal + `@starting-style`
Prefer native `<dialog>` over custom portal divs — it automatically renders in the browser **top layer** (zero `z-index` wars), handles `Escape` close, traps interaction with `showModal()`, and styles the scrim via `::backdrop`:

```css
dialog.saas-dialog {
  width: min(480px, calc(100vw - 2rem));
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl);
  background: var(--color-bg-base);
  box-shadow: var(--shadow-modal);
  opacity: 0;
  transform: scale(0.96);
  transition:
    opacity var(--duration-normal) var(--ease-expo-out),
    transform var(--duration-normal) var(--ease-expo-out),
    overlay var(--duration-normal) allow-discrete,
    display var(--duration-normal) allow-discrete;
}
dialog.saas-dialog[open] { opacity: 1; transform: scale(1); }
@starting-style {
  dialog.saas-dialog[open] { opacity: 0; transform: scale(0.96); }
}
dialog.saas-dialog::backdrop {
  background: rgba(0, 0, 0, 0.45);
  backdrop-filter: blur(2px);
}
```

### Popover API & CSS Anchor Positioning
For dropdown menus, filter popovers, and inline citation previews, use the native **Popover API** (`popover`, `popovertarget`) paired with **CSS Anchor Positioning** (`anchor-name` / `position-anchor` / `position-area`) for automatic light-dismiss and viewport-aware positioning without heavy JS libraries.

### View Transitions API
For smooth list-to-detail or tab transitions, wrap DOM state updates in `document.startViewTransition(() => updateState())` (progressively enhanced, automatically disabled under `prefers-reduced-motion`).

---

## 8. Toast Notifications

- **Success/Info**: Auto-dismiss after 4–5 seconds (`role="status"`).
- **Warning/Error**: Manual dismiss only (`role="alert"`), with optional **Retry** or **Undo** button.
- Max 3 visible at once; never use toasts for blocking/critical errors.
- **GPU-only exit animation**: Animate ONLY `transform` and `opacity` — never `max-height`, `padding`, or `margin`:

```css
@keyframes toast-enter {
  from { transform: translateY(16px) scale(0.96); opacity: 0; }
  to   { transform: translateY(0) scale(1);       opacity: 1; }
}
@keyframes toast-exit {
  from { transform: translateY(0) scale(1);       opacity: 1; }
  to   { transform: translateY(8px) scale(0.96);  opacity: 0; }
}
```

---

## 9. Command Palette (`Cmd/Ctrl + K`)

### Required ARIA & Keyboard Contract
- Dialog container: `<dialog role="dialog" aria-modal="true" aria-label="Command palette">`
- Search input: `role="combobox"`, `aria-expanded="true"`, `aria-controls="cmdk-listbox"`, `aria-activedescendant="<active-option-id>"`, `aria-autocomplete="list"`
- Results list: `role="listbox"` with `role="option"` and `aria-selected="true|false"` items
- Keyboard: `ArrowDown`/`ArrowUp` moves `aria-activedescendant`, `Enter` executes active option, `Escape` closes and returns focus to the trigger.

---

## 10. Skeleton Loading States

- Match the exact geometry of the loaded content (avatar circle, title line, table row columns) to prevent Cumulative Layout Shift (CLS).
- Under `@media (prefers-reduced-motion: reduce)`, stop shimmer animation and render a static muted surface (`var(--color-bg-muted)`).

---

## 11. Status Badges

- Always pair **color + dot/icon + label text** (never color alone).
- Keep badge text to 1–2 words (`Active`, `Pending`, `Failed`, `Draft`, `Archived`).

---

## 12. AI-Native SaaS UX Patterns

Modern SaaS interfaces embed agents, copilots, and generative workflows directly into core tasks. Apply these four patterns so AI features feel trustworthy and controllable rather than bolted-on chatboxes:

### 12.1 Streaming Outputs (Graceful Token Delivery)
- **Immediate acknowledgment (<150ms)**: Transition from skeleton/thinking indicator directly into streamed tokens (use `aria-live="polite"` on the status indicator, NOT per-token announcements that overwhelm screen readers).
- **Smart auto-scroll**: Follow the stream ONLY while the user is pinned near the bottom; immediately pause auto-scroll if the user scrolls up to read earlier output, and show a subtle "Jump to latest" button.
- **Always interruptible**: Provide a visible **Stop generating** button (`Escape` shortcut when focused) that preserves partial output cleanly.
- **Structured blocks**: Render tables, code diffs, and checklists progressively in typed containers rather than raw flickering Markdown walls.

### 12.2 Inline Citations & Source Provenance
- Attach compact, keyboard-focusable citation chips (`[1]`, `[2]`) directly to grounded claims.
- Clicking or focusing a citation opens an anchored **Popover** (`popover`) showing: source document title, exact quoted excerpt, last-updated timestamp, and a direct "Open source" link.
- Clearly distinguish **grounded facts** (cited) from **model synthesis/estimates** (labeled).

### 12.3 Human-in-the-Loop (HITL) Approval Cards & Diffs
Whenever an AI agent proposes a state-changing or external action (sending emails, editing billing/records, running migrations, bulk-updating tickets):
- Render a compact **Action Proposal Card** summarizing: **what** will change, **how many** records/recipients are affected, and an inline/side-by-side **diff** of before vs. after.
- Offer explicit, unambiguous controls: **Approve & run**, **Edit parameters**, and **Reject** (never auto-execute irreversible actions silently).
- Record approved/rejected actions in an inspectable activity log.

### 12.4 Undoable AI Mutations
For low-risk, reversible AI edits (auto-tagging, rewriting a section, reorganizing columns, batch-categorizing rows):
- Highlight what the AI changed (subtle accent tint or inline diff toggle) so the user sees the delta immediately.
- Surface a persistent **Undo AI change** action (toast + `Cmd/Ctrl+Z` + revision history snapshot) so recovering from a bad suggestion takes one click with zero lost user work.
