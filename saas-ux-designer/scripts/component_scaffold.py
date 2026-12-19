#!/usr/bin/env python3
"""
component_scaffold.py - SaaS Component Scaffolder

Generates complete, production-ready SaaS components with ALL states:
default, hover, focus, error, loading, empty, disabled, and reduced-motion.

Framework-agnostic: outputs semantic HTML+CSS by default,
or specify --framework for React (JSX + CSS Modules), Vue 3 SFC, or Svelte 5.

Usage:
    python component_scaffold.py --component button
    python component_scaffold.py --component input --framework react
    python component_scaffold.py --component data-table --framework svelte
    python component_scaffold.py --component modal --framework vue
    python component_scaffold.py --component stat-card --theme dark-terminal
    python component_scaffold.py --list

Components:
    button          Primary, secondary, ghost, destructive variants + all states
    input           Text/email/password input with label, helper, error, disabled
    form-field      Complete form group with validation, helper, inline error, submit
    stat-card       KPI card with value, label, delta trend, loading skeleton
    data-table      Sortable table with selection, bulk bar, hover actions, empty state
    empty-state     First-run, zero-result, and error empty states
    toast           Success, error, warning, info notifications (GPU-only animations)
    badge           Status badges in all semantic variants (color + dot + text)
    nav-item        Sidebar navigation items with aria-current="page" and collapsed state
    modal           Native <dialog> modal with ::backdrop and @starting-style animation
    skeleton        Shimmer loading placeholders for card, list, and table
    command-palette Cmd+K search dialog with combobox, aria-activedescendant, keyboard nav
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Tuple


COMPONENTS = {
    "button": "Primary, secondary, ghost, destructive + all interaction states",
    "input": "Form input with label, placeholder, helper, error, password toggle, disabled",
    "form-field": "Complete form field group: label + input + blur validation + submit state",
    "stat-card": "KPI metric card: value, label, trend delta (color+icon), loading state",
    "data-table": "Sortable table: sticky header, row selection, bulk bar, hover actions, empty state",
    "empty-state": "First-run, zero-result, and error empty state variants",
    "toast": "Toast notifications: success, error, warning, info (transform/opacity only)",
    "badge": "Status badges: success, error, warning, info, neutral, draft",
    "nav-item": "Sidebar navigation items: default, hover, active (aria-current), disabled",
    "modal": "Native <dialog> modal with ::backdrop, @starting-style, header/body/footer",
    "skeleton": "Shimmer loading placeholders for card, list, and table",
    "command-palette": "Cmd+K search palette with role=dialog, combobox, and aria-activedescendant",
}


# ─────────────────────────────────────────
# Theme token injection (--theme support)
# ─────────────────────────────────────────

def _resolve_theme_css(theme: str) -> str:
    """Resolve optional --theme preset using sibling token_generator.py when requested."""
    if not theme or theme.lower() == "default":
        return ""
    try:
        scripts_dir = Path(__file__).resolve().parent
        if str(scripts_dir) not in sys.path:
            sys.path.insert(0, str(scripts_dir))
        import token_generator  # type: ignore

        found = token_generator.find_aesthetic(theme)
        if not found:
            return f"/* Note: theme '{theme}' not found in token_generator presets; using default CSS custom properties. */\n"
        key, preset = found
        return token_generator.generate_css_tokens(key, preset)
    except Exception:
        return f"/* Theme preset requested: {theme} — import tokens from token_generator.py */\n"


# ─────────────────────────────────────────
# Component definitions: return (html, css, js)
# ─────────────────────────────────────────

def scaffold_button() -> Tuple[str, str, str]:
    html = """<div class="btn-demo-grid">
  <!-- PRIMARY -->
  <button type="button" class="btn btn-primary btn-md">
    <span class="btn-label">Save changes</span>
  </button>
  <button type="button" class="btn btn-primary btn-md" data-loading aria-busy="true" aria-label="Saving changes">
    <span class="btn-spinner" aria-hidden="true"></span>
    <span class="btn-label">Save changes</span>
  </button>
  <button type="button" class="btn btn-primary btn-md" disabled aria-disabled="true" title="Fix validation errors to continue">
    <span class="btn-label">Save changes</span>
  </button>

  <!-- SECONDARY / GHOST / DESTRUCTIVE -->
  <button type="button" class="btn btn-secondary btn-md"><span class="btn-label">Cancel</span></button>
  <button type="button" class="btn btn-ghost btn-md"><span class="btn-label">View details</span></button>
  <button type="button" class="btn btn-danger btn-md"><span class="btn-label">Delete project</span></button>

  <!-- ICON-ONLY (WCAG 2.2 target >= 24px, recommended 36-44px + aria-label) -->
  <button type="button" class="btn btn-icon btn-ghost btn-md" aria-label="More options">
    <svg width="16" height="16" fill="currentColor" aria-hidden="true">
      <circle cx="4" cy="8" r="1.5" /><circle cx="8" cy="8" r="1.5" /><circle cx="12" cy="8" r="1.5" />
    </svg>
  </button>

  <!-- SIZES -->
  <button type="button" class="btn btn-primary btn-sm"><span class="btn-label">Small</span></button>
  <button type="button" class="btn btn-primary btn-md"><span class="btn-label">Medium</span></button>
  <button type="button" class="btn btn-primary btn-lg"><span class="btn-label">Large</span></button>
</div>"""

    css = """.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  position: relative;
  font-family: var(--font-sans);
  font-weight: 500;
  line-height: 1;
  border: 1px solid transparent;
  border-radius: var(--btn-radius, var(--radius-md));
  cursor: pointer;
  transition:
    background-color var(--transition-hover),
    box-shadow       var(--transition-hover),
    border-color     var(--transition-hover),
    transform        var(--duration-instant, 80ms) ease;
  text-decoration: none;
  white-space: nowrap;
  user-select: none;
}

/* Sizes (all meet WCAG 2.2 >= 24px minimum target size) */
.btn-sm { padding: 0 0.625rem; font-size: var(--text-sm, 0.8125rem); min-height: 30px; }
.btn-md { padding: 0 0.875rem; font-size: 0.875rem; min-height: 36px; }
.btn-lg { padding: 0 1.125rem; font-size: var(--text-base, 0.9375rem); min-height: 44px; }
.btn-icon { padding: 0; aspect-ratio: 1; }
.btn-icon.btn-sm { min-width: 30px; }
.btn-icon.btn-md { min-width: 36px; }
.btn-icon.btn-lg { min-width: 44px; }

