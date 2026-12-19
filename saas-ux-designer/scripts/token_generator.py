#!/usr/bin/env python3
"""
token_generator.py - Design Token System Generator

Generates a complete design token system from an aesthetic description or preset.
Supports:
  - Standard CSS custom properties (with valid light/dark mode & modern color-mix/color-scheme)
  - Tailwind CSS v4 `@theme` output (--format tailwind)
  - W3C Design Tokens Community Group (DTCG) 1.0 JSON (--format json)

Usage:
    python token_generator.py --aesthetic "warm editorial"
    python token_generator.py --aesthetic "dark terminal developer" --accent "#00dc82"
    python token_generator.py --aesthetic "neo-brutalist" --format json
    python token_generator.py --aesthetic "clinical precision fintech" --format tailwind
    python token_generator.py --aesthetic "clinical precision fintech" --output tokens.css
    python token_generator.py --list

Aesthetic presets:
    warm-editorial        editorial, serif, terracotta
    dark-terminal         developer, monospace, green accent
    neo-brutalist         bold, thick borders, hot accent
    refined-minimal       quiet, one-family, monochrome
    clinical-precision    fintech, cool grays, blue accent
    soft-computational    AI-native, glass, violet or cyan
    premium-enterprise    dark luxe, indigo + gold
    bold-brand-led        strong personality, brand-dominant
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional


# ─────────────────────────────────────────
# Aesthetic presets
# ─────────────────────────────────────────

AESTHETICS = {
    "warm-editorial": {
        "description": "Warm, approachable editorial — parchment backgrounds, serif display, terracotta accent",
        "aliases": ["warm", "editorial", "content", "blog", "notion", "craft", "writer", "publishing"],
        "color_scheme": "light dark",
        "bg_base": "#faf8f4",
        "bg_subtle": "#f2efe9",
        "bg_muted": "#e8e3da",
        "border": "#d6cfc4",
        "border_strong": "#b8ad9f",
        "text_primary": "#1a1714",
        "text_secondary": "#5c534b",
        "text_tertiary": "#786e65",
        "accent": "#c9622f",
        "accent_dark": "#a84e25",
        "accent_subtle_light": "#fff3ed",
        "success": "#2e6b3e",
        "warning": "#9a6b1f",
        "error": "#b83333",
        "font_display": "'Instrument Serif', 'Playfair Display', Georgia, serif",
        "font_sans": "'Plus Jakarta Sans', 'DM Sans', system-ui, sans-serif",
        "font_mono": "'IBM Plex Mono', 'DM Mono', monospace",
        "border_radius_base": 6,
        "dark_bg_base": "#14110e",
        "dark_bg_subtle": "#1c1915",
        "dark_bg_muted": "#28231d",
        "dark_border": "#3a3228",
        "dark_border_strong": "#574b3d",
        "dark_text_primary": "#f0ece6",
        "dark_text_secondary": "#b5a899",
        "dark_text_tertiary": "#8c7f72",
        "dark_accent": "#e8885c",
    },

    "dark-terminal": {
        "description": "Developer-grade dark UI — monospace-first, near-black, green or blue accent",
        "aliases": ["terminal", "developer", "dev", "vercel", "resend", "cli", "code", "infra", "devtools"],
        "color_scheme": "dark light",
        "bg_base": "#0a0a0a",
        "bg_subtle": "#111111",
        "bg_muted": "#1a1a1a",
        "border": "#232323",
        "border_strong": "#3a3a3a",
        "text_primary": "#ededed",
        "text_secondary": "#a1a1a1",
        "text_tertiary": "#737373",
        "accent": "#00dc82",
        "accent_dark": "#00b368",
        "accent_subtle_light": "#052e1c",
        "success": "#4ade80",
        "warning": "#fbbf24",
        "error": "#f87171",
        "font_display": "'Sohne', 'Geist', system-ui, sans-serif",
        "font_sans": "'Geist', system-ui, sans-serif",
        "font_mono": "'JetBrains Mono', 'Geist Mono', 'Fira Code', monospace",
        "border_radius_base": 4,
        "dark_bg_base": "#0a0a0a",
        "dark_bg_subtle": "#111111",
        "dark_bg_muted": "#1a1a1a",
        "dark_border": "#232323",
        "dark_border_strong": "#3f3f3f",
        "dark_text_primary": "#ededed",
        "dark_text_secondary": "#a1a1a1",
        "dark_text_tertiary": "#737373",
        "dark_accent": "#00dc82",
        "notes": "This aesthetic is dark-first. Light mode can override [data-theme='light'] if needed.",
    },

    "neo-brutalist": {
        "description": "Bold, high-contrast, anti-corporate — thick borders, hot accent, hard shadows",
        "aliases": ["brutalist", "bold", "anti-design", "rebellious", "raw", "indie", "maker"],
        "color_scheme": "light dark",
        "bg_base": "#fffbe6",
        "bg_subtle": "#fff5cc",
        "bg_muted": "#ffe98a",
        "border": "#111111",
        "border_strong": "#000000",
        "text_primary": "#0a0a0a",
        "text_secondary": "#333333",
        "text_tertiary": "#595959",
        "accent": "#ff3b00",
        "accent_dark": "#cc2f00",
        "accent_subtle_light": "#ffe4db",
        "success": "#1a7a2e",
        "warning": "#a85d00",
        "error": "#cc0000",
        "font_display": "'Unbounded', 'Archivo Black', 'Space Grotesk', system-ui, sans-serif",
        "font_sans": "'Space Grotesk', 'Archivo', system-ui, sans-serif",
        "font_mono": "'Space Mono', 'Courier New', monospace",
        "border_radius_base": 0,
        "dark_bg_base": "#0f0f0f",
        "dark_bg_subtle": "#1a1a1a",
        "dark_bg_muted": "#262626",
        "dark_border": "#e5e5e5",
        "dark_border_strong": "#ffffff",
        "dark_text_primary": "#f5f5f5",
        "dark_text_secondary": "#d0d0d0",
        "dark_text_tertiary": "#9e9e9e",
        "dark_accent": "#ccff00",
        "notes": "Use 2-3px borders everywhere. Hard box-shadows: 4px 4px 0 var(--color-border-strong).",
    },

    "refined-minimal": {
        "description": "Quiet confidence, restrained, Japanese-influenced — generous whitespace, minimal accent",
        "aliases": ["minimal", "quiet", "japanese", "zen", "things", "bear", "calm"],
        "color_scheme": "light dark",
        "bg_base": "#fafafa",
        "bg_subtle": "#f4f4f5",
        "bg_muted": "#e4e4e7",
        "border": "#e4e4e7",
        "border_strong": "#a1a1aa",
        "text_primary": "#18181b",
        "text_secondary": "#52525b",
        "text_tertiary": "#71717a",
        "accent": "#18181b",
        "accent_dark": "#000000",
        "accent_subtle_light": "#f4f4f5",
        "success": "#059669",
        "warning": "#b45309",
        "error": "#dc2626",
        "font_display": "'Neue Haas Grotesk', 'Cabinet Grotesk', 'Helvetica Neue', Helvetica, sans-serif",
        "font_sans": "'Neue Haas Grotesk', 'Cabinet Grotesk', system-ui, sans-serif",
        "font_mono": "'SF Mono', 'IBM Plex Mono', monospace",
        "border_radius_base": 4,
        "dark_bg_base": "#09090b",
        "dark_bg_subtle": "#111113",
        "dark_bg_muted": "#1c1c1f",
        "dark_border": "#27272a",
        "dark_border_strong": "#52525b",
        "dark_text_primary": "#fafafa",
        "dark_text_secondary": "#a1a1aa",
        "dark_text_tertiary": "#71717a",
        "dark_accent": "#fafafa",
        "notes": "Use only weights 300, 400, 600. No heavy weights. Maximum whitespace.",
    },

    "clinical-precision": {
        "description": "Cool, precise, trustworthy — for fintech, healthcare, compliance, data tools",
        "aliases": ["fintech", "precision", "clinical", "stripe", "mercury", "finance", "medical", "healthcare", "analytics"],
        "color_scheme": "light dark",
        "bg_base": "#f8fafc",
        "bg_subtle": "#ffffff",
        "bg_muted": "#f1f5f9",
        "border": "#e2e8f0",
        "border_strong": "#94a3b8",
        "text_primary": "#0f172a",
        "text_secondary": "#475569",
        "text_tertiary": "#64748b",
        "accent": "#2563eb",
        "accent_dark": "#1d4ed8",
        "accent_subtle_light": "#eff6ff",
        "success": "#059669",
        "warning": "#b45309",
        "error": "#dc2626",
        "font_display": "'IBM Plex Sans', system-ui, sans-serif",
        "font_sans": "'IBM Plex Sans', system-ui, sans-serif",
        "font_mono": "'IBM Plex Mono', 'SFMono-Regular', monospace",
        "border_radius_base": 6,
        "dark_bg_base": "#0b1120",
        "dark_bg_subtle": "#111827",
        "dark_bg_muted": "#1e293b",
        "dark_border": "#334155",
        "dark_border_strong": "#64748b",
        "dark_text_primary": "#f1f5f9",
        "dark_text_secondary": "#94a3b8",
        "dark_text_tertiary": "#64748b",
        "dark_accent": "#60a5fa",
        "notes": "All numbers must use font-variant-numeric: tabular-nums. Data density is a feature.",
    },

    "soft-computational": {
        "description": "AI-native, data-rich, subtle glass depth — ambient warmth and crisp stream states",
        "aliases": ["ai", "computational", "glass", "perplexity", "ambient", "modern", "agent"],
        "color_scheme": "light dark",
        "bg_base": "#f8fafc",
        "bg_subtle": "#ffffff",
        "bg_muted": "#f1f5f9",
        "border": "#e2e8f0",
        "border_strong": "#cbd5e1",
        "text_primary": "#0f172a",
        "text_secondary": "#475569",
        "text_tertiary": "#64748b",
        "accent": "#0e7490",
        "accent_dark": "#155e75",
        "accent_subtle_light": "#ecfeff",
        "success": "#059669",
        "warning": "#b45309",
        "error": "#dc2626",
        "font_display": "'Plus Jakarta Sans', 'Satoshi', system-ui, sans-serif",
        "font_sans": "'Plus Jakarta Sans', system-ui, sans-serif",
        "font_mono": "'IBM Plex Mono', 'Fira Code', monospace",
        "border_radius_base": 10,
        "dark_bg_base": "#0d1117",
        "dark_bg_subtle": "#161b22",
        "dark_bg_muted": "#21262d",
        "dark_border": "#30363d",
        "dark_border_strong": "#484f58",
        "dark_text_primary": "#f0f6fc",
        "dark_text_secondary": "#8b949e",
        "dark_text_tertiary": "#6e7681",
        "dark_accent": "#22d3ee",
        "notes": "Glass effect: background color-mix(in oklch, var(--color-bg-subtle) 75%, transparent) + backdrop-filter: blur(12px).",
    },

    "premium-enterprise": {
        "description": "Dark luxe, high-trust enterprise — deep slate-blacks, restrained cobalt + warm gold",
        "aliases": ["enterprise", "premium", "luxe", "dark", "serious", "palantir", "executive"],
        "color_scheme": "dark light",
        "bg_base": "#0d0e12",
        "bg_subtle": "#14161c",
        "bg_muted": "#1e2029",
        "border": "#2a2d3a",
        "border_strong": "#454a5e",
        "text_primary": "#f1f2f6",
        "text_secondary": "#9ca0b5",
        "text_tertiary": "#6e738a",
        "accent": "#3b82f6",
        "accent_dark": "#2563eb",
        "accent_subtle_light": "#172554",
        "success": "#34d399",
        "warning": "#f59e0b",
        "error": "#f87171",
        "font_display": "'Sohne', 'Neue Montreal', 'Helvetica Neue', system-ui, sans-serif",
        "font_sans": "'Sohne', system-ui, sans-serif",
        "font_mono": "'JetBrains Mono', monospace",
        "border_radius_base": 6,
        "dark_bg_base": "#0d0e12",
        "dark_bg_subtle": "#14161c",
        "dark_bg_muted": "#1e2029",
        "dark_border": "#2a2d3a",
        "dark_border_strong": "#4b5168",
        "dark_text_primary": "#f1f2f6",
        "dark_text_secondary": "#9ca0b5",
        "dark_text_tertiary": "#6e738a",
        "dark_accent": "#60a5fa",
        "notes": "Use warm gold (#f59e0b) sparingly for executive/tier badges. Crisp 1px borders beat glow blobs.",
    },

    "bold-brand-led": {
        "description": "Strong brand identity — the product IS the brand, expressive typography and confident accent",
        "aliases": ["brand", "notion", "monday", "loom", "personality", "consumer", "playful"],
        "color_scheme": "light dark",
        "bg_base": "#fafaf9",
        "bg_subtle": "#f4f4f2",
        "bg_muted": "#e7e6e2",
        "border": "#dcdad4",
        "border_strong": "#b5b2a8",
        "text_primary": "#1a1a18",
        "text_secondary": "#57564f",
        "text_tertiary": "#78766d",
        "accent": "#2563eb",
        "accent_dark": "#1d4ed8",
        "accent_subtle_light": "#eff6ff",
        "success": "#15803d",
        "warning": "#b45309",
        "error": "#dc2626",
        "font_display": "'Bricolage Grotesque', 'Cabinet Grotesk', system-ui, sans-serif",
        "font_sans": "'Bricolage Grotesque', system-ui, sans-serif",
        "font_mono": "'Fira Code', monospace",
        "border_radius_base": 8,
        "dark_bg_base": "#141413",
        "dark_bg_subtle": "#1e1e1c",
        "dark_bg_muted": "#2a2a27",
        "dark_border": "#3a3a35",
        "dark_border_strong": "#595952",
        "dark_text_primary": "#f2f2ee",
        "dark_text_secondary": "#a8a89e",
        "dark_text_tertiary": "#7a7a70",
        "dark_accent": "#60a5fa",
        "notes": "Brand color can anchor the sidebar or primary action bar. Personality in microcopy is essential.",
    },
}


def find_aesthetic(query: str) -> Optional[tuple]:
    """Find aesthetic preset by exact key, alias, substring, or multi-word token overlap."""
    raw = query.lower().strip()
    slug = re.sub(r"[\s_]+", "-", raw)
    tokens = [t for t in re.split(r"[\s\-_/]+", raw) if t]

    # 1. Exact key match
    if slug in AESTHETICS:
        return slug, AESTHETICS[slug]

    # 2. Exact alias match
    for key, aesthetic in AESTHETICS.items():
        aliases = [a.lower() for a in aesthetic.get("aliases", [])]
        if slug in aliases or raw in aliases:
            return key, aesthetic

    # 3. Substring match in either direction (e.g., "dark-terminal-developer" contains "dark-terminal")
    for key, aesthetic in AESTHETICS.items():
        if slug in key or key in slug:
            return key, aesthetic

    # 4. Token overlap scoring across key parts, aliases, and description
    best_key = None
    best_score = 0
    for key, aesthetic in AESTHETICS.items():
        key_parts = set(key.split("-"))
        aliases = set(a.lower() for a in aesthetic.get("aliases", []))
        desc_words = set(re.findall(r"[a-z]+", aesthetic.get("description", "").lower()))
        score = 0
        for tok in tokens:
            if tok in key_parts:
                score += 3
            elif tok in aliases:
                score += 2
            elif tok in desc_words:
                score += 1
        if score > best_score:
            best_score = score
            best_key = key

    if best_key and best_score > 0:
        return best_key, AESTHETICS[best_key]
    return None


def _radius_scale(base_px: int) -> dict:
    """Compute non-negative border-radius tokens (never emits negative values for 0px neo-brutalist)."""
    if base_px <= 0:
        return {
            "none": "0px",
            "xs": "0px",
            "sm": "0px",
            "md": "0px",
            "lg": "0px",
            "xl": "0px",
            "full": "9999px",
        }
    return {
        "none": "0px",
        "xs": f"{max(2, base_px - 4)}px",
        "sm": f"{max(2, base_px - 2)}px",
        "md": f"{base_px}px",
        "lg": f"{base_px + 4}px",
        "xl": f"{base_px + 8}px",
        "full": "9999px",
    }


# ─────────────────────────────────────────
# Token generators
# ─────────────────────────────────────────

def generate_css_tokens(key: str, a: dict, custom_accent: Optional[str] = None) -> str:
    accent = custom_accent or a["accent"]
    accent_hover = f"color-mix(in oklch, {accent} 85%, black)" if custom_accent else a["accent_dark"]
    dark_accent = custom_accent or a["dark_accent"]
    dark_accent_hover = f"color-mix(in oklch, {dark_accent} 85%, white)"
    accent_subtle = (
        f"color-mix(in oklch, {accent} 12%, {a['bg_base']})"
        if custom_accent
        else a["accent_subtle_light"]
    )
    r = _radius_scale(int(a["border_radius_base"]))

    dark_block = f"""  color-scheme: dark;

  /* Backgrounds */
  --color-bg-base:    {a['dark_bg_base']};
  --color-bg-subtle:  {a['dark_bg_subtle']};
  --color-bg-muted:   {a['dark_bg_muted']};
  --color-bg-inverse: {a['bg_base']};

  /* Borders */
  --color-border:        {a['dark_border']};
  --color-border-subtle: color-mix(in oklch, {a['dark_border']} 60%, {a['dark_bg_base']});
  --color-border-strong: {a['dark_border_strong']};
  --color-border-focus:  {dark_accent};

  /* Text */
  --color-text-primary:    {a['dark_text_primary']};
  --color-text-secondary:  {a['dark_text_secondary']};
  --color-text-tertiary:   {a['dark_text_tertiary']};
  --color-text-disabled:   color-mix(in oklch, {a['dark_text_tertiary']} 60%, transparent);
  --color-text-inverse:    {a['text_primary']};
  --color-text-link:       {dark_accent};
  --color-text-link-hover: {dark_accent_hover};

  /* Accent / Brand */
  --color-accent:        {dark_accent};
  --color-accent-hover:  {dark_accent_hover};
  --color-accent-subtle: color-mix(in oklch, {dark_accent} 16%, {a['dark_bg_base']});
  --color-accent-text:   {dark_accent};

  /* Semantic subtle backgrounds */
  --color-success-subtle: color-mix(in oklch, var(--color-success) 16%, {a['dark_bg_base']});
  --color-warning-subtle: color-mix(in oklch, var(--color-warning) 16%, {a['dark_bg_base']});
  --color-error-subtle:   color-mix(in oklch, var(--color-error) 16%, {a['dark_bg_base']});
  --color-info-subtle:    color-mix(in oklch, var(--color-info) 16%, {a['dark_bg_base']});"""

    css = f"""/* ══════════════════════════════════════════════════
   Design Tokens — {key.replace('-', ' ').title()} Aesthetic
   Generated by token_generator.py

   {a['description']}
   ══════════════════════════════════════════════════ */

