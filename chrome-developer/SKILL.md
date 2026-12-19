---
name: chrome-developer
description: >
  Expert Chrome platform developer skill covering advanced browser APIs and local AI. Use whenever
  working on Chrome extensions (Manifest V3, service workers, offscreen documents, declarativeNetRequest),
  WebAssembly (Wasm 3.0, SIMD, Threads, GC, Memory64, wasm-bindgen-cli, Emscripten), WebGPU (compute
  shaders, WGSL, render bundles), WebNN (MLTensor, MLGraphBuilder), Chrome Built-in AI (Gemini Nano
  LanguageModel Prompt API, Summarizer, Translator, LanguageDetector, Writer, Rewriter, Proofreader),
  local ML inference (Transformers.js v3/v4, ONNX Runtime Web, WebLLM, Qwen3, Gemma 3/3n, Phi-4-mini,
  SmolLM3), or IndexedDB (NoSQL, relational, native Float32Array vector search, graph traversal, PGlite
  + pgvector, and Cache API model caching). Also use for Chrome DevTools, internal diagnostic pages,
  and performance profiling.
---

# Chrome Developer — Advanced Platform Skill

Build production Chrome extensions, WebGPU/WebNN/Wasm 3.0 compute apps, on-device AI experiences, and IndexedDB-backed browser databases using current Chrome platform APIs.

## Capability & Maturity Map

| Domain | Key APIs / Toolchains | Maturity | Deep Reference |
|--------|----------------------|----------|----------------|
| **Chrome Extensions (MV3)** | Service Workers, Offscreen Docs, `declarativeNetRequest` (30k dynamic rules), Side Panel | ✅ Stable | [chrome-extensions-mv3.md](references/chrome-extensions-mv3.md) |
| **WebAssembly 3.0** | GC, Memory64, Relaxed SIMD, Threads, Tail Calls, Exceptions (`wasm-bindgen-cli`, `trunk`, Emscripten) | ✅ Stable | [webgpu-webnn-webassembly.md](references/webgpu-webnn-webassembly.md) |
| **WebGPU** | Compute & Render Pipelines, WGSL, `adapter.info`, Render Bundles, Compatibility Mode | ✅ Stable (all major browsers) | [webgpu-webnn-webassembly.md](references/webgpu-webnn-webassembly.md) |
| **WebNN** | `MLContext`, `MLGraphBuilder`, `MLTensor` (`createTensor`/`writeTensor`/`dispatch`/`readTensor`) | 🧪 Origin Trial | [webgpu-webnn-webassembly.md](references/webgpu-webnn-webassembly.md) |
| **Chrome Built-in AI** | `Summarizer`/`Translator`/`LanguageDetector` (Chrome 138+); `LanguageModel` Prompt API (Chrome 148+ web & extensions); `Writer`/`Rewriter`/`Proofreader` (OT) | ✅ / 🧪 Desktop Chrome | [chrome-builtin-ai.md](references/chrome-builtin-ai.md) |
| **Local ML + HF WebGPU** | **Transformers.js v4** (C++ WebGPU runtime, Feb 2026) & v3, ONNX Runtime Web, WebLLM | ✅ Stable | [hf-webgpu-models.md](references/hf-webgpu-models.md) |
| **IndexedDB & PGlite** | `idb`, native `Float32Array` vector store, Graph DB, Cache API, PGlite + `pgvector` | ✅ Stable | [indexeddb-advanced.md](references/indexeddb-advanced.md) |

---

## 1. Chrome Extensions (Manifest V3)

Core invariants:
- **Register all event listeners synchronously at top level** in `background.js` (service workers suspend when idle).
- **Persist state** in `chrome.storage.local` (10MB default since Chrome 114; unlimited with `unlimitedStorage`), `chrome.storage.session` (10MB), or **IndexedDB** (works directly in MV3 Service Workers).
- **Offscreen documents**: Use for DOM APIs (`DOMParser`, audio, clipboard, canvas). Never list `offscreen.html` in `web_accessible_resources`.
- **Action button**: `action.default_popup` and `chrome.action.onClicked` are mutually exclusive — pick one.
- **Message passing**: Return `true` from `onMessage` *only* when responding asynchronously.
- **Network rules (`declarativeNetRequest`)**: Up to 30,000 dynamic rules (Chrome 121+). Use `requestDomains` / `initiatorDomains` (replaces deprecated `domains`).