/* Variants */
.btn-primary {
  background: var(--btn-primary-bg, var(--color-accent));
  color: var(--btn-primary-text, #ffffff);
  border-color: var(--btn-primary-bg, var(--color-accent));
}
.btn-primary:hover:not(:disabled):not([data-loading]) {
  background: var(--btn-primary-hover, var(--color-accent-hover));
  border-color: var(--btn-primary-hover, var(--color-accent-hover));
  box-shadow: var(--shadow-sm);
}

.btn-secondary {
  background: var(--color-bg-subtle);
  color: var(--color-text-primary);
  border-color: var(--color-border);
}
.btn-secondary:hover:not(:disabled):not([data-loading]) {
  background: var(--color-bg-muted);
  border-color: var(--color-border-strong);
}

.btn-ghost {
  background: transparent;
  color: var(--color-text-secondary);
}
.btn-ghost:hover:not(:disabled):not([data-loading]) {
  background: var(--color-bg-subtle);
  color: var(--color-text-primary);
}

.btn-danger {
  background: var(--color-error);
  color: #ffffff;
  border-color: var(--color-error);
}
.btn-danger:hover:not(:disabled):not([data-loading]) {
  background: color-mix(in oklch, var(--color-error) 88%, black);
  border-color: color-mix(in oklch, var(--color-error) 88%, black);
}

/* States */
.btn:active:not(:disabled):not([data-loading]) {
  transform: translateY(1px);
  box-shadow: none;
}

/* Focus — preserves visible outline in Windows forced-colors mode */
.btn:focus-visible {
  outline: 2px solid transparent;
  outline-offset: 2px;
  box-shadow: var(--shadow-focus);
}
.btn-danger:focus-visible {
  outline: 2px solid transparent;
  outline-offset: 2px;
  box-shadow: 0 0 0 3px color-mix(in oklch, var(--color-error) 28%, transparent);
}

.btn:disabled,
.btn[aria-disabled="true"] {
  opacity: 0.45;
  cursor: not-allowed;
}

/* Loading state — hide only .btn-label so currentColor stays visible for .btn-spinner across all variants */
.btn[data-loading] {
  cursor: progress;
  pointer-events: none;
}
.btn[data-loading] .btn-label {
  visibility: hidden;
}
.btn-spinner {
  position: absolute;
  width: 14px;
  height: 14px;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: btn-spin 0.6s linear infinite;
}

@keyframes btn-spin {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}

@media (prefers-reduced-motion: reduce) {
  .btn { transition: none; }
  .btn-spinner { animation: none; opacity: 0.75; }
}"""
    return html, css, ""


def scaffold_input() -> Tuple[str, str, str]:
    html = """<div class="fields-demo">
  <!-- Standard text input -->
  <div class="field">
    <label class="field-label" for="name-input">
      Full name <span class="field-required" aria-hidden="true">*</span>
    </label>
    <input
      class="input"
      id="name-input"
      type="text"
      placeholder="Sarah Johnson"
      required
      aria-required="true"
      aria-describedby="name-helper"
      autocomplete="name"
    />
    <p class="field-helper" id="name-helper">As it appears on your billing profile.</p>
  </div>

  <!-- Error state -->
  <div class="field is-error">
    <label class="field-label" for="email-input">Email address</label>
    <input
      class="input"
      id="email-input"
      type="email"
      value="not-an-email"
      aria-invalid="true"
      aria-describedby="email-error"
    />
    <p class="field-error" id="email-error" role="alert">
      <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true">
        <path d="M6 0C2.69 0 0 2.69 0 6s2.69 6 6 6 6-2.69 6-6S9.31 0 6 0zm.75 9H5.25V7.5h1.5V9zm0-3H5.25V3h1.5v3z" />
      </svg>
      Please enter a valid email address.
    </p>
  </div>

  <!-- Password with show/hide (never block paste — WCAG 2.2 3.3.8) -->
  <div class="field">
    <label class="field-label" for="password-input">Password</label>
    <div class="input-wrapper">
      <input
        class="input input-with-suffix"
        id="password-input"
        type="password"
        placeholder="At least 12 characters"
        aria-describedby="password-helper"
        autocomplete="new-password"
      />
      <button
        class="input-suffix-btn"
        type="button"
        aria-label="Show password"
        aria-controls="password-input"
        aria-pressed="false"
        onclick="togglePassword(this)"
      >
        <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z" />
          <circle cx="12" cy="12" r="3" />
        </svg>
      </button>
    </div>
    <p class="field-helper" id="password-helper">Use a passphrase or password manager (12+ characters).</p>
  </div>

  <!-- Disabled with explanation -->
  <div class="field">
    <label class="field-label" for="disabled-input">Organization</label>
    <input
      class="input"
      id="disabled-input"
      type="text"
      value="Acme Corporation"
      disabled
      aria-disabled="true"
      aria-describedby="disabled-helper"
      title="Contact your workspace admin to rename the organization"
    />
    <p class="field-helper" id="disabled-helper">Contact your workspace admin to change this.</p>
  </div>
</div>"""

    css = """.fields-demo { display: flex; flex-direction: column; gap: var(--space-5, 1.25rem); max-width: 440px; }
.field { display: flex; flex-direction: column; gap: 0.375rem; }
.field-label { font-size: var(--text-sm, 0.8125rem); font-weight: 500; color: var(--color-text-secondary); line-height: 1.4; }
.field-required { color: var(--color-error); margin-left: 2px; }
.field-helper { font-size: var(--text-xs, 0.75rem); color: var(--color-text-tertiary); line-height: 1.4; margin: 0; }
.field-error {
  font-size: var(--text-xs, 0.75rem);
  color: var(--color-error);
  display: flex;
  align-items: center;
  gap: 0.25rem;
  line-height: 1.4;
  margin: 0;
}

.input {
  width: 100%;
  min-height: 40px;
  padding: var(--input-padding, 0.5rem 0.75rem);
  font-size: var(--input-font-size, 0.875rem);
  font-family: var(--font-sans);
  color: var(--input-text, var(--color-text-primary));
  background: var(--input-bg, var(--color-bg-base));
  border: 1px solid var(--input-border, var(--color-border-strong));
  border-radius: var(--input-radius, var(--radius-md));
  transition: border-color var(--transition-hover), box-shadow var(--transition-hover), background-color var(--transition-hover);
  box-sizing: border-box;
}
.input::placeholder { color: var(--color-text-tertiary); }
.input:hover:not(:focus):not(:disabled) { background: var(--color-bg-subtle); }
.input:focus-visible {
  outline: 2px solid transparent;
  border-color: var(--color-border-focus);
  box-shadow: var(--shadow-focus);
}

/* Native :user-invalid only fires AFTER user interaction (no premature red borders) */
.field.is-error .input,
.input[aria-invalid="true"],
.input:user-invalid {
  border-color: var(--color-error);
  background: var(--color-error-subtle);
}
.field.is-error .input:focus-visible,
.input[aria-invalid="true"]:focus-visible,
.input:user-invalid:focus-visible {
  box-shadow: var(--shadow-focus-error);
}

.input:disabled { opacity: 0.55; cursor: not-allowed; background: var(--color-bg-muted); }
.input[readonly] { background: var(--color-bg-subtle); border-color: transparent; }

.input-wrapper { position: relative; display: flex; align-items: center; }
.input-with-suffix { padding-right: 2.75rem; }
.input-suffix-btn {
  position: absolute;
  right: 4px;
  min-width: 32px;
  min-height: 32px;
  background: none;
  border: none;
  cursor: pointer;
  color: var(--color-text-tertiary);
  border-radius: var(--radius-sm);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: color var(--transition-hover);
}
.input-suffix-btn:hover { color: var(--color-text-primary); }
.input-suffix-btn:focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: 1px; }