/* ── Fonts ──────────────────────────────────────── */
:root {{
  color-scheme: {a['color_scheme']};
  --font-display: {a['font_display']};
  --font-sans:    {a['font_sans']};
  --font-mono:    {a['font_mono']};
}}

/* ── Light / Default Mode Colors ────────────────── */
:root,
[data-theme="light"] {{
  color-scheme: light;

  /* Backgrounds */
  --color-bg-base:    {a['bg_base']};
  --color-bg-subtle:  {a['bg_subtle']};
  --color-bg-muted:   {a['bg_muted']};
  --color-bg-inverse: {a['dark_bg_base']};

  /* Borders */
  --color-border:        {a['border']};
  --color-border-subtle: color-mix(in oklch, {a['border']} 55%, {a['bg_base']});
  --color-border-strong: {a['border_strong']};
  --color-border-focus:  {accent};

  /* Text */
  --color-text-primary:    {a['text_primary']};
  --color-text-secondary:  {a['text_secondary']};
  --color-text-tertiary:   {a['text_tertiary']};
  --color-text-disabled:   color-mix(in oklch, {a['text_tertiary']} 60%, transparent);
  --color-text-inverse:    {a['dark_text_primary']};
  --color-text-link:       {accent};
  --color-text-link-hover: {accent_hover};

  /* Accent / Brand */
  --color-accent:        {accent};
  --color-accent-hover:  {accent_hover};
  --color-accent-subtle: {accent_subtle};
  --color-accent-text:   {accent_hover};

  /* Semantic */
  --color-success: {a['success']};
  --color-warning: {a['warning']};
  --color-error:   {a['error']};
  --color-info:    {accent};

  --color-success-subtle: color-mix(in oklch, {a['success']} 12%, {a['bg_base']});
  --color-warning-subtle: color-mix(in oklch, {a['warning']} 12%, {a['bg_base']});
  --color-error-subtle:   color-mix(in oklch, {a['error']} 12%, {a['bg_base']});
  --color-info-subtle:    color-mix(in oklch, {accent} 12%, {a['bg_base']});
}}

