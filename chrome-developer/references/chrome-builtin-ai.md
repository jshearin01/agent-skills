# Chrome Built-in AI (Gemini Nano) — Complete Reference

## Table of Contents
1. [API Maturity & Requirements](#1-api-maturity--requirements)
2. [Availability, User Activation & Download Progress](#2-availability-user-activation--download-progress)
3. [Prompt API (`LanguageModel`)](#3-prompt-api-languagemodel)
4. [Summarizer API](#4-summarizer-api)
5. [Writer & Rewriter APIs](#5-writer--rewriter-apis)
6. [Translator & Language Detector APIs](#6-translator--language-detector-apis)
7. [Proofreader API](#7-proofreader-api)
8. [Using in Chrome Extensions](#8-using-in-chrome-extensions)
9. [Hybrid Local + Backend Proxy Strategy](#9-hybrid-local--backend-proxy-strategy)
10. [Token Quota Management](#10-token-quota-management)
11. [Privacy, Security & Diagnostics](#11-privacy-security--diagnostics)

---

## 1. API Maturity & Requirements

### API Status by Chrome Version

| API | Status | Notes |
|-----|--------|-------|
| `Summarizer` | ✅ Stable (Chrome 138+) | Desktop Chrome |
| `LanguageDetector` | ✅ Stable (Chrome 138+) | Lightweight expert model |
| `Translator` | ✅ Stable (Chrome 138+) | Requires `{ sourceLanguage, targetLanguage }` |
| `LanguageModel` (Prompt API) | ✅ Stable (Chrome 148+ web pages & Extensions) | Text, JSON Schema `responseConstraint`, multimodal (`image`, `audio`) |
| `Writer` | 🧪 Origin Trial | Register origin trial token or enable flag |
| `Rewriter` | 🧪 Origin Trial | Register origin trial token or enable flag |
| `Proofreader` | 🧪 Origin Trial | Grammar & spelling corrections |

### Hardware & OS Requirements (Gemini Nano)

| Requirement | Minimum |
|-------------|---------|
| OS | Windows 10/11, macOS 13+, Linux, ChromeOS (Chromebook Plus) |
| Free Storage | 22GB on the Chrome profile volume |
| GPU Path | >4GB VRAM |
| CPU Path | 16GB RAM + 4+ CPU cores |
| Network | Unmetered connection for initial model download |

*Not supported on Android/iOS mobile Chrome.*

### Local Dev Flags & TypeScript Types

In `chrome://flags`:
- `#optimization-guide-on-device-model` → **Enabled BypassPerfRequirement** (for local testing on lower-spec GPUs)
- `#prompt-api-for-gemini-nano-multimodal-input` → **Enabled** (for image/audio testing)

```bash
npm install -D @types/dom-chromium-ai
```

---

## 2. Availability, User Activation & Download Progress

Every Built-in AI API exposes `.availability(options?)` returning:
`'available' | 'downloadable' | 'downloading' | 'unavailable'`.

> **Important:**
> 1. When status is `'downloadable'`, calling `.create()` triggers a multi-GB model download and **requires transient user activation** (`navigator.userActivation.isActive`, e.g., inside a button `click` handler).
> 2. `downloadprogress` events report a **normalized `e.loaded` value in `[0, 1]`** (not bytes) — compute percentage with `Math.round(e.loaded * 100)`, **not** `e.loaded / e.total`.

```js
async function createSessionWithDownloadUI(buttonEl, onProgress) {
  if (!('LanguageModel' in globalThis)) {
    throw new Error('LanguageModel API not supported in this browser');
  }

  const options = {
    expectedInputs: [{ type: 'text', languages: ['en'] }],
    expectedOutputs: [{ type: 'text', languages: ['en'] }],
  };

  const status = await LanguageModel.availability(options);
  if (status === 'unavailable') {
    throw new Error('On-device Gemini Nano is unavailable on this hardware');
  }

  if (status === 'downloadable' && !navigator.userActivation.isActive) {
    throw new Error('Trigger model download from a user gesture (e.g., button click)');
  }

  return LanguageModel.create({
    ...options,
    initialPrompts: [
      { role: 'system', content: 'You are a concise, accurate assistant.' }
    ],
    monitor(m) {
      m.addEventListener('downloadprogress', (e) => {
        // e.loaded is normalized to 0..1
        const pct = Math.round(e.loaded * 100);
        onProgress?.(pct);
      });
    },
  });
}
```

---

## 3. Prompt API (`LanguageModel`)

### Session Creation (`initialPrompts`, NOT `systemPrompt`)

> **Breaking API change:** The legacy `systemPrompt` option was removed. Pass system instructions as the first entry in `initialPrompts` with `role: 'system'`.

```js
const params = await LanguageModel.params(); // { defaultTemperature, maxTemperature, defaultTopK, maxTopK }

const session = await LanguageModel.create({
  initialPrompts: [
    { role: 'system', content: 'You are a TypeScript assistant. Reply with clean code only.' },
    { role: 'user', content: 'Prefer strict types and zero external dependencies.' },
    { role: 'assistant', content: 'Understood.' },
  ],
  temperature: Math.min(0.4, params.maxTemperature),
  topK: Math.min(20, params.maxTopK),
});
```

### Text Prompting, Streaming & Cancellation

```js
// Non-streaming
const answer = await session.prompt('Write a type-safe debounce function.');

// Streaming with AbortController
const controller = new AbortController();
cancelBtn.addEventListener('click', () => controller.abort(), { once: true });

try {
  const stream = session.promptStreaming('Explain event loops briefly.', {
    signal: controller.signal,
  });
  outputEl.textContent = '';
  for await (const chunk of stream) {
    outputEl.textContent += chunk;
  }
} catch (err) {
  if (err.name !== 'AbortError') throw err;
}
```

### Structured Output (`responseConstraint` with JSON Schema)

Force deterministic JSON conforming to a JSON Schema:

```js
const schema = {
  type: 'object',
  properties: {
    sentiment: { type: 'string', enum: ['positive', 'neutral', 'negative'] },
    confidence: { type: 'number', minimum: 0, maximum: 1 },
    keyPhrases: { type: 'array', items: { type: 'string' }, maxItems: 5 },
  },
  required: ['sentiment', 'confidence', 'keyPhrases'],
  additionalProperties: false,
};

const rawJson = await session.prompt(
  'Classify this customer review: "Fast delivery, battery lasts all week."',
  { responseConstraint: schema }
);
const parsed = JSON.parse(rawJson);
```

### Multimodal Prompts (`expectedInputs` + `{ type, value }`)

Declare multimodal input types in `expectedInputs` at session creation, and pass content items as `{ type, value }`:

```js
const availability = await LanguageModel.availability({
  expectedInputs: [{ type: 'image' }, { type: 'text' }],
});

if (availability !== 'unavailable') {
  const mmSession = await LanguageModel.create({
    expectedInputs: [{ type: 'image' }, { type: 'text' }],
    initialPrompts: [{ role: 'system', content: 'Describe images accurately and concisely.' }],
  });

  try {
    const imageBlob = await fetch(imageUrl).then((r) => r.blob());
    const result = await mmSession.prompt([
      {
        role: 'user',
        content: [
          { type: 'text', value: 'What objects appear in this image?' },
          { type: 'image', value: imageBlob }, // Blob, ImageBitmap, HTMLImageElement, HTMLCanvasElement, or VideoFrame
        ],
      },
    ]);
    console.log(result);
  } finally {
    mmSession.destroy();
  }
}
```

*(Audio works identically using `expectedInputs: [{ type: 'audio' }]` and `{ type: 'audio', value: audioBlob }`.)*

### Session Cloning & Cleanup

```js
// Clone preserves initialPrompts + conversation history without mutating the base session
const forked = await session.clone();
try {
  return await forked.prompt(userQuery);
} finally {
  forked.destroy(); // Always destroy to release GPU/RAM
}
```

---

## 4. Summarizer API

> **Valid `type` values:** `'tldr'` (no semicolon!), `'key-points'`, `'teaser'`, `'headline'`.

```js
const status = await Summarizer.availability();
if (status !== 'unavailable') {
  const summarizer = await Summarizer.create({
    type: 'tldr',          // 'tldr' | 'key-points' | 'teaser' | 'headline'
    format: 'markdown',    // 'plain-text' | 'markdown'
    length: 'short',       // 'short' | 'medium' | 'long'
    sharedContext: 'Technical documentation for web developers.',
    monitor(m) {
      m.addEventListener('downloadprogress', (e) => {
        console.log(`Summarizer download: ${Math.round(e.loaded * 100)}%`);
      });
    },
  });

  try {
    const summary = await summarizer.summarize(articleText, {
      context: 'Focus on breaking API changes.',
    });
    // Or streaming:
    // for await (const chunk of summarizer.summarizeStreaming(articleText)) { ... }
    console.log(summary);
  } finally {
    summarizer.destroy();
  }
}
```

| `type` | Output Style |
|--------|--------------|
| `'tldr'` | Short overview paragraph |
| `'key-points'` | Bulleted list of core takeaways |
| `'teaser'` | Engaging hook/excerpt |
| `'headline'` | Single-line title |

---

## 5. Writer & Rewriter APIs

*(Origin Trial — verify availability and register trial tokens if deploying publicly.)*

### Writer API
> **Valid `tone` values:** `'formal' | 'neutral' | 'casual'` (NOT `'professional'`).

```js
if ('Writer' in globalThis && (await Writer.availability()) !== 'unavailable') {
  const writer = await Writer.create({
    tone: 'formal',        // 'formal' | 'neutral' | 'casual'
    format: 'markdown',    // 'plain-text' | 'markdown'
    length: 'medium',      // 'short' | 'medium' | 'long'
    sharedContext: 'B2B developer release notes.',
  });

  try {
    const draft = await writer.write('Announce WebGPU compute support in v2.0', {
      context: 'Keep it concise and factual.',
    });
    console.log(draft);
  } finally {
    writer.destroy();
  }
}
```

### Rewriter API
> **Valid `tone` values:** `'more-formal' | 'as-is' | 'more-casual'` (NOT `'formal'` or `'casual'`).  
> **Valid `length` values:** `'shorter' | 'as-is' | 'longer'`.

```js
if ('Rewriter' in globalThis && (await Rewriter.availability()) !== 'unavailable') {
  const rewriter = await Rewriter.create({
    tone: 'more-casual',   // 'more-formal' | 'as-is' | 'more-casual'
    format: 'plain-text',  // 'as-is' | 'plain-text' | 'markdown'
    length: 'shorter',     // 'shorter' | 'as-is' | 'longer'
    sharedContext: 'Converting dense legal copy into clear user-facing help text.',
  });

  try {
    const rewritten = await rewriter.rewrite(formalText, {
      context: 'Preserve all dates and dollar figures.',
    });
    console.log(rewritten);
  } finally {
    rewritten.destroy();
  }
}
```

---

## 6. Translator & Language Detector APIs

Both use compact on-device expert models (not Gemini Nano) and are stable in Chrome 138+ desktop.

```js
// 1. Detect language
const detector = await LanguageDetector.create();
try {
  const detections = await detector.detect('Hola, ¿cómo estás?');
  const { detectedLanguage, confidence } = detections[0]; // e.g. 'es', 0.98
  console.log(detectedLanguage, confidence);
} finally {
  detector.destroy();
}

// 2. Translate — ALWAYS pass { sourceLanguage, targetLanguage } to availability() AND create()
const pair = { sourceLanguage: 'en', targetLanguage: 'ja' };
const pairStatus = await Translator.availability(pair);

if (pairStatus !== 'unavailable') {
  const translator = await Translator.create({
    ...pair,
    monitor(m) {
      m.addEventListener('downloadprogress', (e) => {
        console.log(`Language pack: ${Math.round(e.loaded * 100)}%`);
      });
    },
  });
  try {
    const translated = await translator.translate('Hello, world!');
    console.log(translated);
  } finally {
    translator.destroy();
  }
}
```

---

## 7. Proofreader API

*(Origin Trial)* Returns `{ correctedInput, corrections }` where each correction includes character offsets (`startIndex`, `endIndex`), `correction`, and optional `type`/`explanation`:

```js
if ('Proofreader' in globalThis) {
  const status = await Proofreader.availability({ expectedInputLanguages: ['en'] });
  if (status !== 'unavailable') {
    const proofreader = await Proofreader.create({
      expectedInputLanguages: ['en'],
    });
    try {
      const result = await proofreader.proofread(
        'Their are many mistake in this sentance.'
      );
      console.log('Corrected:', result.correctedInput);
      for (const c of result.corrections) {
        console.log(`[${c.startIndex}..${c.endIndex}] -> "${c.correction}" (${c.type ?? 'edit'})`);
      }
    } finally {
      proofreader.destroy();
    }
  }
}
```

---

## 8. Using in Chrome Extensions

Chrome 148+ supports `LanguageModel`, `Summarizer`, `Translator`, and `LanguageDetector` directly in extension popups, side panels, offscreen documents, and service workers without needing origin trial tokens (add `"trial_tokens"` in `manifest.json` only for origin-trial APIs like `Writer`/`Rewriter`/`Proofreader`).

```js
// background.js
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === 'summarize' && sender.id === chrome.runtime.id) {
    summarizeText(msg.content)
      .then((summary) => sendResponse({ ok: true, summary }))
      .catch((err) => sendResponse({ ok: false, error: err.message }));
    return true;
  }
});

async function summarizeText(content) {
  if (!('Summarizer' in globalThis)) return null;
  if ((await Summarizer.availability()) === 'unavailable') return null;

  const summarizer = await Summarizer.create({ type: 'key-points', length: 'short' });
  try {
    return await summarizer.summarize(content.slice(0, 12000));
  } finally {
    summarizer.destroy();
  }
}
```

---

## 9. Hybrid Local + Backend Proxy Strategy

> **Security Rule:** NEVER embed cloud LLM API keys (Anthropic, OpenAI, Gemini) in browser JavaScript or Chrome extensions — anyone can extract them from DevTools or the extension bundle. Always route cloud fallback requests through your own authenticated backend proxy (e.g., `/api/ai/complete`).

```js
class SmartAI {
  constructor({ proxyEndpoint = '/api/ai/complete', systemPrompt = 'You are helpful.' } = {}) {
    this.proxyEndpoint = proxyEndpoint;
    this.systemPrompt = systemPrompt;
    this.localSession = null;
  }

  async init() {
    if ('LanguageModel' in globalThis) {
      const status = await LanguageModel.availability();
      if (status === 'available') {
        this.localSession = await LanguageModel.create({
          initialPrompts: [{ role: 'system', content: this.systemPrompt }],
        });
      }
    }
  }

  async complete(prompt, { requiresAccuracy = false, maxTokens = 512, preferLocal = true } = {}) {
    let fitsLocally = false;
    if (this.localSession && preferLocal && !requiresAccuracy) {
      const promptUsage = await this.localSession.measureInputUsage(prompt);
      const remaining = this.localSession.inputQuota - this.localSession.inputUsage;
      fitsLocally = promptUsage < remaining;
    }

    if (fitsLocally) {
      return { text: await this.localSession.prompt(prompt), source: 'local-gemini-nano' };
    }

    // Fallback to your own server-side API route (holds provider API keys safely on the server)
    const resp = await fetch(this.proxyEndpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({
        system: this.systemPrompt,
        prompt,
        maxTokens,
      }),
    });
    if (!resp.ok) throw new Error(`Backend AI proxy error: ${resp.status}`);
    const data = await resp.json();
    return { text: data.text, source: 'cloud-proxy' };
  }

  destroy() {
    this.localSession?.destroy();
    this.localSession = null;
  }
}
```

---

## 10. Token Quota Management

> **Updated API names:** Use `session.inputQuota`, `session.inputUsage`, and `await session.measureInputUsage(prompt)` (replacing removed `maxTokens`, `tokensSoFar`, `tokensLeft`, and `countPromptTokens`).

```js
const session = await LanguageModel.create({
  initialPrompts: [{ role: 'system', content: 'You are a concise assistant.' }],
});

const remaining = session.inputQuota - session.inputUsage;
const needed = await session.measureInputUsage(userPrompt);

console.log(`Quota: ${session.inputQuota} | Used: ${session.inputUsage} | Prompt: ${needed}`);

if (needed > remaining) {
  // Summarize or recreate session with compacted context
  const summarizer = await Summarizer.create({ type: 'tldr', length: 'short' });
  const compacted = await summarizer.summarize(userPrompt);
  summarizer.destroy();
  const reply = await session.prompt(compacted);
  console.log(reply);
}
```

---

## 11. Privacy, Security & Diagnostics

- **On-device execution**: Prompts and responses stay local on the user's device.
- **Prompt injection hygiene**: When summarizing or analyzing arbitrary web page text, wrap untrusted text in explicit `<page_content>...</page_content>` delimiters and instruct the system prompt to treat it strictly as data.
- **Diagnostics pages**: `chrome://on-device-internals`, `chrome://components`, `chrome://flags`.

```js
// Safe DevTools diagnostic check across all Built-in AI APIs
async function checkAllBuiltInAI() {
  const checks = [
    ['LanguageModel', () => LanguageModel.availability()],
    ['Summarizer', () => Summarizer.availability()],
    ['LanguageDetector', () => LanguageDetector.availability()],
    // Translator requires an explicit language pair!
    ['Translator (en->es)', () => Translator.availability({ sourceLanguage: 'en', targetLanguage: 'es' })],
    ['Writer', () => Writer.availability()],
    ['Rewriter', () => Rewriter.availability()],
    ['Proofreader', () => Proofreader.availability({ expectedInputLanguages: ['en'] })],
  ];

  const rows = [];
  for (const [name, fn] of checks) {
    const globalKey = name.split(' ')[0];
    if (!(globalKey in globalThis)) {
      rows.push({ api: name, status: 'not-exposed' });
      continue;
    }
    try {
      rows.push({ api: name, status: await fn() });
    } catch (e) {
      rows.push({ api: name, status: `error: ${e.message}` });
    }
  }
  console.table(rows);
}
```