@media (prefers-reduced-motion: reduce) {
  .input, .input-suffix-btn { transition: none; }
}"""

    js = """function togglePassword(btn) {
  const input = document.getElementById(btn.getAttribute('aria-controls'));
  if (!input) return;
  const isHidden = input.type === 'password';
  input.type = isHidden ? 'text' : 'password';
  btn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
  btn.setAttribute('aria-pressed', String(isHidden));
}"""
    return html, css, js


def scaffold_form_field() -> Tuple[str, str, str]:
    html = """<form class="saas-form" novalidate aria-describedby="form-status">
  <div class="field" data-field>
    <label class="field-label" for="workspace-slug">
      Workspace URL <span class="field-required" aria-hidden="true">*</span>
    </label>
    <div class="input-group">
      <span class="input-prefix" aria-hidden="true">app.example.com/</span>
      <input
        class="input input-grouped"
        id="workspace-slug"
        name="slug"
        type="text"
        required
        pattern="[a-z0-9-]{3,32}"
        placeholder="acme-engineering"
        aria-required="true"
        aria-describedby="workspace-slug-hint workspace-slug-error"
      />
    </div>
    <p class="field-helper" id="workspace-slug-hint">3–32 lowercase letters, numbers, or hyphens.</p>
    <p class="field-error" id="workspace-slug-error" role="alert" hidden></p>
  </div>

  <div class="field" data-field>
    <label class="field-label" for="workspace-desc">Description</label>
    <textarea
      class="input textarea"
      id="workspace-desc"
      name="description"
      rows="3"
      maxlength="240"
      placeholder="What does this team build?"
      aria-describedby="workspace-desc-hint"
    ></textarea>
    <p class="field-helper" id="workspace-desc-hint">Optional — shown to invited teammates.</p>
  </div>

  <div class="form-actions">
    <button type="submit" class="btn btn-primary btn-md">
      <span class="btn-label">Create workspace</span>
    </button>
    <span id="form-status" class="field-helper" role="status" aria-live="polite"></span>
  </div>
</form>"""

    css = """.saas-form { display: flex; flex-direction: column; gap: var(--space-5, 1.25rem); max-width: 480px; }
.field { display: flex; flex-direction: column; gap: 0.375rem; }
.field-label { font-size: var(--text-sm, 0.8125rem); font-weight: 500; color: var(--color-text-secondary); }
.field-required { color: var(--color-error); }
.field-helper { font-size: var(--text-xs, 0.75rem); color: var(--color-text-tertiary); margin: 0; }
.field-error { font-size: var(--text-xs, 0.75rem); color: var(--color-error); margin: 0; }

.input-group {
  display: flex;
  align-items: stretch;
  border: 1px solid var(--input-border, var(--color-border-strong));
  border-radius: var(--input-radius, var(--radius-md));
  background: var(--input-bg, var(--color-bg-base));
  overflow: hidden;
  transition: border-color var(--transition-hover), box-shadow var(--transition-hover);
}
.input-group:focus-within {
  border-color: var(--color-border-focus);
  box-shadow: var(--shadow-focus);
}
.input-prefix {
  display: inline-flex;
  align-items: center;
  padding: 0 0.75rem;
  font-size: var(--text-sm, 0.8125rem);
  font-family: var(--font-mono);
  color: var(--color-text-tertiary);
  background: var(--color-bg-subtle);
  border-right: 1px solid var(--color-border);
  white-space: nowrap;
}
.input {
  width: 100%;
  min-height: 40px;
  padding: var(--input-padding, 0.5rem 0.75rem);
  font-size: var(--input-font-size, 0.875rem);
  font-family: var(--font-sans);
  color: var(--color-text-primary);
  background: var(--input-bg, var(--color-bg-base));
  border: 1px solid var(--input-border, var(--color-border-strong));
  border-radius: var(--input-radius, var(--radius-md));
  box-sizing: border-box;
}
.input-grouped { border: none; border-radius: 0; }
.input-grouped:focus-visible { outline: none; box-shadow: none; }
.textarea { resize: vertical; min-height: 84px; }
.input:focus-visible { outline: 2px solid transparent; border-color: var(--color-border-focus); box-shadow: var(--shadow-focus); }
.field.is-error .input-group,
.field.is-error .input { border-color: var(--color-error); }
.form-actions { display: flex; align-items: center; gap: var(--space-3, 0.75rem); }"""

    js = """document.querySelectorAll('.saas-form [required]').forEach((input) => {
  const validate = () => {
    const field = input.closest('[data-field]');
    const errEl = field && field.querySelector('.field-error');
    if (!errEl) return;
    if (!input.validity.valid) {
      field.classList.add('is-error');
      input.setAttribute('aria-invalid', 'true');
      errEl.textContent = input.validity.valueMissing
        ? 'This field is required.'
        : 'Use 3–32 lowercase letters, numbers, or hyphens.';
      errEl.hidden = false;
    } else {
      field.classList.remove('is-error');
      input.removeAttribute('aria-invalid');
      errEl.textContent = '';
      errEl.hidden = true;
    }
  };
  input.addEventListener('blur', validate);
  input.addEventListener('input', () => {
    if (input.getAttribute('aria-invalid') === 'true') validate();
  });
});"""
    return html, css, js


def scaffold_stat_card() -> Tuple[str, str, str]:
    html = """<div class="stat-cards">
  <!-- Positive trend (color + icon + text) -->
  <article class="stat-card">
    <div class="stat-header">
      <span class="stat-label">Monthly Recurring Revenue</span>
      <span class="stat-badge stat-badge-positive">+12.4%</span>
    </div>
    <div class="stat-value">$84,291</div>
    <div class="stat-delta stat-delta-positive" aria-label="Up 12.4 percent versus last month">
      <svg class="stat-delta-icon" width="14" height="14" viewBox="0 0 14 14" fill="currentColor" aria-hidden="true">
        <path d="M7 2L12 9H2L7 2Z" />
      </svg>
      <span>+$9,312 vs last month</span>
    </div>
  </article>

  <!-- Negative trend -->
  <article class="stat-card">
    <div class="stat-header">
      <span class="stat-label">Net Churn Rate</span>
    </div>
    <div class="stat-value">2.8%</div>
    <div class="stat-delta stat-delta-negative" aria-label="Up 0.3 points versus last month, negative trend">
      <svg class="stat-delta-icon" width="14" height="14" viewBox="0 0 14 14" fill="currentColor" aria-hidden="true">
        <path d="M7 12L2 5H12L7 12Z" />
      </svg>
      <span>+0.3 pts vs last month</span>
    </div>
  </article>

  <!-- Loading skeleton -->
  <article class="stat-card" aria-busy="true" aria-label="Loading active workspaces">
    <div class="stat-header">
      <span class="stat-label">Active Workspaces</span>
    </div>
    <div class="skeleton skeleton-title" style="width: 120px;"></div>
    <div class="skeleton skeleton-text" style="width: 160px; margin-top: 8px;"></div>
  </article>
</div>"""

    css = """.stat-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: var(--space-4, 1rem);
  container-type: inline-size;
}
.stat-card {
  padding: var(--card-padding, 1.25rem);
  background: var(--card-bg, var(--color-bg-base));
  border: 1px solid var(--card-border, var(--color-border));
  border-radius: var(--card-radius, var(--radius-lg));
  display: flex;
  flex-direction: column;
  gap: var(--space-2, 0.5rem);
}
.stat-header { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
.stat-label { font-size: var(--text-sm, 0.8125rem); font-weight: 500; color: var(--color-text-secondary); }
.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: var(--color-text-primary);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
  letter-spacing: var(--tracking-tight, -0.02em);
}
.stat-delta { display: inline-flex; align-items: center; gap: 0.25rem; font-size: var(--text-sm, 0.8125rem); font-weight: 500; }
.stat-delta-positive { color: var(--color-success); }
.stat-delta-negative { color: var(--color-error); }
.stat-delta-neutral  { color: var(--color-text-tertiary); }
.stat-delta-icon { flex-shrink: 0; }
.stat-badge { font-size: 0.75rem; font-weight: 600; padding: 0.125rem 0.375rem; border-radius: var(--radius-sm); font-variant-numeric: tabular-nums; }
.stat-badge-positive { background: var(--color-success-subtle); color: var(--color-success); }
.stat-badge-negative { background: var(--color-error-subtle); color: var(--color-error); }