/* ── Dark Mode Colors (explicit attribute) ──────── */
[data-theme="dark"] {{
{dark_block}
}}

/* ── Dark Mode Colors (OS preference fallback) ──── */
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
{dark_block}
  }}
}}

/* Modern CSS alternative (Baseline 2024+):
   When both modes share one token definition, you can also use:
   --color-bg-base: light-dark({a['bg_base']}, {a['dark_bg_base']}); */

/* ── Typography Scale (rem — respects user zoom) ── */
:root {{
  --text-xs:   0.75rem;    /* 12px */
  --text-sm:   0.8125rem;  /* 13px */
  --text-base: 0.9375rem;  /* 15px */
  --text-md:   1rem;       /* 16px */
  --text-lg:   1.125rem;   /* 18px */
  --text-xl:   1.25rem;    /* 20px */
  --text-2xl:  1.5rem;     /* 24px */
  --text-3xl:  1.875rem;   /* 30px */
  --text-4xl:  2.375rem;   /* 38px */
  --text-5xl:  3rem;       /* 48px */
  --text-6xl:  4rem;       /* 64px */

  --weight-light:    300;
  --weight-normal:   400;
  --weight-medium:   500;
  --weight-semibold: 600;
  --weight-bold:     700;
  --weight-heavy:    800;
  --weight-black:    900;

  --leading-tight:   1.15;
  --leading-snug:    1.3;
  --leading-normal:  1.5;
  --leading-relaxed: 1.65;

  --tracking-tight:  -0.02em;
  --tracking-normal:  0em;
  --tracking-wide:   +0.04em;
}}

