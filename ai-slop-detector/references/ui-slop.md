# UI / Design Slop Reference

## Table of Contents
1. [The AI Aesthetic Fingerprint](#1-the-ai-aesthetic-fingerprint)
2. [Color & Gradient Slop](#2-color--gradient-slop)
3. [Typography Slop](#3-typography-slop)
4. [Layout & Component Slop](#4-layout--component-slop)
5. [Animation, Motion & Accessibility Slop](#5-animation-motion--accessibility-slop)
6. [CSS Pattern Slop (Tailwind v4 & Modern CSS)](#6-css-pattern-slop-tailwind-v4--modern-css)
7. [Missing States (The Invisible Slop)](#7-missing-states-the-invisible-slop)
8. [Remediation Principles](#8-remediation-principles)
9. [Before / After Examples](#9-before--after-examples)

---

## 1. The AI Aesthetic Fingerprint

When an LLM generates frontend code without explicit design constraints, it produces **distributional convergence**: the statistical median of Tailwind tutorials, shadcn demos, and v0/Lovable/Bolt SaaS templates.

Because AI UI tropes evolve in waves, slop detection must catch **both** generations:
- **Wave 1 (2022–2024)**: White/slate canvas, `indigo-500`/`purple-600` buttons, `bg-gradient-to-r` rainbow text, Inter font, 3 equal-width feature cards.
- **Wave 2 (2025–2026 — v0 / Lovable / Bolt era)**: Dark-stone (`bg-stone-950` / `bg-zinc-950`) + neon/amber glow, ubiquitous bento grids with uppercase monospace eyebrow labels, pulsing `"✨ AI-Powered"` pill badges, emoji-as-icons (`🚀 ⚡ 🔥`), and fabricated hero vanity stats (`99.9% Uptime | 10,000+ Teams | 4.9★`).

**Quick Diagnosis — 6-question test:**
1. Is the primary CTA `indigo-500`/`purple-600`, OR is it dark-stone (`#0c0a09`) + neon cyan/amber glow?
2. Is the font uncustomized Inter, Roboto, Geist, or `system-ui`?
3. Is there a pulsing `"✨ AI-Powered"` pill badge or gradient headline above a centered hero?
4. Are features forced into either 3 identical cards OR a cookie-cutter bento grid with uppercase mono eyebrows?
5. Are emojis (`🚀`, `⚡`, `✨`) used in place of a real icon system, or are hero stats suspiciously round/unverifiable?
6. Are focus states, loading skeletons, error recovery, and `prefers-reduced-motion` missing?

If 3 or more: High probability AI-generated design with no real brand or product constraint applied.

**Root cause**: LLMs sample from the statistical center of their training data. Adam Wathan (Tailwind creator) noted in 2025 that making `bg-indigo-500` Tailwind's default button color turned most early AI interfaces purple; when developers began prompting "not purple," generators converged just as hard on dark-stone + amber/cyan bento grids.

---

## 2. Color & Gradient Slop

### Wave 1: The Indigo/Purple Default Problem

**Slop patterns to flag:**
```css
/* AI default button — instant tell */
background: #6366f1;          /* Tailwind indigo-500 */
background: #4f46e5;          /* Tailwind indigo-600 */
background: #7c3aed;          /* Tailwind violet-600 */
background-color: rgb(99 102 241);

/* AI hero gradient — most recognizable Wave 1 pattern */
background: linear-gradient(135deg, #6366f1, #8b5cf6);

/* Aurora/glow — saturated 2022-era Dribbble aesthetic */
background: radial-gradient(ellipse at top, rgba(99, 102, 241, 0.3), transparent);
```

```jsx
{/* Tailwind v3 & v4 AI defaults */}
className="bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500"
className="bg-linear-to-r from-indigo-500 to-purple-600"
className="bg-violet-600"
```

### Wave 2 (2025–2026): Dark-Stone + Neon Glow Overcorrection
Fleeing purple by prompting "dark mode, modern SaaS" produces the newer AI cliché: `#09090b`/`#0c0a09` backgrounds with glowing radial blobs (`blur-3xl opacity-20`), neon emerald/cyan/amber borders, and low-contrast gray body copy (`text-zinc-500` on `bg-zinc-950`, failing WCAG AA 4.5:1 contrast).

**Fix strategy (Tailwind v4 `@theme` + OKLCH):**
1. Define brand-specific color tokens in **OKLCH** (perceptually uniform lightness and predictable WCAG contrast) *before* generating UI:
```css
@import "tailwindcss";

@theme {
  --color-canvas: oklch(98.5% 0.004 85);       /* Warm archival paper */
  --color-surface: oklch(96.0% 0.007 85);
  --color-ink: oklch(20.5% 0.015 260);         /* Deep slate-ink (>12:1 contrast) */
  --color-ink-muted: oklch(46.0% 0.014 260);   /* >=4.6:1 contrast on canvas */
  --color-brand: oklch(48.0% 0.14 155);        /* Deep forest green */
  --color-brand-hover: oklch(41.0% 0.14 155);
  --color-border: oklch(88.0% 0.008 85);
}
```
2. Use a dominant neutral + single disciplined accent grounded in the domain (e.g., editorial paper + ink, industrial warm gray + vermilion, oceanic slate + cobalt, parchment + forest).
3. Verify contrast ratios mathematically (`>= 4.5:1` for normal text, `>= 3:1` for large text and UI boundaries).

### Gradient Overuse
**Slop signals:**
- Gradient applied to headlines (`bg-clip-text text-transparent`)
- Multiple competing radial glow blobs behind cards/heroes
- Gradients that serve no spatial or brand purpose — pure "looks modern" decoration

**Fix**: Gradients should serve a spatial function (subtle surface depth or directional affordance) or explicit brand identity. Otherwise use flat, well-calibrated OKLCH surfaces.

---

## 3. Typography Slop

### The Inter / Geist Default Problem
Inter is built into most Tailwind/shadcn starters; Geist became the automatic Next.js/v0 fallback. Using either untouched with default tracking and line-height signals zero typographic intent.

**Other overused uncustomized defaults:** Roboto, Open Sans, Space Grotesk, DM Sans, bare `system-ui`.

**Slop signals:**
```css
font-family: 'Inter', sans-serif;
font-family: 'Roboto', sans-serif;
font-family: system-ui, -apple-system, BlinkMacSystemFont;
font-family: 'Open Sans', 'DM Sans', sans-serif;
```

**Fix — Distinctive typography principles:**
1. **Pair by contrast**: A serif or neo-grotesk display face paired with a readable sans or humanist body creates immediate identity.
2. **Use optical weight & measure**: Control line length (`60ch–72ch` for body), tighten display tracking (`-0.025em`), and use `font-variant-numeric: tabular-nums` on every metric, price, and table column.
3. **Avoid monospace-eyebrow spam**: Reserve monospace (`JetBrains Mono`, `IBM Plex Mono`) for actual code, IDs, keyboard shortcuts, and timestamps — not as a decorative uppercase eyebrow above every marketing heading.
4. **Use `rem` scales**: Define sizes in `rem` so users' browser root font-size preferences work properly.

**Distinctive alternatives:**
- Display: Newsreader, Fraunces, Instrument Serif, Lora, Plus Jakarta Sans
- Sans body: IBM Plex Sans, Satoshi, Switzer, Manrope, Source Sans 3
- Technical / tabular accents: IBM Plex Mono, JetBrains Mono (for real data/code only)

---

## 4. Layout & Component Slop

### The 3-Card Grid (Wave 1 Slop)
Three equal-width cards in a row, each with an icon + heading + 2–3 sentences.

```jsx
{/* Wave 1 AI slop — the 3-card grid */}
<div className="grid grid-cols-3 gap-6 py-16">
  <div className="rounded-2xl bg-white shadow-lg p-6">
    <CheckIcon className="text-indigo-600 w-8 h-8 mb-4" />
    <h3 className="font-semibold text-lg mb-2">Feature One</h3>
    <p className="text-gray-500 text-sm">Two or three sentences about this feature.</p>
  </div>
  {/* ... two more identical cards */}
</div>
```

### 2025–2026 v0 / Lovable / Bolt Component Clichés (Wave 2 Slop)
Flag these immediately when reviewing AI-generated SaaS UIs:

1. **Ubiquitous Bento Grids + Mono Uppercase Eyebrows**:
   ```jsx
   {/* Wave 2 AI slop — generic dark bento + mono eyebrow */}
   <div className="bg-stone-950 rounded-2xl border border-stone-800 p-8">
     <span className="font-mono text-xs text-amber-400 tracking-widest uppercase">
       CORE ENGINE
     </span>
     <h3 className="text-2xl font-black text-stone-50">Blazing Fast Workflows</h3>
   </div>
   ```
   When every AI tool generates a 7/5 dark bento grid with `font-mono uppercase tracking-widest` eyebrows, it stops looking distinctive and immediately reads as template-generated.
2. **Pulsing AI Pill Badges**:
   ```jsx
   {/* Wave 2 AI slop — pulsing sparkle badge above every hero */}
   <span className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs">
     <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
     ✨ Powered by Next-Gen AI
   </span>
   ```
3. **Emoji-as-UI-Icons**: Dropping `🚀`, `⚡`, `🔥`, `🎯`, `💡` as feature icons or button prefixes instead of crisp, consistent SVG iconography (or no icon when text is clearer).
4. **Fake Hero Vanity Stats Bar**: Placing `99.9% Uptime | 10,000+ Happy Teams | 50M+ Requests | 4.9/5 Rating` right under the hero CTA with invented numbers that undermine user trust.

**Fix options (content-first layout):**
- Let the **actual product artifact** lead: a real annotated UI preview, interactive diff, live data table, or before/after comparison.
- Use **editorial structures**: clean 2-column prose + spec list, numbered architectural walkthrough, or ruled hairline rows instead of wrapping every sentence in a rounded card.
- Replace fake stats with verifiable customer quotes, concrete latency benchmarks, or a live interactive demo.

### The Hero Section Template
Centered layout + pulsing pill badge + gradient headline + vague subhead + two generic CTAs (`Get Started` / `Learn More`) + fake stats bar.

**Fix**: Align hero layout to reading flow (left-aligned headline + concrete product visual on the right), state the specific user and mechanism, and name the exact action in the primary CTA.

### The Rounded-Corner Excess & Shadow Spaghetti
- **Rounded-corner excess**: Putting `rounded-2xl`/`rounded-3xl` on every card, button, input, and badge indiscriminately. Define one consistent radius scale (`--radius-sm: 4px`, `--radius-md: 8px`, `--radius-lg: 12px`).
- **Shadow spaghetti**: Mixing `shadow-sm`, `shadow-md`, `shadow-lg`, `shadow-xl`, and `shadow-2xl` arbitrarily across sibling components. Define 3 semantic elevation tokens (`--shadow-sm`, `--shadow-md`, `--shadow-lg`) and use crisp 1px borders (`--color-border`) for flat hierarchy instead of heavy drop shadows.

---

## 5. Animation, Motion & Accessibility Slop

### Generic `fadeIn` & Missing `prefers-reduced-motion`
AI attaches generic `fadeIn` / `animate-bounce` / `animate-pulse` keyframes to every section and ignores accessibility preferences.

```css
/* ❌ AI default — scattered motion, ignores user preference */
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to   { opacity: 1; transform: translateY(0); }
}
.card { animation: fadeIn 0.5s ease; }

/* ✅ Purposeful motion + mandatory reduced-motion fallback */
.panel {
  transition: opacity 180ms ease-out, transform 180ms ease-out;
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

### The `transition: all` Problem
`transition: all 0.3s ease` animates layout properties (`width`, `height`, `padding`) unexpectedly and triggers main-thread layout thrash. Always animate GPU-composited properties (`transform`, `opacity`) or explicit color tokens (`background-color`, `border-color`, `color`).

### WCAG 2.2 Baseline Violations (Common in AI UIs)
- **2.5.8 Target Size (Minimum — Level AA)**: Interactive controls (icon buttons, close `×`, pagination pills) must be at least **24×24 CSS pixels** (44×44px recommended on touch), or have sufficient spacing. AI regularly emits `p-1` icon buttons at 16×16px.
- **2.4.11 Focus Not Obscured (Minimum — Level AA)**: Sticky headers, floating toolbars, or cookie banners must never hide the currently focused element during keyboard `Tab` navigation (`scroll-margin-top` on focusable anchors/fields).
- **2.4.7 / 1.4.11 Focus Visibility**: Never write `outline: none` without a clear `:focus-visible` indicator (and preserve transparent/system outline for Windows `forced-colors` mode).
- **3.3.7 / 3.3.8 Redundant Entry & Accessible Authentication**: Don't force users to re-type already-entered data or block password managers (`paste` disabled on inputs).

---

## 6. CSS Pattern Slop (Tailwind v4 & Modern CSS)

### Inline Style + Tailwind Mixing
```jsx
{/* ❌ Slop: mixing systems arbitrarily */}
<div
  className="flex items-center gap-4 rounded-lg"
  style={{ backgroundColor: '#6366f1', padding: '16px', borderRadius: '8px' }}
/>
```

**Fix**: Pick one styling system. With **Tailwind CSS v4**, define design tokens directly in CSS using `@theme` (replacing legacy v3 `tailwind.config.js` and `theme()` lookups) and use `bg-linear-to-*` (replacing v3 `bg-gradient-to-*`). Reserve inline `style` strictly for runtime-computed values (e.g., CSS custom property `--progress: 42%` or virtualizer transform offsets).

### Magic Number Proliferation
```css
/* ❌ No system behind these — AI made them up */
margin-top: 47px;
padding: 13px 22px;
width: 342px;
font-size: 17px;
```
**Fix**: Use a consistent 4px/8px spacing scale (`rem` tokens) and container queries (`@container`) rather than hardcoded pixel widths.

### Non-Responsive Defaults
Fixed `width: 800px` or desktop-only tables that overflow horizontally on mobile. Design mobile-first, use responsive prefixes (`sm:`, `md:`, `lg:`) or `@container` queries, and verify at `375px`, `768px`, and `1280px`.

---

## 7. Missing States (The Invisible Slop)

The most dangerous AI design slop is what's *absent*. AI generates the happy path. Real UIs handle every state:

```
Interactive Component States:
☐ Loading state (layout-stable skeleton preferred over spinner)
☐ Empty state (zero data / first-run guidance with clear action)
☐ Error state (failed request — plain explanation + retry, never bare "Error")
☐ Disabled state (explains why or avoids dead-end traps)
☐ Success/confirmation state (non-blocking toast or inline confirmation, undo where possible)
☐ Focus-visible state (keyboard navigation, WCAG 2.2 AA, unobscured by sticky bars)
☐ Reduced-motion state (@media (prefers-reduced-motion: reduce))
☐ Hover & active/pressed states

Form States:
☐ Default / untouched
☐ Focused
☐ Validating (async check)
☐ Valid / Invalid (specific inline message linked via aria-describedby)
☐ Submitting (prevent double-submit, show progress)
☐ Submitted / Success

Page-Level States:
☐ Offline / degraded network
☐ 404 / 401 / 403 / 5xx with recovery path
☐ Long lists (50+ items — pagination or virtualization)
☐ Long strings (wrapping or truncation with full value accessible)
```

---

## 8. Remediation Principles

1. **The Brand Token Principle**: Define `@theme` / CSS custom properties (OKLCH colors, font pairing, type scale, spacing, radii, 3 elevation tokens) *before* generating components.
2. **The Purpose Test**: For every gradient, badge, icon, shadow, and animation, ask: *"What information or affordance does this communicate?"* Pure decoration = cut it.
3. **The Swap Test**: Cover the logo and place the screenshot next to 5 v0/Lovable templates from 2025–2026. If you can't tell which product it belongs to, it's AI aesthetic.
4. **The Real-Artifact Rule**: Replace decorative cards and fake vanity metrics with real product output (an interactive preview, actual diff, real schema, or verifiable benchmark).
5. **The States & Keyboard Audit**: Tab through the entire UI without a mouse and simulate slow/empty/failed responses before shipping.

---

## 9. Before / After Examples

### Example 1: Hero Section (Escaping Both Wave 1 Purple AND Wave 2 Dark-Stone/Amber Clichés)

**BEFORE (AI Slop — Wave 1 purple gradient + Wave 2 pulsing badge & vanity stats):**
```jsx
<section className="flex flex-col items-center text-center py-24 bg-slate-900">
  <span className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 px-3 py-1 text-xs text-indigo-300 mb-6">
    <span className="h-2 w-2 rounded-full bg-indigo-400 animate-pulse" />
    ✨ AI-Powered Code Review
  </span>
  <h1 className="text-6xl font-bold bg-gradient-to-r from-indigo-400 to-purple-500 bg-clip-text text-transparent">
    Ship Faster With AI
  </h1>
  <p className="text-xl text-slate-400 mt-6 max-w-2xl">
    Our comprehensive platform empowers teams to leverage cutting-edge AI to streamline workflows.
  </p>
  <div className="flex gap-4 mt-10">
    <button className="bg-indigo-600 text-white px-8 py-3 rounded-full">Get Started</button>
    <button className="border border-slate-600 text-slate-300 px-8 py-3 rounded-full">Learn More</button>
  </div>
  <div className="flex gap-12 mt-12 text-slate-300">
    <div><strong>99.9%</strong> Uptime</div>
    <div><strong>10,000+</strong> Teams</div>
  </div>
</section>
```

**AFTER (Distinctive Editorial + Real Product Proof — Tailwind v4 `@theme` OKLCH tokens):**
```jsx
<section className="bg-canvas text-ink border-b border-border">
  <div className="mx-auto grid max-w-6xl gap-12 px-6 py-20 lg:grid-cols-12 lg:items-center">
    {/* Left column: clear hierarchy, zero pulsing badges, zero gradient text */}
    <div className="lg:col-span-6">
      <p className="text-sm font-medium text-brand">
        Pull request hygiene for TypeScript &amp; Python repos
      </p>
      <h1 className="mt-3 font-serif text-4xl font-semibold tracking-tight text-ink sm:text-5xl leading-[1.08]">
        Catch leaked listeners, unvalidated payloads, and fake test assertions before merge.
      </h1>
      <p className="mt-5 max-w-prose text-base leading-relaxed text-ink-muted">
        Runs locally in CI in under 400ms with zero cloud upload. Flags 28 high-signal
        defects common in AI-assisted pull requests and links directly to the fix.
      </p>
      <div className="mt-8 flex flex-wrap items-center gap-4">
        <a
          href="/install"
          className="inline-flex min-h-11 items-center rounded-md bg-brand px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-brand-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
        >
          Install GitHub Action (MIT)
        </a>
        <a
          href="/rules"
          className="inline-flex min-h-11 items-center px-3 py-2.5 text-sm font-medium text-ink underline decoration-border underline-offset-4 transition-colors hover:decoration-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
        >
          Browse all 28 rules
        </a>
      </div>
    </div>

    {/* Right column: real product artifact instead of abstract illustration or fake stats */}
    <figure className="lg:col-span-6 rounded-lg border border-border bg-surface p-5">
      <figcaption className="flex items-center justify-between border-b border-border pb-3 text-xs text-ink-muted">
        <span className="font-mono">src/routes/users.ts</span>
        <span className="font-medium text-red-700">2 critical findings · 180ms</span>
      </figcaption>
      <pre className="mt-3 overflow-x-auto font-mono text-xs leading-relaxed text-ink">
{`L42  CRITICAL  Unvalidated req.body passed to prisma.user.create()
     → Validate with CreateUserSchema.safeParse(req.body) first.

L78  CRITICAL  Event listener in useEffect without cleanup
     → Return () => window.removeEventListener('scroll', onScroll).`}
      </pre>
    </figure>
  </div>
</section>
```

**Why this works**: Warm archival-paper OKLCH palette with verified contrast, editorial serif + clean sans pairing, accessible 44px-tall (`min-h-11`) focus-visible controls, real CLI output showing exact product value instead of fake stats or dark-stone/amber bento clichés.

---

### Example 2: Feature Showcase (Replacing Both 3-Card Grid AND Generic Dark Bento)

**BEFORE (AI slop — 3 identical cards or dark mono-eyebrow bento):**
```jsx
<div className="grid grid-cols-3 gap-6">
  {features.map(f => (
    <div key={f.id} className="rounded-2xl bg-white shadow-lg p-6">
      <span className="text-2xl">🚀</span>
      <h3 className="font-semibold text-lg mt-2">{f.title}</h3>
      <p className="text-gray-500 text-sm mt-1">{f.description}</p>
    </div>
  ))}
</div>
```

**AFTER (Ruled editorial specification list — structured, scannable, zero card bloat):**
```jsx
<section aria-labelledby="checks-heading" className="mx-auto max-w-6xl px-6 py-16">
  <div className="max-w-xl">
    <h2 id="checks-heading" className="font-serif text-3xl font-semibold tracking-tight text-ink">
      What runs on every pull request
    </h2>
    <p className="mt-2 text-sm text-ink-muted">
      Three deterministic passes — no LLM calls required in CI.
    </p>
  </div>

  <dl className="mt-10 divide-y divide-border border-y border-border">
    {checks.map((check, i) => (
      <div key={check.id} className="grid gap-4 py-6 sm:grid-cols-12 sm:items-baseline">
        <dt className="sm:col-span-4 flex items-baseline gap-3">
          <span className="font-mono text-xs tabular-nums text-ink-muted">
            {String(i + 1).padStart(2, '0')}
          </span>
          <span className="text-base font-semibold text-ink">{check.title}</span>
        </dt>
        <dd className="sm:col-span-5 text-sm leading-relaxed text-ink-muted">
          {check.description}
        </dd>
        <dd className="sm:col-span-3 sm:text-right font-mono text-xs text-ink">
          {check.exampleRule}
        </dd>
      </div>
    ))}
  </dl>
</section>
```

**Why this works**: Semantic `<dl>` markup, crisp hairline dividers (`divide-border`) instead of redundant box-shadows, `tabular-nums` alignment, and real rule names instead of decorative emojis or generic cards.