.skeleton {
  background: linear-gradient(90deg, var(--color-bg-muted) 25%, var(--color-bg-subtle) 50%, var(--color-bg-muted) 75%);
  background-size: 200% 100%;
  animation: skeleton-shimmer 1.5s ease-in-out infinite;
  border-radius: var(--radius-sm);
}
.skeleton-title { height: 2rem; }
.skeleton-text  { height: 0.875rem; }
@keyframes skeleton-shimmer {
  from { background-position: 200% 0; }
  to   { background-position: -200% 0; }
}
@media (prefers-reduced-motion: reduce) { .skeleton { animation: none; } }"""
    return html, css, ""


def scaffold_data_table() -> Tuple[str, str, str]:
    html = """<section class="table-shell" aria-label="Invoices">
  <!-- Bulk selection bar (shown when 1+ rows selected) -->
  <div class="table-bulk-bar" id="bulk-bar" hidden role="region" aria-live="polite">
    <span class="table-bulk-count" id="bulk-count">0 selected</span>
    <div class="table-bulk-actions">
      <button type="button" class="btn btn-secondary btn-sm">Export CSV</button>
      <button type="button" class="btn btn-danger btn-sm">Archive</button>
      <button type="button" class="btn btn-ghost btn-sm" id="bulk-clear">Clear</button>
    </div>
  </div>

  <div class="table-scroll" tabindex="0">
    <table class="data-table">
      <thead>
        <tr>
          <th scope="col" class="col-check">
            <input type="checkbox" id="select-all" aria-label="Select all invoices" />
          </th>
          <th scope="col" aria-sort="ascending">
            <button type="button" class="sort-btn">Invoice <span aria-hidden="true">↑</span></button>
          </th>
          <th scope="col">Customer</th>
          <th scope="col" class="col-center">Status</th>
          <th scope="col" class="col-num">
            <button type="button" class="sort-btn sort-btn-num">Amount <span aria-hidden="true">↕</span></button>
          </th>
          <th scope="col" class="col-num">Issued</th>
          <th scope="col" class="col-actions"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr class="table-row">
          <td class="col-check"><input type="checkbox" class="row-check" aria-label="Select INV-2041" /></td>
          <td class="cell-mono">INV-2041</td>
          <td>Northwind Logistics</td>
          <td class="col-center"><span class="badge badge-success"><span class="badge-dot" aria-hidden="true"></span>Paid</span></td>
          <td class="col-num cell-num">$4,800.00</td>
          <td class="col-num cell-muted">2 hours ago</td>
          <td class="col-actions">
            <div class="row-actions">
              <button type="button" class="btn btn-ghost btn-sm">View</button>
              <button type="button" class="btn btn-ghost btn-sm">Download</button>
            </div>
          </td>
        </tr>
        <tr class="table-row">
          <td class="col-check"><input type="checkbox" class="row-check" aria-label="Select INV-2040" /></td>
          <td class="cell-mono">INV-2040</td>
          <td>Helios BioLabs</td>
          <td class="col-center"><span class="badge badge-warning"><span class="badge-dot" aria-hidden="true"></span>Pending</span></td>
          <td class="col-num cell-num">$1,250.00</td>
          <td class="col-num cell-muted">Yesterday</td>
          <td class="col-actions">
            <div class="row-actions">
              <button type="button" class="btn btn-ghost btn-sm">View</button>
              <button type="button" class="btn btn-ghost btn-sm">Remind</button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</section>"""

    css = """.table-shell {
  border: 1px solid var(--table-border, var(--color-border));
  border-radius: var(--card-radius, var(--radius-lg));
  background: var(--color-bg-base);
  overflow: hidden;
}
.table-bulk-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.625rem 1rem;
  background: var(--color-accent-subtle);
  border-bottom: 1px solid var(--color-border);
}
.table-bulk-bar[hidden] { display: none; }
.table-bulk-count { font-size: var(--text-sm, 0.8125rem); font-weight: 600; color: var(--color-accent-text); }
.table-bulk-actions { display: flex; gap: 0.5rem; }

.table-scroll { overflow-x: auto; max-height: 480px; }
.data-table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
.data-table thead th {
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--table-header-bg, var(--color-bg-subtle));
  color: var(--color-text-secondary);
  font-size: var(--text-xs, 0.75rem);
  font-weight: 600;
  text-align: left;
  padding: 0.625rem 1rem;
  border-bottom: 1px solid var(--table-border, var(--color-border));
  white-space: nowrap;
}
.data-table tbody td {
  padding: var(--table-cell-padding, 0.625rem 1rem);
  border-bottom: 1px solid var(--table-border, var(--color-border));
  color: var(--color-text-primary);
  vertical-align: middle;
}
.table-row { transition: background-color var(--transition-hover); }
.table-row:hover,
.table-row:focus-within { background: var(--table-row-hover-bg, var(--color-bg-subtle)); }
.table-row:last-child td { border-bottom: none; }

.col-check { width: 40px; }
.col-center { text-align: center; }
.col-num { text-align: right; }
.col-actions { width: 1%; white-space: nowrap; text-align: right; }
.cell-num { font-variant-numeric: tabular-nums; font-weight: 500; }
.cell-mono { font-family: var(--font-mono); font-size: var(--text-sm, 0.8125rem); }
.cell-muted { color: var(--color-text-secondary); font-size: var(--text-sm, 0.8125rem); }

.sort-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  background: none;
  border: none;
  padding: 0.25rem 0;
  min-height: 24px;
  font: inherit;
  color: inherit;
  cursor: pointer;
}
.sort-btn-num { margin-left: auto; }
.sort-btn:focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: 2px; border-radius: var(--radius-xs); }

.row-actions {
  display: inline-flex;
  gap: 0.25rem;
  opacity: 0;
  transition: opacity var(--transition-hover);
}
.table-row:hover .row-actions,
.table-row:focus-within .row-actions { opacity: 1; }
@media (hover: none) { .row-actions { opacity: 1; } }

.sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
}
@media (prefers-reduced-motion: reduce) { .table-row, .row-actions { transition: none; } }"""

    js = """const selectAll = document.getElementById('select-all');
const rowChecks = () => Array.from(document.querySelectorAll('.row-check'));
const bulkBar = document.getElementById('bulk-bar');
const bulkCount = document.getElementById('bulk-count');
const bulkClear = document.getElementById('bulk-clear');

function syncSelection() {
  const checks = rowChecks();
  const checked = checks.filter(c => c.checked).length;
  if (selectAll) {
    selectAll.checked = checked > 0 && checked === checks.length;
    selectAll.indeterminate = checked > 0 && checked < checks.length;
  }
  if (bulkBar && bulkCount) {
    bulkBar.hidden = checked === 0;
    bulkCount.textContent = `${checked} row${checked === 1 ? '' : 's'} selected`;
  }
}