```js
// background.js — top-level listener + async offscreen helper
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === 'getSettings') {
    chrome.storage.local.get('settings').then(({ settings = {} }) => sendResponse(settings));
    return true; // Keep channel open ONLY for async responses
  }
});
```

> Full manifest template, permissions, DNR, Side Panel, Native Messaging, testing & CWS publishing: [references/chrome-extensions-mv3.md](references/chrome-extensions-mv3.md) and runnable starter in `scripts/extension-boilerplate/`.

---

## 2. WebAssembly 3.0

- **Rust**: `wasm-pack` is archived — build with `cargo build --target wasm32-unknown-unknown --release` + **`wasm-bindgen-cli`** (libraries) or **`trunk`** (web apps), then optimize with `wasm-opt -O3 --enable-simd`.
- **C/C++**: Emscripten (`emcc -O3 --use-port=emdawnwebgpu` for WebGPU, `-pthread` for threads).
- **SharedArrayBuffer / Threads**: Serve COOP (`same-origin`) + COEP (`require-corp`) headers.
- **Feature detection**: Use named imports from `wasm-feature-detect` (`simd`, `relaxedSimd`, `threads`, `gc`, `memory64`, `tailCall`, `exceptions`, `multiMemory`).

```bash
cargo build --target wasm32-unknown-unknown --release
wasm-bindgen target/wasm32-unknown-unknown/release/my_crate.wasm --out-dir pkg --target web
```

---

## 3. WebGPU & WebNN

### WebGPU Essentials
- Use synchronous **`adapter.info`** (`adapter.requestAdapterInfo()` was removed in Chrome 127+).
- Build render bundles via **`device.createRenderBundleEncoder(...)`** + `.finish()` (there is no `device.createRenderBundle()`).
- Use `{ featureLevel: 'compatibility' }` when targeting older OpenGL ES / D3D11 GPUs.
- Note: `adapter.limits.maxBufferSize` is a per-buffer cap, **not** total GPU VRAM.

```js
const adapter = await navigator.gpu?.requestAdapter({ powerPreference: 'high-performance' });
if (!adapter) throw new Error('WebGPU unavailable');
const { vendor, architecture } = adapter.info; // synchronous
const device = await adapter.requestDevice();

// Render bundle pattern
const bundleEncoder = device.createRenderBundleEncoder({ colorFormats: [format] });
bundleEncoder.setPipeline(renderPipeline);
bundleEncoder.draw(3);
const bundle = bundleEncoder.finish();
renderPass.executeBundles([bundle]);
```

### WebNN Essentials (`MLTensor` + `shape`)
Legacy `dimensions` and `context.compute()` were removed. Use `shape` descriptors and `MLTensor` (`createTensor` → `writeTensor` → `dispatch` → `readTensor`), `averagePool2d` (no `globalAveragePool`), and `quantizeLinear`/`dequantizeLinear` for NPU execution:

```js
const context = await navigator.ml.createContext({ deviceType: 'gpu' }); // 'cpu' | 'gpu' | 'npu'
const builder = new MLGraphBuilder(context);
const x = builder.input('x', { dataType: 'float32', shape: [1, 128] });
const graph = await builder.build({ y: builder.relu(x) });

const inTensor = await context.createTensor({ dataType: 'float32', shape: [1, 128], writable: true });
const outTensor = await context.createTensor({ dataType: 'float32', shape: [1, 128], readable: true });
context.writeTensor(inTensor, inputData);
context.dispatch(graph, { x: inTensor }, { y: outTensor });
const result = new Float32Array(await context.readTensor(outTensor));
inTensor.destroy(); outTensor.destroy(); graph.destroy();
```