/* ── Spacing (8px base grid) ────────────────────── */
:root {{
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
}}

/* ── Border Radius ──────────────────────────────── */
:root {{
  --radius-none: {r['none']};
  --radius-xs:   {r['xs']};
  --radius-sm:   {r['sm']};
  --radius-md:   {r['md']};
  --radius-lg:   {r['lg']};
  --radius-xl:   {r['xl']};
  --radius-full: {r['full']};
}}

/* ── Z-Index Scale ──────────────────────────────── */
:root {{
  --z-base:     0;
  --z-raised:   10;
  --z-dropdown: 100;
  --z-sticky:   200;
  --z-overlay:  300;
  --z-modal:    400;
  --z-toast:    500;
  --z-tooltip:  600;
}}

/* ── Shadows ────────────────────────────────────── */
:root {{
  --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.04);
  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.06), 0 1px 2px rgba(0, 0, 0, 0.04);
  --shadow-md: 0 4px 6px rgba(0, 0, 0, 0.05), 0 2px 4px rgba(0, 0, 0, 0.04);
  --shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.07), 0 4px 6px rgba(0, 0, 0, 0.05);
  --shadow-xl: 0 20px 25px rgba(0, 0, 0, 0.08), 0 8px 10px rgba(0, 0, 0, 0.04);

  /* Semantic shadows */
  --shadow-card:        var(--shadow-sm);
  --shadow-hover:       var(--shadow-md);
  --shadow-modal:       0 20px 60px rgba(0, 0, 0, 0.18), 0 0 0 1px var(--color-border);
  --shadow-focus:       0 0 0 3px color-mix(in oklch, var(--color-border-focus) 28%, transparent);
  --shadow-focus-error: 0 0 0 3px color-mix(in oklch, var(--color-error) 28%, transparent);
}}