selectAll?.addEventListener('change', (e) => {
  rowChecks().forEach(c => { c.checked = e.target.checked; });
  syncSelection();
});
document.querySelectorAll('.row-check').forEach(c => c.addEventListener('change', syncSelection));
bulkClear?.addEventListener('click', () => {
  rowChecks().forEach(c => { c.checked = false; });
  syncSelection();
});"""
    return html, css, js


def scaffold_empty_state() -> Tuple[str, str, str]:
    html = """<div class="empty-states-demo">
  <!-- 1. FIRST-RUN empty state -->
  <div class="empty-state" role="status">
    <div class="empty-state-icon" aria-hidden="true">
      <svg width="56" height="56" viewBox="0 0 64 64" fill="none">
        <rect width="64" height="64" rx="16" fill="var(--color-accent-subtle)" />
        <rect x="16" y="20" width="32" height="4" rx="2" fill="var(--color-accent)" opacity="0.45" />
        <rect x="16" y="28" width="24" height="4" rx="2" fill="var(--color-accent)" opacity="0.3" />
        <circle cx="48" cy="46" r="10" fill="var(--color-accent)" />
        <path d="M44 46H52M48 42V50" stroke="white" stroke-width="2" stroke-linecap="round" />
      </svg>
    </div>
    <h3 class="empty-state-title">Create your first project</h3>
    <p class="empty-state-description">
      Projects organize tasks, environments, and team permissions in one workspace.
    </p>
    <div class="empty-state-actions">
      <button type="button" class="btn btn-primary btn-md">Create project</button>
      <a class="btn btn-ghost btn-md" href="/templates">Browse templates</a>
    </div>
  </div>

  <!-- 2. ZERO RESULTS empty state -->
  <div class="empty-state" role="status">
    <h3 class="empty-state-title">No results for "acme corp"</h3>
    <p class="empty-state-description">Try broader keywords or remove active filters.</p>
    <div class="empty-state-actions">
      <button type="button" class="btn btn-secondary btn-md">Clear search</button>
      <button type="button" class="btn btn-ghost btn-md">Reset filters</button>
    </div>
  </div>

  <!-- 3. ERROR empty state -->
  <div class="empty-state" role="alert">
    <h3 class="empty-state-title">Couldn't load projects</h3>
    <p class="empty-state-description">
      There was a temporary network issue. Your saved data is intact.
    </p>
    <div class="empty-state-actions">
      <button type="button" class="btn btn-primary btn-md">Try again</button>
      <a class="btn btn-ghost btn-md" href="/status">Check status</a>
    </div>
  </div>
</div>"""

    css = """.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 3.5rem 1.5rem;
  gap: 0.75rem;
  max-width: 420px;
  margin: 0 auto;
}
.empty-state-icon { margin-bottom: 0.25rem; }
.empty-state-title { font-size: 1.0625rem; font-weight: 600; color: var(--color-text-primary); line-height: 1.3; margin: 0; }
.empty-state-description { font-size: 0.875rem; color: var(--color-text-secondary); line-height: 1.55; max-width: 340px; margin: 0; }
.empty-state-actions { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; justify-content: center; margin-top: 0.25rem; }"""
    return html, css, ""


def scaffold_toast() -> Tuple[str, str, str]:
    html = """<div class="toast-container" role="region" aria-label="Notifications" aria-live="polite">
  <!-- Success (auto-dismiss 4s) -->
  <div class="toast toast-success" role="status">
    <div class="toast-icon" aria-hidden="true">
      <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
        <path fill-rule="evenodd" d="M8 1a7 7 0 100 14A7 7 0 008 1zM6.5 10.5l-2-2L5.6 7.4 6.5 8.3l3.4-3.4 1.1 1.1L6.5 10.5z" />
      </svg>
    </div>
    <div class="toast-content">
      <p class="toast-title">Project saved</p>
      <p class="toast-description">All changes synced to production.</p>
    </div>
    <button type="button" class="toast-close" aria-label="Dismiss notification">×</button>
  </div>

  <!-- Error (manual dismiss only) -->
  <div class="toast toast-error" role="alert">
    <div class="toast-icon" aria-hidden="true">
      <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
        <path fill-rule="evenodd" d="M8 1a7 7 0 100 14A7 7 0 008 1zM7.25 4.5h1.5v5h-1.5v-5zm0 6.5h1.5v1.5h-1.5V11z" />
      </svg>
    </div>
    <div class="toast-content">
      <p class="toast-title">Failed to save</p>
      <p class="toast-description">Check your connection and retry.</p>
    </div>
    <button type="button" class="toast-action">Retry</button>
    <button type="button" class="toast-close" aria-label="Dismiss notification">×</button>
  </div>

  <!-- Warning -->
  <div class="toast toast-warning" role="status">
    <div class="toast-icon" aria-hidden="true">!</div>
    <div class="toast-content">
      <p class="toast-title">API quota at 90%</p>
    </div>
    <a class="toast-action" href="/billing">Upgrade</a>
    <button type="button" class="toast-close" aria-label="Dismiss notification">×</button>
  </div>

  <!-- Info -->
  <div class="toast toast-info" role="status">
    <div class="toast-icon" aria-hidden="true">i</div>
    <div class="toast-content">
      <p class="toast-title">Update ready</p>
      <p class="toast-description">Reload to apply the latest release.</p>
    </div>
    <button type="button" class="toast-action">Reload</button>
    <button type="button" class="toast-close" aria-label="Dismiss notification">×</button>
  </div>
</div>"""

    css = """.toast-container {
  position: fixed;
  bottom: 1.5rem;
  right: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  z-index: var(--z-toast, 500);
  max-width: 360px;
  width: calc(100% - 2rem);
}
.toast {
  display: flex;
  align-items: flex-start;
  gap: 0.625rem;
  padding: 0.75rem 0.875rem;
  background: var(--color-bg-base);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  animation: toast-enter var(--duration-slow, 300ms) var(--ease-expo-out, ease-out) both;
}
.toast.toast-exit {
  animation: toast-exit var(--duration-normal, 200ms) var(--ease-in, ease-in) both;
}
.toast-icon {
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 2px;
  font-size: 0.75rem;
  font-weight: 700;
}
.toast-success .toast-icon { color: var(--color-success); }
.toast-error   .toast-icon { color: var(--color-error); }
.toast-warning .toast-icon { color: var(--color-warning); }
.toast-info    .toast-icon { color: var(--color-info); }

.toast-content { flex: 1; min-width: 0; }
.toast-title { font-size: 0.875rem; font-weight: 500; color: var(--color-text-primary); margin: 0; line-height: 1.4; }
.toast-description { font-size: var(--text-sm, 0.8125rem); color: var(--color-text-secondary); margin: 2px 0 0; line-height: 1.4; }

.toast-close {
  flex-shrink: 0;
  min-width: 24px;
  min-height: 24px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 1rem;
  color: var(--color-text-tertiary);
  border-radius: var(--radius-sm);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: color var(--transition-hover);
}
.toast-close:hover { color: var(--color-text-primary); }
.toast-close:focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: 1px; }

.toast-action {
  flex-shrink: 0;
  min-height: 28px;
  padding: 0 0.625rem;
  background: none;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs, 0.75rem);
  font-weight: 500;
  color: var(--color-text-secondary);
  cursor: pointer;
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  transition: background-color var(--transition-hover), color var(--transition-hover);
}
.toast-action:hover { background: var(--color-bg-subtle); color: var(--color-text-primary); }
.toast-action:focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: 1px; }

/* GPU-composited properties only (transform + opacity — zero layout thrash) */
@keyframes toast-enter {
  from { transform: translateY(16px) scale(0.96); opacity: 0; }
  to   { transform: translateY(0) scale(1);       opacity: 1; }
}
@keyframes toast-exit {
  from { transform: translateY(0) scale(1);       opacity: 1; }
  to   { transform: translateY(8px) scale(0.96);  opacity: 0; }
}