> Full WGSL, WebGPU compute/render, WebNN ops, and Rust `wgpu` / Emscripten recipes: [references/webgpu-webnn-webassembly.md](references/webgpu-webnn-webassembly.md) and [scripts/webgpu-compute-demo.js](scripts/webgpu-compute-demo.js).

---

## 4. Chrome Built-in AI (Gemini Nano)

- **Stability**: `Summarizer`, `Translator`, `LanguageDetector` are stable (Chrome 138+); `LanguageModel` (Prompt API) is stable on web pages & extensions (Chrome 148+); `Writer`, `Rewriter`, `Proofreader` are in Origin Trial.
- **Breaking API rules**:
  - Pass system instructions in **`initialPrompts: [{ role: 'system', content }]`** (removed `systemPrompt`).
  - Measure quotas with **`session.inputQuota`**, **`session.inputUsage`**, and **`await session.measureInputUsage(prompt)`** (removed `maxTokens`/`tokensLeft`/`countPromptTokens`).
  - Gate `'downloadable'` creation behind **`navigator.userActivation.isActive`** and compute progress with normalized `e.loaded` (`Math.round(e.loaded * 100)`).
  - Multimodal inputs require `expectedInputs: [{ type: 'image' }]` (or `'audio'`) and `{ type, value }` items.
  - Use **`responseConstraint`** (JSON Schema) for structured outputs.
  - Valid enums: Summarizer `'tldr' | 'key-points' | 'teaser' | 'headline'`; Writer `'formal' | 'neutral' | 'casual'`; Rewriter `'more-formal' | 'as-is' | 'more-casual'`; `Translator.availability({ sourceLanguage, targetLanguage })`.
  - **Security**: Never embed cloud provider API keys in client JS — route cloud fallbacks through your own backend proxy.

```js
const status = await LanguageModel.availability();
if (status === 'available' || (status === 'downloadable' && navigator.userActivation.isActive)) {
  const session = await LanguageModel.create({
    initialPrompts: [{ role: 'system', content: 'Respond concisely.' }],
    monitor(m) {
      m.addEventListener('downloadprogress', (e) => console.log(`${Math.round(e.loaded * 100)}%`));
    },
  });
  try {
    const cost = await session.measureInputUsage(userInput);
    if (cost < session.inputQuota - session.inputUsage) {
      const json = await session.prompt(userInput, { responseConstraint: myJsonSchema });
      console.log(JSON.parse(json));
    }
  } finally {
    session.destroy();
  }
}
```

> Full Prompt, Summarizer, Writer, Rewriter, Translator, Proofreader, and backend-proxy fallback patterns: [references/chrome-builtin-ai.md](references/chrome-builtin-ai.md) and [scripts/local-inference-demo.js](scripts/local-inference-demo.js).

---

## 5. Local ML Inference & HuggingFace Models on WebGPU

| Framework | Best For | Notes |
|-----------|----------|-------|
| **Transformers.js (v3/v4)** | ONNX NLP, embeddings, vision, Whisper, small LLMs | **v4 (Feb 2026)** introduces a C++-rewritten WebGPU runtime; use `onnx-community/*` repos & `dtype: 'q4f16'` |
| **WebLLM** | Larger browser LLMs (3B–8B) with MLC WebGPU kernels | Qwen3 IDs omit `-Instruct` (`Qwen3-4B-q4f16_1-MLC`, `Qwen3-8B-q4f16_1-MLC`) |
| **ONNX Runtime Web** | Custom production ONNX models (`['webgpu', 'wasm']`) | Match `wasmPaths` to installed version |