/* ── Motion ─────────────────────────────────────── */
:root {{
  --duration-instant: 80ms;
  --duration-fast:    120ms;
  --duration-normal:  200ms;
  --duration-slow:    300ms;
  --duration-slower:  400ms;
  --ease-in:          cubic-bezier(0.4, 0, 1, 1);
  --ease-out:         cubic-bezier(0, 0, 0.2, 1);
  --ease-in-out:      cubic-bezier(0.4, 0, 0.2, 1);
  --ease-expo-out:    cubic-bezier(0.16, 1, 0.3, 1);
  --ease-bounce:      cubic-bezier(0.34, 1.56, 0.64, 1);
  --ease-back:        cubic-bezier(0.36, 0, 0.66, -0.56);
  --transition-hover: var(--duration-fast) var(--ease-out);
  --transition-enter: var(--duration-slow) var(--ease-expo-out);
  --transition-exit:  var(--duration-normal) var(--ease-in);
}}

@media (prefers-reduced-motion: reduce) {{
  :root {{
    --duration-instant: 0ms;
    --duration-fast:    0ms;
    --duration-normal:  0ms;
    --duration-slow:    0ms;
    --duration-slower:  0ms;
  }}
}}

/* ── Component Tokens ───────────────────────────── */
:root {{
  /* Buttons */
  --btn-primary-bg:       var(--color-accent);
  --btn-primary-bg-hover: var(--color-accent-hover);
  --btn-primary-hover:    var(--color-accent-hover);
  --btn-primary-text:     #ffffff;
  --btn-radius:           var(--radius-md);
  --btn-border-radius:    var(--radius-md);

  /* Inputs */
  --input-border:        var(--color-border-strong);
  --input-bg:            var(--color-bg-base);
  --input-text:          var(--color-text-primary);
  --input-focus-border:  var(--color-border-focus);
  --input-border-focus:  var(--color-border-focus);
  --input-border-error:  var(--color-error);
  --input-focus-shadow:  var(--shadow-focus);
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

  /* Badges */
  --badge-border-radius: var(--radius-sm);
  --badge-padding:       0.125rem 0.5rem;
  --badge-font-size:     var(--text-xs);
  --badge-font-weight:   var(--weight-medium);

  /* Tables */
  --table-header-bg:    var(--color-bg-subtle);
  --table-border:       var(--color-border);
  --table-row-hover-bg: var(--color-bg-subtle);
  --table-cell-padding: 0.625rem 1rem;

  /* Navigation */
  --nav-bg:                 var(--color-bg-subtle);
  --nav-border:             var(--color-border);
  --nav-item-padding:       0.5rem 0.75rem;
  --nav-item-radius:        var(--radius-md);
  --nav-item-hover-bg:      var(--color-bg-muted);
  --nav-item-active-bg:     var(--color-accent-subtle);
  --nav-item-active-fg:     var(--color-accent-text);
  --nav-item-active-text:   var(--color-accent-text);
  --nav-item-active-border: var(--color-accent);
}}
"""

    notes = a.get("notes")
    if notes:
        css += "\n/* ── Designer Notes ─────────────────────────────── */\n"
        css += f"/* {notes} */\n"

    return css


def generate_tailwind_v4_tokens(key: str, a: dict, custom_accent: Optional[str] = None) -> str:
    """Generate Tailwind CSS v4 `@theme` configuration mapped to semantic CSS variables."""
    base_css = generate_css_tokens(key, a, custom_accent)
    r = _radius_scale(int(a["border_radius_base"]))
    theme_block = f"""@import "tailwindcss";

