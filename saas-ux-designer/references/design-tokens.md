# Design Token Systems Reference

Complete, production-ready token architecture for SaaS products — covering CSS custom properties, OKLCH & `light-dark()`, Tailwind CSS v4 `@theme`, and W3C DTCG 1.0 JSON.

## Table of Contents
1. [Token Architecture Philosophy](#1-token-architecture-philosophy)
2. [Base Token Layer (Primitives)](#2-base-token-layer-primitives)
3. [Semantic Token Layer (Light & Dark Mode)](#3-semantic-token-layer-light--dark-mode)
4. [Modern CSS Color & Theming (`oklch()`, `color-mix()`, `light-dark()`)](#4-modern-css-color--theming-oklch-color-mix-light-dark)
5. [Component Token Layer](#5-component-token-layer)
6. [Typography Scale Tokens (`rem`)](#6-typography-scale-tokens-rem)
7. [Spacing, Sizing & Z-Index Tokens](#7-spacing-sizing--z-index-tokens)
8. [Motion & Animation Tokens](#8-motion--animation-tokens)
9. [Shadow System](#9-shadow-system)
10. [Tailwind CSS v4 `@theme` & W3C DTCG 1.0 JSON](#10-tailwind-css-v4-theme--w3c-dtcg-10-json)

---

## 1. Token Architecture Philosophy

Tokens live in three strict layers:

```text
Primitives → Semantic → Component

--brand-500                (primitive: raw palette value)
  └─ --color-accent        (semantic: role/meaning)
       └─ --btn-primary-bg (component: specific usage)
```

**Rules:**
- Components reference semantic tokens (or component tokens), never primitives or raw hex values.
- Semantic tokens reference primitives (or `color-mix()`/`light-dark()` built from primitives), never stray raw hex values.
- Dark mode overrides only the semantic layer; component CSS stays untouched.
- Token names here match `scripts/token_generator.py` and `scripts/component_scaffold.py`.

---

## 2. Base Token Layer (Primitives)

```css
/* ======================
   COLOR PRIMITIVES
   ====================== */
:root {
  /* Warm neutral scale (Light -> Dark) */
  --gray-0:    #ffffff;
  --gray-50:   #fafaf9;
  --gray-100:  #f5f4f1;
  --gray-200:  #e8e5df;
  --gray-300:  #d4cfc7;
  --gray-400:  #b8b0a5;
  --gray-500:  #78716c;
  --gray-600:  #57534e;
  --gray-700:  #44403c;
  --gray-800:  #292524;
  --gray-850:  #1e1c1a;
  --gray-900:  #161412;
  --gray-950:  #0e0d0c;

  /* Blue scale */
  --blue-50:   #eff6ff;
  --blue-200:  #bfdbfe;
  --blue-400:  #60a5fa;
  --blue-600:  #2563eb;
  --blue-700:  #1d4ed8;
  --blue-950:  #0c1a30;

  /* Green scale */
  --green-50:  #f0fdf4;
  --green-400: #4ade80;
  --green-600: #16a34a;
  --green-950: #0a2012;

  /* Red scale */
  --red-50:    #fef2f2;
  --red-400:   #f87171;
  --red-600:   #dc2626;
  --red-700:   #b91c1c;
  --red-950:   #240d0d;

  /* Amber scale */
  --amber-50:  #fffbeb;
  --amber-400: #fbbf24;
  --amber-600: #b45309;
  --amber-950: #23180a;

  /* Brand accent primitives (customize per aesthetic) */
  --brand-50:  #fff3ed;
  --brand-400: #e8885c;
  --brand-500: #c9622f;
  --brand-600: #a84e25;
  --brand-700: #8c3e1b;
  --brand-950: #2a160c;
}
```

---

## 3. Semantic Token Layer (Light & Dark Mode)

> **CSS Syntax Note:** Never combine a selector and an `@media` query in one comma-separated rule (`[data-theme="dark"], @media (...)` is invalid CSS and browsers discard the entire block). Always declare `[data-theme="dark"]` and `@media (prefers-color-scheme: dark)` as separate rules.

```css
/* ======================
   LIGHT MODE SEMANTICS
   ====================== */
:root,
[data-theme="light"] {
  color-scheme: light;

  /* Backgrounds */
  --color-bg-base:    var(--gray-50);
  --color-bg-subtle:  var(--gray-100);
  --color-bg-muted:   var(--gray-200);
  --color-bg-inverse: var(--gray-950);

  /* Borders */
  --color-border:        var(--gray-200);
  --color-border-subtle: var(--gray-100);
  --color-border-strong: var(--gray-400);
  --color-border-focus:  var(--brand-500);

  /* Text */
  --color-text-primary:    var(--gray-950);
  --color-text-secondary:  var(--gray-600);
  --color-text-tertiary:   var(--gray-500);
  --color-text-disabled:   var(--gray-400);
  --color-text-inverse:    var(--gray-50);
  --color-text-link:       var(--brand-500);
  --color-text-link-hover: var(--brand-600);

  /* Brand / Accent */
  --color-accent:        var(--brand-500);
  --color-accent-hover:  var(--brand-600);
  --color-accent-subtle: var(--brand-50);
  --color-accent-text:   var(--brand-700);

  /* Semantic states */
  --color-success:        var(--green-600);
  --color-success-subtle: var(--green-50);
  --color-success-border: var(--green-400);

  --color-warning:        var(--amber-600);
  --color-warning-subtle: var(--amber-50);
  --color-warning-border: var(--amber-400);

  --color-error:          var(--red-600);
  --color-error-subtle:   var(--red-50);
  --color-error-border:   var(--red-400);

  --color-info:           var(--blue-600);
  --color-info-subtle:    var(--blue-50);
  --color-info-border:    var(--blue-200);
}

/* ======================
   DARK MODE SEMANTICS
   Explicit theme attribute
   ====================== */
[data-theme="dark"] {
  color-scheme: dark;

  --color-bg-base:    var(--gray-950);
  --color-bg-subtle:  var(--gray-900);
  --color-bg-muted:   var(--gray-850);
  --color-bg-inverse: var(--gray-100);

  --color-border:        var(--gray-800);
  --color-border-subtle: var(--gray-850);
  --color-border-strong: var(--gray-600);
  --color-border-focus:  var(--brand-400);

  --color-text-primary:    var(--gray-50);
  --color-text-secondary:  var(--gray-300);
  --color-text-tertiary:   var(--gray-400);
  --color-text-disabled:   var(--gray-600);
  --color-text-inverse:    var(--gray-950);
  --color-text-link:       var(--brand-400);
  --color-text-link-hover: var(--brand-500);

  --color-accent:        var(--brand-400);
  --color-accent-hover:  var(--brand-500);
  --color-accent-subtle: var(--brand-950);
  --color-accent-text:   var(--brand-400);

  --color-success:        var(--green-400);
  --color-success-subtle: var(--green-950);
  --color-warning:        var(--amber-400);
  --color-warning-subtle: var(--amber-950);
  --color-error:          var(--red-400);
  --color-error-subtle:   var(--red-950);
  --color-info:           var(--blue-400);
  --color-info-subtle:    var(--blue-950);
}

/* OS dark-mode fallback when user hasn't forced light mode */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --color-bg-base:    var(--gray-950);
    --color-bg-subtle:  var(--gray-900);
    --color-bg-muted:   var(--gray-850);
    --color-border:     var(--gray-800);
    --color-border-strong: var(--gray-600);
    --color-text-primary:   var(--gray-50);
    --color-text-secondary: var(--gray-300);
    --color-text-tertiary:  var(--gray-400);
    --color-accent:         var(--brand-400);
    --color-accent-hover:   var(--brand-500);
    --color-accent-subtle:  var(--brand-950);
    --color-accent-text:    var(--brand-400);
  }
}
```

---

## 4. Modern CSS Color & Theming (`oklch()`, `color-mix()`, `light-dark()`)

Modern Baseline CSS eliminates duplicated dark-mode blocks and fragile hex-alpha hacks (like `var(--color-error)33`, which is invalid CSS):

```css
:root {
  color-scheme: light dark;

  /* Single-line light/dark tokens with OKLCH perceptual uniformity */
  --color-bg-base: light-dark(oklch(98.2% 0.005 85), oklch(14.5% 0.008 60));
  --color-text-primary: light-dark(oklch(19% 0.01 60), oklch(94% 0.008 85));
  --color-accent: light-dark(oklch(55% 0.14 42), oklch(72% 0.13 42));

  /* Derived hover & focus tints via color-mix() — works with ANY CSS variable */
  --color-accent-hover: color-mix(in oklch, var(--color-accent) 85%, black);
  --shadow-focus: 0 0 0 3px color-mix(in oklch, var(--color-border-focus) 28%, transparent);
  --shadow-focus-error: 0 0 0 3px color-mix(in oklch, var(--color-error) 28%, transparent);
}
```

---

## 5. Component Token Layer

```css
:root {
  /* Buttons */
  --btn-primary-bg:       var(--color-accent);
  --btn-primary-bg-hover: var(--color-accent-hover);
  --btn-primary-hover:    var(--color-accent-hover);
  --btn-primary-text:     var(--gray-0);
  --btn-radius:           var(--radius-md);
  --btn-border-radius:    var(--radius-md);

  /* Inputs */
  --input-bg:            var(--color-bg-base);
  --input-text:          var(--color-text-primary);
  --input-border:        var(--color-border-strong);
  --input-border-focus:  var(--color-border-focus);
  --input-border-error:  var(--color-error);
  --input-radius:        var(--radius-md);
  --input-border-radius: var(--radius-md);
  --input-padding:       0.5rem 0.75rem;
  --input-font-size:     0.875rem;

  /* Cards */
  --card-bg:            var(--color-bg-base);
  --card-border:        var(--color-border);
  --card-radius:        var(--radius-lg);
  --card-border-radius: var(--radius-lg);
  --card-shadow:        var(--shadow-card);
  --card-padding:       var(--space-5);

  /* Navigation */
  --nav-bg:                 var(--color-bg-subtle);
  --nav-border:             var(--color-border);
  --nav-item-padding:       0.5rem 0.75rem;
  --nav-item-radius:        var(--radius-md);
  --nav-item-hover-bg:      var(--color-bg-muted);
  --nav-item-active-bg:     var(--color-accent-subtle);
  --nav-item-active-text:   var(--color-accent-text);
  --nav-item-active-border: var(--color-accent);

  /* Badges & Tables */
  --badge-border-radius: var(--radius-sm);
  --badge-padding:       0.125rem 0.5rem;
  --badge-font-size:     var(--text-xs);
  --badge-font-weight:   var(--weight-medium);
  --table-header-bg:     var(--color-bg-subtle);
  --table-border:        var(--color-border);
  --table-row-hover-bg:  var(--color-bg-subtle);
  --table-cell-padding:  0.625rem 1rem;
}
```

---

## 6. Typography Scale Tokens (`rem`)

Always define font sizes in **`rem`** so users' browser default font-size preferences scale cleanly (WCAG 1.4.4 Resize Text):

```css
:root {
  --font-display: 'Instrument Serif', 'Playfair Display', Georgia, serif;
  --font-sans:    'Plus Jakarta Sans', 'DM Sans', system-ui, sans-serif;
  --font-mono:    'IBM Plex Mono', 'JetBrains Mono', monospace;

  /* Practical UI scale (~1.25 Major Third progression from 15px/0.9375rem base) */
  --text-xs:   0.75rem;    /* 12px — labels, badges, metadata */
  --text-sm:   0.8125rem;  /* 13px — table cells, secondary labels */
  --text-base: 0.9375rem;  /* 15px — body copy */
  --text-md:   1rem;       /* 16px — emphasized body */
  --text-lg:   1.125rem;   /* 18px — card titles */
  --text-xl:   1.25rem;    /* 20px — section headings */
  --text-2xl:  1.5rem;     /* 24px — page titles */
  --text-3xl:  1.875rem;   /* 30px — feature headings */
  --text-4xl:  2.375rem;   /* 38px — display headings */
  --text-5xl:  3rem;       /* 48px — hero headings */
  --text-6xl:  4rem;       /* 64px — large display */

  --weight-light:    300;
  --weight-normal:   400;
  --weight-medium:   500;
  --weight-semibold: 600;
  --weight-bold:     700;
  --weight-heavy:    800;
  --weight-black:    900;

  --leading-none:    1;
  --leading-tight:   1.15;
  --leading-snug:    1.3;
  --leading-normal:  1.5;
  --leading-relaxed: 1.65;

  --tracking-tighter: -0.04em;
  --tracking-tight:   -0.02em;
  --tracking-normal:   0em;
  --tracking-wide:    +0.04em;
}
```

---

## 7. Spacing, Sizing & Z-Index Tokens

```css
:root {
  /* 8px base grid (4px = 0.25rem half-step) */
  --space-1:  0.25rem;  /* 4px */
  --space-2:  0.5rem;   /* 8px */
  --space-3:  0.75rem;  /* 12px */
  --space-4:  1rem;     /* 16px */
  --space-5:  1.25rem;  /* 20px */
  --space-6:  1.5rem;   /* 24px */
  --space-8:  2rem;     /* 32px */
  --space-10: 2.5rem;   /* 40px */
  --space-12: 3rem;     /* 48px */
  --space-16: 4rem;     /* 64px */
  --space-20: 5rem;     /* 80px */
  --space-24: 6rem;     /* 96px */
  --space-32: 8rem;     /* 128px */

  /* Radii */
  --radius-none: 0px;
  --radius-xs:   2px;
  --radius-sm:   4px;
  --radius-md:   6px;
  --radius-lg:   10px;
  --radius-xl:   14px;
  --radius-full: 9999px;

  /* Layout & WCAG 2.2 sizing */
  --size-sidebar-width:     240px;
  --size-sidebar-collapsed: 64px;
  --size-topnav-height:     56px;
  --size-content-max:       1200px;
  --size-content-prose:     65ch;
  --size-target-min-aa:     24px;  /* WCAG 2.2 2.5.8 minimum */
  --size-touch-target:      44px;  /* Recommended touch target */

  /* Z-index scale (native <dialog> / popover use top layer automatically) */
  --z-base:     0;
  --z-raised:   10;
  --z-dropdown: 100;
  --z-sticky:   200;
  --z-overlay:  300;
  --z-modal:    400;
  --z-toast:    500;
  --z-tooltip:  600;
}
```

---

## 8. Motion & Animation Tokens

```css
:root {
  --duration-instant: 80ms;
  --duration-fast:    120ms;
  --duration-normal:  200ms;
  --duration-slow:    300ms;
  --duration-slower:  400ms;

  --ease-in:       cubic-bezier(0.4, 0, 1, 1);
  --ease-out:      cubic-bezier(0, 0, 0.2, 1);
  --ease-in-out:   cubic-bezier(0.4, 0, 0.2, 1);
  --ease-expo-out: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-bounce:   cubic-bezier(0.34, 1.56, 0.64, 1);
  --ease-back:     cubic-bezier(0.36, 0, 0.66, -0.56);

  --transition-hover: var(--duration-fast) var(--ease-out);
  --transition-enter: var(--duration-slow) var(--ease-expo-out);
  --transition-exit:  var(--duration-normal) var(--ease-in);
}

@media (prefers-reduced-motion: reduce) {
  :root {
    --duration-instant: 0ms;
    --duration-fast:    0ms;
    --duration-normal:  0ms;
    --duration-slow:    0ms;
    --duration-slower:  0ms;
  }
}
```

---

## 9. Shadow System

```css
:root {
  --shadow-none: none;
  --shadow-xs:   0 1px 2px rgba(0, 0, 0, 0.04);
  --shadow-sm:   0 1px 3px rgba(0, 0, 0, 0.06), 0 1px 2px rgba(0, 0, 0, 0.04);
  --shadow-md:   0 4px 6px rgba(0, 0, 0, 0.05), 0 2px 4px rgba(0, 0, 0, 0.04);
  --shadow-lg:   0 10px 15px rgba(0, 0, 0, 0.07), 0 4px 6px rgba(0, 0, 0, 0.05);
  --shadow-xl:   0 20px 25px rgba(0, 0, 0, 0.08), 0 8px 10px rgba(0, 0, 0, 0.04);

  --shadow-card:        var(--shadow-sm);
  --shadow-hover:       var(--shadow-md);
  --shadow-modal:       0 20px 60px rgba(0, 0, 0, 0.18), 0 0 0 1px var(--color-border);
  --shadow-focus:       0 0 0 3px color-mix(in oklch, var(--color-border-focus) 28%, transparent);
  --shadow-focus-error: 0 0 0 3px color-mix(in oklch, var(--color-error) 28%, transparent);
}
```

---

## 10. Tailwind CSS v4 `@theme` & W3C DTCG 1.0 JSON

### Tailwind CSS v4 CSS-First Tokens
In Tailwind v4, declare design tokens directly in CSS with `@theme` (replacing `tailwind.config.js`). Generate a full file with `python scripts/token_generator.py --aesthetic "warm editorial" --format tailwind`:

```css
@import "tailwindcss";

@theme {
  --color-canvas: var(--color-bg-base);
  --color-surface: var(--color-bg-subtle);
  --color-ink: var(--color-text-primary);
  --color-accent: var(--color-accent);
  --font-display: 'Instrument Serif', Georgia, serif;
  --font-sans: 'Plus Jakarta Sans', system-ui, sans-serif;
  --font-mono: 'IBM Plex Mono', monospace;
  --radius-md: 6px;
}
```

### W3C DTCG 1.0 JSON Format
For cross-platform design-tool sync (Figma Variables, Style Dictionary v4+, Terrazzo), use the **W3C Design Tokens Community Group 1.0** format (`$value`, `$type`, `$description`, `$extensions`) instead of legacy `value`/`type`. Generate with `python scripts/token_generator.py --aesthetic "warm editorial" --format json`:

```json
{
  "color": {
    "$type": "color",
    "accent": {
      "base": {
        "$value": "#c9622f",
        "$extensions": { "mode.dark": "#e8885c" }
      }
    }
  }
}
```