**Recommended browser models:**
- **LLMs (Transformers.js ONNX)**: `onnx-community/Qwen3-0.6B-ONNX`, `onnx-community/Qwen3-1.7B-ONNX`, `onnx-community/Qwen3-4B-ONNX`, `onnx-community/Phi-4-mini-instruct-ONNX`, `onnx-community/SmolLM3-3B-ONNX`, `onnx-community/gemma-3-1b-it-ONNX`
- **LLMs (WebLLM MLC)**: `Qwen3-4B-q4f16_1-MLC`, `Qwen3-8B-q4f16_1-MLC`, `Phi-4-mini-instruct-q4f16_1-MLC`, `gemma-3-4b-it-q4f16_1-MLC`
- **Embeddings**: `onnx-community/embeddinggemma-300m-ONNX`, `onnx-community/Qwen3-Embedding-0.6B-ONNX`, `Xenova/bge-small-en-v1.5`

**Key rules**: Always run inference inside a **Web Worker**; rely on Cache API (`env.useBrowserCache = true`, not Node-only `cache_dir`); slice 2D `[batch, dims]` Tensors properly when batch-embedding; upload custom ONNX repos with the `hf` CLI (`hf upload`, replacing deprecated `huggingface-cli`).

> Complete model catalog, Web Worker & RAG pipelines, ONNX export + MatMulNBits `q4f16` quantization: [references/hf-webgpu-models.md](references/hf-webgpu-models.md) and [scripts/hf-webgpu-inference.js](scripts/hf-webgpu-inference.js).

---

## 6. IndexedDB & In-Browser Databases

- Prefer the **`idb`** promise wrapper (`npm install idb`); works in pages, Web Workers, and MV3 Service Workers.
- Inside `upgrade(db, oldVersion, newVersion, tx)`, **always use `tx.objectStore(...)`** (never call `db.transaction(...)` inside `upgrade`).
- IndexedDB's Structured Clone algorithm **natively stores `Float32Array`** and `ArrayBuffer` — store embeddings directly as `Float32Array` without `Array.from()`.
- For full SQL + HNSW vector search, use **PGlite + `pgvector`** (format vector params with brackets: `` `[${vec.join(',')}]` ``).

> Complete NoSQL, relational, vector, graph, quota estimation, migration, and PGlite patterns: [references/indexeddb-advanced.md](references/indexeddb-advanced.md) and [scripts/indexeddb-patterns.js](scripts/indexeddb-patterns.js).

---

## 7. Chrome Diagnostic Pages

- `chrome://gpu` — WebGPU/Dawn adapter status and driver workarounds
- `chrome://on-device-internals` — Gemini Nano model download & version status
- `chrome://extensions` — Inspect MV3 service workers & offscreen documents
- `chrome://flags` — Toggle experimental WebNN / Built-in AI features
- DevTools → **Application** → IndexedDB / Cache Storage / Service Workers

---

## Reference Files & Scripts

**References:**
- [references/chrome-extensions-mv3.md](references/chrome-extensions-mv3.md)
- [references/webgpu-webnn-webassembly.md](references/webgpu-webnn-webassembly.md)
- [references/chrome-builtin-ai.md](references/chrome-builtin-ai.md)
- [references/hf-webgpu-models.md](references/hf-webgpu-models.md)
- [references/indexeddb-advanced.md](references/indexeddb-advanced.md)

**Runnable Scripts:**
- `scripts/extension-boilerplate/` — Complete MV3 extension (`manifest.json`, `background.js`, `content.js`, `popup.html`, `popup.js`, `offscreen.html`, `offscreen.js`)
- [scripts/webgpu-compute-demo.js](scripts/webgpu-compute-demo.js) — WebGPU ReLU, MatMul, and Softmax compute shaders
- [scripts/local-inference-demo.js](scripts/local-inference-demo.js) — Multi-backend degradation chain (Built-in AI → Transformers.js → backend proxy)
- [scripts/hf-webgpu-inference.js](scripts/hf-webgpu-inference.js) — HuggingFace + WebGPU SmartLLM, batch embeddings, and BrowserRAG
- [scripts/indexeddb-patterns.js](scripts/indexeddb-patterns.js) — Document, Relational, Vector (CPU + WebGPU), Graph, and ModelCache stores