@media (max-width: 480px) {
  .toast-container { left: 0.75rem; right: 0.75rem; bottom: 0.75rem; max-width: none; width: auto; }
}
@media (prefers-reduced-motion: reduce) {
  .toast, .toast.toast-exit { animation: none; }
}"""
    return html, css, ""


def scaffold_badge() -> Tuple[str, str, str]:
    html = """<div class="badge-demo">
  <span class="badge badge-success"><span class="badge-dot" aria-hidden="true"></span>Active</span>
  <span class="badge badge-warning"><span class="badge-dot" aria-hidden="true"></span>Pending</span>
  <span class="badge badge-error"><span class="badge-dot" aria-hidden="true"></span>Failed</span>
  <span class="badge badge-info"><span class="badge-dot" aria-hidden="true"></span>Syncing</span>
  <span class="badge badge-neutral"><span class="badge-dot" aria-hidden="true"></span>Inactive</span>
  <span class="badge badge-draft">Draft</span>
</div>"""

    css = """.badge-demo { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.3125rem;
  padding: var(--badge-padding, 0.125rem 0.5rem);
  border-radius: var(--badge-border-radius, var(--radius-sm));
  font-size: var(--badge-font-size, var(--text-xs, 0.75rem));
  font-weight: var(--badge-font-weight, 500);
  line-height: 1.4;
  white-space: nowrap;
}
.badge-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
.badge-success { background: var(--color-success-subtle); color: var(--color-success); }
.badge-success .badge-dot { background: var(--color-success); }
.badge-warning { background: var(--color-warning-subtle); color: var(--color-warning); }
.badge-warning .badge-dot { background: var(--color-warning); }
.badge-error { background: var(--color-error-subtle); color: var(--color-error); }
.badge-error .badge-dot { background: var(--color-error); }
.badge-info { background: var(--color-info-subtle); color: var(--color-info); }
.badge-info .badge-dot { background: var(--color-info); }
.badge-neutral { background: var(--color-bg-muted); color: var(--color-text-secondary); }
.badge-neutral .badge-dot { background: var(--color-text-tertiary); }
.badge-draft { background: transparent; color: var(--color-text-secondary); border: 1px dashed var(--color-border-strong); }"""
    return html, css, ""


def scaffold_nav_item() -> Tuple[str, str, str]:
    html = """<nav class="sidebar-nav" aria-label="Primary">
  <div class="nav-section">
    <p class="nav-section-label">Workspace</p>
    <a class="nav-item is-active" href="/dashboard" aria-current="page">
      <svg class="nav-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
        <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
      </svg>
      <span class="nav-label">Overview</span>
    </a>
    <a class="nav-item" href="/deployments">
      <svg class="nav-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
        <path d="M12 2L2 7l10 5 10-5-10-5z" /><path d="M2 17l10 5 10-5" /><path d="M2 12l10 5 10-5" />
      </svg>
      <span class="nav-label">Deployments</span>
      <span class="nav-count" aria-label="3 running">3</span>
    </a>
    <span class="nav-item is-disabled" aria-disabled="true" title="Upgrade to Team plan to unlock audit logs">
      <svg class="nav-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
        <rect x="3" y="11" width="18" height="11" rx="2" /><path d="M7 11V7a5 5 0 0110 0v4" />
      </svg>
      <span class="nav-label">Audit Logs</span>
    </span>
  </div>
</nav>"""

    css = """.sidebar-nav {
  width: var(--size-sidebar-width, 240px);
  padding: 0.75rem;
  background: var(--nav-bg, var(--color-bg-subtle));
  border-right: 1px solid var(--nav-border, var(--color-border));
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.nav-section { display: flex; flex-direction: column; gap: 2px; }
.nav-section-label {
  font-size: 0.6875rem;
  font-weight: 600;
  color: var(--color-text-tertiary);
  padding: 0.25rem 0.625rem;
  margin: 0 0 0.25rem;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 36px;
  padding: var(--nav-item-padding, 0.5rem 0.625rem);
  border-radius: var(--nav-item-radius, var(--radius-md));
  color: var(--color-text-secondary);
  font-size: 0.875rem;
  font-weight: 400;
  text-decoration: none;
  transition: background-color var(--transition-hover), color var(--transition-hover);
}
.nav-item:hover:not(.is-disabled) {
  background: var(--nav-item-hover-bg, var(--color-bg-muted));
  color: var(--color-text-primary);
}
.nav-item:focus-visible {
  outline: 2px solid var(--color-border-focus);
  outline-offset: -2px;
}
.nav-item.is-active,
.nav-item[aria-current="page"] {
  background: var(--nav-item-active-bg, var(--color-accent-subtle));
  color: var(--nav-item-active-text, var(--color-accent-text));
  font-weight: 500;
  box-shadow: inset 3px 0 0 var(--nav-item-active-border, var(--color-accent));
}
.nav-item.is-disabled { opacity: 0.5; cursor: not-allowed; }
.nav-icon { flex-shrink: 0; }
.nav-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.nav-count {
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  padding: 0.0625rem 0.375rem;
  border-radius: var(--radius-full, 9999px);
  background: var(--color-bg-muted);
  color: var(--color-text-secondary);
}
@media (prefers-reduced-motion: reduce) { .nav-item { transition: none; } }"""
    return html, css, ""


def scaffold_modal() -> Tuple[str, str, str]:
    html = """<div>
  <button type="button" class="btn btn-danger btn-md" onclick="document.getElementById('confirm-modal').showModal()">
    Delete project
  </button>

  <!-- Native <dialog> handles top-layer stacking, Escape key, focus management, and ::backdrop -->
  <dialog id="confirm-modal" class="saas-dialog" aria-labelledby="confirm-modal-title" aria-describedby="confirm-modal-desc">
    <form method="dialog" class="dialog-panel">
      <header class="dialog-header">
        <h2 id="confirm-modal-title" class="dialog-title">Delete "Northwind API"?</h2>
        <button type="submit" value="cancel" class="dialog-close" aria-label="Close dialog">×</button>
      </header>
      <div class="dialog-body">
        <p id="confirm-modal-desc" class="dialog-text">
          This permanently deletes all deployment history, environment variables, and webhook logs. This action cannot be undone.
        </p>
      </div>
      <footer class="dialog-footer">
        <button type="submit" value="cancel" class="btn btn-secondary btn-md">Cancel</button>
        <button type="submit" value="confirm" class="btn btn-danger btn-md">Delete permanently</button>
      </footer>
    </form>
  </dialog>
</div>"""

    css = """.saas-dialog {
  width: min(480px, calc(100vw - 2rem));
  padding: 0;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl, 12px);
  background: var(--color-bg-base);
  color: var(--color-text-primary);
  box-shadow: var(--shadow-modal);
  opacity: 0;
  transform: scale(0.96) translateY(6px);
  transition:
    opacity var(--duration-normal, 200ms) var(--ease-expo-out, ease-out),
    transform var(--duration-normal, 200ms) var(--ease-expo-out, ease-out),
    overlay var(--duration-normal, 200ms) allow-discrete,
    display var(--duration-normal, 200ms) allow-discrete;
}
.saas-dialog[open] {
  opacity: 1;
  transform: scale(1) translateY(0);
}
@starting-style {
  .saas-dialog[open] {
    opacity: 0;
    transform: scale(0.96) translateY(6px);
  }
}
.saas-dialog::backdrop {
  background: rgba(0, 0, 0, 0.45);
  backdrop-filter: blur(2px);
}