@theme {{
  /* Semantic colors (automatically adapt to [data-theme="dark"] & OS preference) */
  --color-canvas: var(--color-bg-base);
  --color-surface: var(--color-bg-subtle);
  --color-surface-muted: var(--color-bg-muted);
  --color-border-default: var(--color-border);
  --color-border-strong: var(--color-border-strong);
  --color-ink: var(--color-text-primary);
  --color-ink-secondary: var(--color-text-secondary);
  --color-ink-muted: var(--color-text-tertiary);
  --color-accent: var(--color-accent);
  --color-accent-hover: var(--color-accent-hover);
  --color-accent-subtle: var(--color-accent-subtle);
  --color-success: var(--color-success);
  --color-warning: var(--color-warning);
  --color-error: var(--color-error);

  /* Typography */
  --font-display: {a['font_display']};
  --font-sans: {a['font_sans']};
  --font-mono: {a['font_mono']};

  /* Radii */
  --radius-sm: {r['sm']};
  --radius-md: {r['md']};
  --radius-lg: {r['lg']};
  --radius-xl: {r['xl']};
}}

"""
    return theme_block + base_css


def generate_json_tokens(key: str, a: dict, custom_accent: Optional[str] = None) -> dict:
    """W3C Design Tokens Community Group (DTCG) 1.0 format ($value, $type, $description)."""
    accent = custom_accent or a["accent"]
    dark_accent = custom_accent or a["dark_accent"]
    r = _radius_scale(int(a["border_radius_base"]))
    return {
        "$schema": "https://tr.designtokens.org/format/",
        "$description": f"{key} aesthetic design tokens — {a['description']}",
        "color": {
            "$type": "color",
            "bg": {
                "base":   {"$value": a["bg_base"],   "$extensions": {"mode.dark": a["dark_bg_base"]}},
                "subtle": {"$value": a["bg_subtle"], "$extensions": {"mode.dark": a["dark_bg_subtle"]}},
                "muted":  {"$value": a["bg_muted"],  "$extensions": {"mode.dark": a["dark_bg_muted"]}},
            },
            "text": {
                "primary":   {"$value": a["text_primary"],   "$extensions": {"mode.dark": a["dark_text_primary"]}},
                "secondary": {"$value": a["text_secondary"], "$extensions": {"mode.dark": a["dark_text_secondary"]}},
                "tertiary":  {"$value": a["text_tertiary"],  "$extensions": {"mode.dark": a["dark_text_tertiary"]}},
            },
            "accent": {
                "base":   {"$value": accent,                   "$extensions": {"mode.dark": dark_accent}},
                "hover":  {"$value": a["accent_dark"] if not custom_accent else accent},
                "subtle": {"$value": a["accent_subtle_light"]},
            },
            "border": {
                "base":   {"$value": a["border"],        "$extensions": {"mode.dark": a["dark_border"]}},
                "strong": {"$value": a["border_strong"], "$extensions": {"mode.dark": a["dark_border_strong"]}},
            },
            "semantic": {
                "success": {"$value": a["success"]},
                "warning": {"$value": a["warning"]},
                "error":   {"$value": a["error"]},
            },
        },
        "fontFamily": {
            "$type": "fontFamily",
            "display": {"$value": [f.strip().strip("'\"") for f in a["font_display"].split(",")]},
            "sans":    {"$value": [f.strip().strip("'\"") for f in a["font_sans"].split(",")]},
            "mono":    {"$value": [f.strip().strip("'\"") for f in a["font_mono"].split(",")]},
        },
        "dimension": {
            "$type": "dimension",
            "radius": {
                "sm": {"$value": r["sm"]},
                "md": {"$value": r["md"]},
                "lg": {"$value": r["lg"]},
                "xl": {"$value": r["xl"]},
            },
            "text": {
                "xs":   {"$value": "0.75rem"},
                "sm":   {"$value": "0.8125rem"},
                "base": {"$value": "0.9375rem"},
                "lg":   {"$value": "1.125rem"},
                "xl":   {"$value": "1.25rem"},
                "2xl":  {"$value": "1.5rem"},
                "4xl":  {"$value": "2.375rem"},
            },
        },
        "duration": {
            "$type": "duration",
            "instant": {"$value": "80ms"},
            "fast":    {"$value": "120ms"},
            "normal":  {"$value": "200ms"},
            "slow":    {"$value": "300ms"},
            "slower":  {"$value": "400ms"},
        },
        "$extensions": {
            "com.saas-ux-designer": {
                "aesthetic": key,
                "dtcgVersion": "1.0",
            }
        },
    }


# ─────────────────────────────────────────
# CLI
# ─────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Generate design tokens (CSS, Tailwind v4 @theme, or W3C DTCG 1.0 JSON)"
    )
    parser.add_argument("--aesthetic", "-a", help="Aesthetic name or descriptive keywords")
    parser.add_argument("--accent", help="Override accent color (hex, rgb, or oklch)")
    parser.add_argument(
        "--format",
        choices=["css", "json", "tailwind"],
        default="css",
        help="Output format: css (default), tailwind (Tailwind v4 @theme), or json (W3C DTCG 1.0)",
    )
    parser.add_argument("--output", "-o", help="Output file path (default: stdout)")
    parser.add_argument("--list", action="store_true", help="List available aesthetics")
    args = parser.parse_args()

    if args.list:
        print("\nAvailable aesthetic presets:\n")
        for key, a in AESTHETICS.items():
            aliases = ", ".join(a.get("aliases", []))
            print(f"  {key:<25} — {a['description'][:64]}")
            print(f"  {'':25}   Aliases: {aliases}\n")
        return

    if not args.aesthetic:
        parser.print_help()
        print("\nTip: Use --list to see available aesthetic presets.")
        sys.exit(1)

    result = find_aesthetic(args.aesthetic)
    if not result:
        print(f"Aesthetic '{args.aesthetic}' not found. Use --list to see options.")
        sys.exit(1)

    key, aesthetic = result

    if args.format == "json":
        output = json.dumps(generate_json_tokens(key, aesthetic, args.accent), indent=2)
    elif args.format == "tailwind":
        output = generate_tailwind_v4_tokens(key, aesthetic, args.accent)
    else:
        output = generate_css_tokens(key, aesthetic, args.accent)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"✅ Tokens written to {args.output}")
        print(f"   Aesthetic: {key} ({args.format}) — {aesthetic['description']}")
    else:
        print(output)


if __name__ == "__main__":
    main()