.dialog-panel { display: flex; flex-direction: column; }
.dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.125rem 1.25rem;
  border-bottom: 1px solid var(--color-border);
}
.dialog-title { font-size: 1rem; font-weight: 600; margin: 0; color: var(--color-text-primary); }
.dialog-close {
  min-width: 32px;
  min-height: 32px;
  border: none;
  background: none;
  color: var(--color-text-tertiary);
  font-size: 1.25rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}
.dialog-close:hover { background: var(--color-bg-subtle); color: var(--color-text-primary); }
.dialog-close:focus-visible { outline: 2px solid var(--color-border-focus); outline-offset: 2px; }

.dialog-body { padding: 1.25rem; }
.dialog-text { margin: 0; font-size: 0.875rem; line-height: 1.55; color: var(--color-text-secondary); }
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  padding: 0.875rem 1.25rem;
  background: var(--color-bg-subtle);
  border-top: 1px solid var(--color-border);
}

@media (prefers-reduced-motion: reduce) {
  .saas-dialog { transition: none; }
}"""

    js = """const modal = document.getElementById('confirm-modal');
// Close on backdrop click
modal?.addEventListener('click', (e) => {
  if (e.target === modal) modal.close('cancel');
});"""
    return html, css, js


def scaffold_skeleton() -> Tuple[str, str, str]:
    html = """<div class="skeleton-demo" aria-busy="true" aria-label="Loading dashboard content">
  <!-- Card skeleton -->
  <div class="skeleton-card">
    <div class="skeleton-row">
      <div class="skeleton skeleton-avatar"></div>
      <div class="skeleton-stack">
        <div class="skeleton skeleton-line" style="width: 45%;"></div>
        <div class="skeleton skeleton-line skeleton-line-sm" style="width: 70%;"></div>
      </div>
    </div>
    <div class="skeleton skeleton-block"></div>
  </div>

  <!-- Table rows skeleton -->
  <div class="skeleton-table">
    <div class="skeleton-table-row">
      <div class="skeleton skeleton-line" style="width: 18%;"></div>
      <div class="skeleton skeleton-line" style="width: 36%;"></div>
      <div class="skeleton skeleton-line" style="width: 16%;"></div>
      <div class="skeleton skeleton-line" style="width: 14%;"></div>
    </div>
    <div class="skeleton-table-row">
      <div class="skeleton skeleton-line" style="width: 18%;"></div>
      <div class="skeleton skeleton-line" style="width: 32%;"></div>
      <div class="skeleton skeleton-line" style="width: 16%;"></div>
      <div class="skeleton skeleton-line" style="width: 14%;"></div>
    </div>
  </div>
</div>"""

    css = """.skeleton-demo { display: flex; flex-direction: column; gap: 1rem; max-width: 640px; }
.skeleton {
  background: linear-gradient(90deg, var(--color-bg-muted) 25%, var(--color-bg-subtle) 50%, var(--color-bg-muted) 75%);
  background-size: 200% 100%;
  animation: skeleton-shimmer 1.5s ease-in-out infinite;
  border-radius: var(--radius-sm);
}
.skeleton-card {
  padding: 1.25rem;
  border: 1px solid var(--color-border);
  border-radius: var(--card-radius, var(--radius-lg));
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.skeleton-row { display: flex; align-items: center; gap: 0.75rem; }
.skeleton-stack { flex: 1; display: flex; flex-direction: column; gap: 0.5rem; }
.skeleton-avatar { width: 40px; height: 40px; border-radius: 50%; flex-shrink: 0; }
.skeleton-line { height: 0.875rem; }
.skeleton-line-sm { height: 0.75rem; }
.skeleton-block { height: 96px; border-radius: var(--radius-md); }
.skeleton-table {
  border: 1px solid var(--color-border);
  border-radius: var(--card-radius, var(--radius-lg));
  overflow: hidden;
}
.skeleton-table-row {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.875rem 1rem;
  border-bottom: 1px solid var(--color-border);
}
.skeleton-table-row:last-child { border-bottom: none; }

@keyframes skeleton-shimmer {
  from { background-position: 200% 0; }
  to   { background-position: -200% 0; }
}
@media (prefers-reduced-motion: reduce) {
  .skeleton { animation: none; background: var(--color-bg-muted); }
}"""
    return html, css, ""


def scaffold_command_palette() -> Tuple[str, str, str]:
    html = """<div>
  <button type="button" class="btn btn-secondary btn-md" id="cmdk-trigger">
    Search commands <kbd class="cmdk-kbd">⌘K</kbd>
  </button>

  <dialog id="cmdk-dialog" class="cmdk-dialog" role="dialog" aria-modal="true" aria-label="Command palette">
    <div class="cmdk-header">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <circle cx="11" cy="11" r="8" /><path d="M21 21l-4.35-4.35" />
      </svg>
      <input
        id="cmdk-input"
        class="cmdk-input"
        type="text"
        role="combobox"
        aria-expanded="true"
        aria-controls="cmdk-listbox"
        aria-activedescendant="cmdk-opt-0"
        aria-autocomplete="list"
        placeholder="Type a command or search..."
      />
      <kbd class="cmdk-kbd">Esc</kbd>
    </div>

    <ul id="cmdk-listbox" class="cmdk-list" role="listbox" aria-label="Commands">
      <li id="cmdk-opt-0" class="cmdk-item is-selected" role="option" aria-selected="true">
        <span>Create new project</span>
        <kbd class="cmdk-kbd">C</kbd>
      </li>
      <li id="cmdk-opt-1" class="cmdk-item" role="option" aria-selected="false">
        <span>Go to Billing &amp; Usage</span>
        <kbd class="cmdk-kbd">G B</kbd>
      </li>
      <li id="cmdk-opt-2" class="cmdk-item" role="option" aria-selected="false">
        <span>Invite team member</span>
        <kbd class="cmdk-kbd">I</kbd>
      </li>
    </ul>
  </dialog>
</div>"""

    css = """.cmdk-dialog {
  width: min(540px, calc(100vw - 2rem));
  margin-top: 12vh;
  padding: 0;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-xl, 12px);
  background: var(--color-bg-base);
  color: var(--color-text-primary);
  box-shadow: var(--shadow-modal);
  overflow: hidden;
}
.cmdk-dialog::backdrop { background: rgba(0, 0, 0, 0.45); backdrop-filter: blur(2px); }

.cmdk-header {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--color-border);
  color: var(--color-text-tertiary);
}
.cmdk-input {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 0.9375rem;
  font-family: var(--font-sans);
  color: var(--color-text-primary);
  outline: none;
}
.cmdk-list { list-style: none; margin: 0; padding: 0.5rem; max-height: 320px; overflow-y: auto; }
.cmdk-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.625rem 0.75rem;
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  color: var(--color-text-primary);
  cursor: pointer;
}
.cmdk-item.is-selected,
.cmdk-item[aria-selected="true"] {
  background: var(--color-accent-subtle);
  color: var(--color-accent-text);
}
.cmdk-kbd {
  font-family: var(--font-mono);
  font-size: 0.6875rem;
  padding: 0.125rem 0.375rem;
  border-radius: var(--radius-xs, 4px);
  border: 1px solid var(--color-border);
  background: var(--color-bg-subtle);
  color: var(--color-text-secondary);
}"""

    js = """const dialog = document.getElementById('cmdk-dialog');
const trigger = document.getElementById('cmdk-trigger');
const input = document.getElementById('cmdk-input');
const items = () => Array.from(document.querySelectorAll('#cmdk-listbox .cmdk-item:not([hidden])'));

function setActive(index) {
  const visible = items();
  if (!visible.length) return;
  const clamped = (index + visible.length) % visible.length;
  visible.forEach((el, i) => {
    const active = i === clamped;
    el.classList.toggle('is-selected', active);
    el.setAttribute('aria-selected', String(active));
    if (active) input?.setAttribute('aria-activedescendant', el.id);
  });
}

function openPalette() {
  dialog?.showModal();
  input?.focus();
  setActive(0);
}

trigger?.addEventListener('click', openPalette);
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    dialog?.open ? dialog.close() : openPalette();
  }
});
input?.addEventListener('input', () => {
  const q = input.value.trim().toLowerCase();
  document.querySelectorAll('#cmdk-listbox .cmdk-item').forEach((el) => {
    el.hidden = q !== '' && !el.textContent.toLowerCase().includes(q);
  });
  setActive(0);
});
input?.addEventListener('keydown', (e) => {
  const visible = items();
  const cur = visible.findIndex((el) => el.getAttribute('aria-selected') === 'true');
  if (e.key === 'ArrowDown') { e.preventDefault(); setActive(cur + 1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(cur - 1); }
  else if (e.key === 'Enter' && visible[cur]) { e.preventDefault(); dialog?.close(visible[cur].id); }
});
dialog?.addEventListener('click', (e) => { if (e.target === dialog) dialog.close(); });"""
    return html, css, js


SCAFFOLD_MAP = {
    "button": scaffold_button,
    "input": scaffold_input,
    "form-field": scaffold_form_field,
    "stat-card": scaffold_stat_card,
    "data-table": scaffold_data_table,
    "empty-state": scaffold_empty_state,
    "toast": scaffold_toast,
    "badge": scaffold_badge,
    "nav-item": scaffold_nav_item,
    "modal": scaffold_modal,
    "skeleton": scaffold_skeleton,
    "command-palette": scaffold_command_palette,
}


# ─────────────────────────────────────────
# Framework formatters
# ─────────────────────────────────────────

def _html_to_jsx(html: str) -> str:
    """Convert standard HTML markup snippet to valid React JSX."""
    jsx = re.sub(r"<!--([\s\S]*?)-->", lambda m: f"{{/* {m.group(1).strip()} */}}", html)
    jsx = re.sub(r"\bclass=", "className=", jsx)
    jsx = re.sub(r"\bfor=", "htmlFor=", jsx)
    jsx = re.sub(r"\btabindex=", "tabIndex=", jsx)
    jsx = re.sub(r"\bmaxlength=", "maxLength=", jsx)
    jsx = re.sub(r"\bnovalidate\b", "noValidate", jsx)
    jsx = re.sub(r"\bstroke-width=", "strokeWidth=", jsx)
    jsx = re.sub(r"\bstroke-linecap=", "strokeLinecap=", jsx)
    jsx = re.sub(r"\bfill-rule=", "fillRule=", jsx)
    jsx = re.sub(r"\bclip-rule=", "clipRule=", jsx)
    # Convert inline style="..." to style={{ ... }}
    def _style_repl(match: re.Match) -> str:
        pairs = []
        for decl in match.group(1).split(";"):
            if ":" not in decl:
                continue
            prop, val = decl.split(":", 1)
            camel = re.sub(r"-([a-z])", lambda x: x.group(1).upper(), prop.strip())
            pairs.append(f"{camel}: '{val.strip()}'")
        return "style={{ " + ", ".join(pairs) + " }}"

    jsx = re.sub(r'style="([^"]*)"', _style_repl, jsx)
    # Convert inline onclick="..." strings to placeholder React handlers
    jsx = re.sub(r'onclick="([^"]*)"', r"onClick={() => { /* \1 */ }}", jsx)
    return jsx


def format_output(component: str, html: str, css: str, js: str, framework: str, theme: str) -> str:
    theme_css = _resolve_theme_css(theme)
    full_css = f"{theme_css}\n{css}".strip() if theme_css else css
    comp_name = "".join(w.title() for w in component.split("-"))
    theme_note = f" | Theme: {theme}" if theme and theme != "default" else ""

    if framework == "html":
        parts = [
            f"<!-- ══════════════════════════════════════════════\n"
            f"     {component.upper()} COMPONENT{theme_note}\n"
            f"     Generated by component_scaffold.py\n"
            f"     ══════════════════════════════════════════════ -->\n",
            html,
            f"\n<style>\n{full_css}\n</style>",
        ]
        if js:
            parts.append(f"\n<script>\n{js}\n</script>")
        return "\n".join(parts) + "\n"

    if framework == "react":
        jsx = _html_to_jsx(html)
        indented_jsx = "\n".join(f"    {line}" if line.strip() else "" for line in jsx.splitlines())
        js_note = f"\n  // Interactive behavior reference:\n  // Wire handlers into React state/refs (see HTML script behavior below).\n" if js else ""
        return f"""// {comp_name}.tsx — Generated by component_scaffold.py ({component}{theme_note})
// Pair with {comp_name}.module.css or standard CSS imported below.
import './{component}.css';

export default function {comp_name}() {{{js_note}
  return (
{indented_jsx}
  );
}}

/* ── {component}.css (Standard CSS / CSS Modules) ──
{full_css}
*/
"""

    if framework == "vue":
        script_body = f"// Port DOM interactions into Vue refs/events:\n{js}" if js else f"// {comp_name} component logic"
        return f"""<!-- {comp_name}.vue — Generated by component_scaffold.py ({component}{theme_note}) -->
<script setup lang="ts">
{script_body}
</script>

<template>
{html}
</template>

<style scoped>
{full_css}
</style>
"""

    if framework == "svelte":
        script_body = f"// Port DOM interactions into Svelte 5 $state / event handlers:\n{js}" if js else f"// {comp_name} component logic"
        return f"""<!-- {comp_name}.svelte — Generated by component_scaffold.py ({component}{theme_note}) -->
<script lang="ts">
{script_body}
</script>

{html}

<style>
{full_css}
</style>
"""

    return html


# ─────────────────────────────────────────
# CLI
# ─────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Scaffold a SaaS UI component with all interaction & accessibility states"
    )
    parser.add_argument("--component", "-c", help="Component to scaffold")
    parser.add_argument(
        "--framework", "-f",
        choices=["html", "react", "vue", "svelte"],
        default="html",
        help="Target framework (default: html)",
    )
    parser.add_argument(
        "--theme", "-t",
        default="default",
        help="Optional aesthetic preset from token_generator.py (e.g. dark-terminal, warm-editorial)",
    )
    parser.add_argument("--output", "-o", help="Output file path (default: stdout)")
    parser.add_argument("--list", action="store_true", help="List all 12 available components")
    args = parser.parse_args()

    if args.list:
        print("\nAvailable components:\n")
        for name, desc in COMPONENTS.items():
            print(f"  {name:<20} — {desc}")
        print()
        return

    if not args.component:
        parser.print_help()
        sys.exit(1)

    component = args.component.lower()
    if component not in SCAFFOLD_MAP:
        print(f"Component '{component}' not found. Use --list to see available components.", file=sys.stderr)
        print(f"Available: {', '.join(SCAFFOLD_MAP.keys())}", file=sys.stderr)
        sys.exit(1)

    html, css, js = SCAFFOLD_MAP[component]()
    output = format_output(component, html, css, js, args.framework, args.theme)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"✅ {component} ({args.framework}) scaffold written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
