# HuggingFace Models + WebGPU — Complete Reference

## Table of Contents
1. [Model Catalog for Browser Inference](#1-model-catalog-for-browser-inference)
2. [Quantization & dtype Guide](#2-quantization--dtype-guide)
3. [Transformers.js v3 & v4 — Full API](#3-transformersjs-v3--v4--full-api)
4. [WebLLM — Large Model Inference](#4-webllm--large-model-inference)
5. [Worker Patterns](#5-worker-patterns)
6. [Model Caching Architecture](#6-model-caching-architecture)
7. [RAG Pipeline with IDB](#7-rag-pipeline-with-idb)
8. [ONNX Conversion, Quantization & Upload (`hf` CLI)](#8-onnx-conversion-quantization--upload-hf-cli)
9. [Performance Tips](#9-performance-tips)
10. [Multimodal Models](#10-multimodal-models)

---

## 1. Model Catalog for Browser Inference

### LLM Chat / Instruction Models (Transformers.js + WebGPU — ONNX Repos)

> **Important:** Transformers.js runs **ONNX** models (typically under `onnx-community/*`), not raw PyTorch `.safetensors` repos.

| Model | Size | Est. VRAM (`q4f16`) | Use Case | ONNX HF Repo ID |
|-------|------|---------------------|----------|-----------------|
| **SmolLM2-360M** | 360M | ~0.3GB | Ultra-fast classification / simple chat | `onnx-community/SmolLM2-360M-Instruct-ONNX` |
| **Qwen3-0.6B** | 0.6B | ~0.5GB | Compact reasoning, multilingual | `onnx-community/Qwen3-0.6B-ONNX` |
| **Gemma-3-1B** | 1B | ~0.8GB | Fast multilingual chat | `onnx-community/gemma-3-1b-it-ONNX` |
| **SmolLM2-1.7B** | 1.7B | ~1.0GB | Lightweight general chat | `onnx-community/SmolLM2-1.7B-Instruct-ONNX` |
| **Qwen3-1.7B** | 1.7B | ~1.2GB | Coding & reasoning on modest GPUs | `onnx-community/Qwen3-1.7B-ONNX` |
| **SmolLM3-3B** | 3B | ~2.0GB | Dual-mode reasoning & general chat | `onnx-community/SmolLM3-3B-ONNX` |
| **Phi-4-mini** | 3.8B | ~2.5GB | Strong STEM, structured reasoning | `onnx-community/Phi-4-mini-instruct-ONNX` |
| **Qwen3-4B** | 4B | ~2.8GB | Top quality under 4GB VRAM | `onnx-community/Qwen3-4B-ONNX` |

### LLM Chat Models (WebLLM — MLC-Compiled WebGPU)

> **Naming note:** Qwen3 WebLLM IDs do **not** include `-Instruct` (e.g., `Qwen3-4B-q4f16_1-MLC`, `Qwen3-8B-q4f16_1-MLC`). Always verify IDs against `prebuiltAppConfig.model_list` for your installed `@mlc-ai/web-llm` version.

| Model | Est. VRAM | WebLLM Model ID |
|-------|-----------|-----------------|
| SmolLM2-1.7B | ~1.0GB | `SmolLM2-1.7B-Instruct-q4f16_1-MLC` |
| Llama-3.2-3B | ~2.0GB | `Llama-3.2-3B-Instruct-q4f16_1-MLC` |
| Phi-4-mini | ~2.5GB | `Phi-4-mini-instruct-q4f16_1-MLC` |
| Gemma-3-4B / 3n | ~2.7GB | `gemma-3-4b-it-q4f16_1-MLC` |
| **Qwen3-4B** | ~3.0GB | `Qwen3-4B-q4f16_1-MLC` |
| Qwen2.5-Coder-7B | ~5.0GB | `Qwen2.5-Coder-7B-Instruct-q4f16_1-MLC` |
| **Qwen3-8B** | ~5.5GB | `Qwen3-8B-q4f16_1-MLC` |

### Embedding Models (for Vector Search / Browser RAG)

| Model | Dims | Est. Size | Use Case |
|-------|------|-----------|----------|
| `onnx-community/embeddinggemma-300m-ONNX` | 768 (Matryoshka) | ~200MB (`q4`) | Top compact multilingual retrieval |
| `onnx-community/Qwen3-Embedding-0.6B-ONNX` | 1024 (Matryoshka) | ~400MB (`q4f16`) | High-accuracy semantic search & code retrieval |
| `Xenova/bge-small-en-v1.5` | 384 | ~33MB (`q8`) | Lightweight English retrieval |
| `Xenova/all-MiniLM-L6-v2` | 384 | ~22MB (`q8`) | Ultra-small fast baseline |

### Vision & Audio Models

| Model | Task | ONNX HF Repo ID |
|-------|------|-----------------|
| Florence-2 | Captioning, OCR, object detection | `onnx-community/Florence-2-base-ft` |
| Whisper Large v3 Turbo | Multilingual speech-to-text | `onnx-community/whisper-large-v3-turbo` |
| SmolVLM / Qwen2.5-VL | Multimodal image + text Q&A | `onnx-community/SmolVLM-Instruct` / `onnx-community/Qwen2.5-VL-3B-Instruct` |

---

## 2. Quantization & `dtype` Guide

| `dtype` | Description | Relative Size | Recommended For |
|---------|-------------|---------------|-----------------|
| `fp32` | 32-bit float | 4× | Tiny models or CPU parity debugging |
| `fp16` | 16-bit float | 2× | Small encoders & vision heads on WebGPU |
| `q8` | 8-bit integer | 1× | WASM CPU fallback & small embedders |
| `q4` | 4-bit weights | ~0.5× | Memory-constrained devices |
| **`q4f16`** | 4-bit weights + fp16 activations | ~0.6× | **Default for LLMs on WebGPU** |

**Rule of thumb:** `VRAM (GB) ≈ param_billions × bytes_per_param × 1.15` (plus KV-cache overhead for long contexts).

### Per-Component `dtype` (Encoder-Decoder / Vision Models)

```js
import { Florence2ForConditionalGeneration } from '@huggingface/transformers';

const model = await Florence2ForConditionalGeneration.from_pretrained(
  'onnx-community/Florence-2-base-ft',
  {
    dtype: {
      embed_tokens: 'fp16',
      vision_encoder: 'fp16',
      encoder_model: 'q4',
      decoder_model_merged: 'q4',
    },
    device: 'webgpu',
  }
);
```

---

## 3. Transformers.js v3 & v4 — Full API

> **Transformers.js v4 (released Feb 2026):** Rewrites the WebGPU runtime in C++ (compiling to WASM + Dawn/WebGPU), delivering substantial throughput gains, broader operator coverage, and unified browser + Node/Bun/Deno WebGPU execution while keeping the same high-level `pipeline` and `AutoModel` APIs introduced in v3.

### Pipeline API (Browser)

```js
import { pipeline, env, TextStreamer } from '@huggingface/transformers';

// Browser cache uses the Cache API (note: `cache_dir` is Node.js-only, not used in browsers)
env.allowRemoteModels = true;
env.useBrowserCache = true;

const generator = await pipeline('text-generation', 'onnx-community/Qwen3-4B-ONNX', {
  device: 'webgpu',
  dtype: 'q4f16',
  progress_callback(p) {
    if (p.status === 'progress') {
      console.log(`Downloading ${p.file}: ${Math.round(p.progress ?? 0)}%`);
    }
  },
});

const messages = [
  { role: 'system', content: 'You are a helpful assistant.' },
  { role: 'user', content: 'Explain WebGPU compute shaders in 2 sentences.' },
];

const streamer = new TextStreamer(generator.tokenizer, {
  skip_prompt: true,
  callback_function: (token) => {
    outputEl.textContent += token;
  },
});

await generator(messages, { max_new_tokens: 256, do_sample: false, streamer });
```

### Low-Level API (`AutoTokenizer` + `AutoModelForCausalLM`)

```js
import {
  AutoTokenizer,
  AutoModelForCausalLM,
  TextStreamer,
} from '@huggingface/transformers';

const modelId = 'onnx-community/Qwen3-4B-ONNX';
const tokenizer = await AutoTokenizer.from_pretrained(modelId);
const model = await AutoModelForCausalLM.from_pretrained(modelId, {
  device: 'webgpu',
  dtype: 'q4f16',
});

const messages = [
  { role: 'system', content: 'You are concise.' },
  { role: 'user', content: 'Hello!' },
];
const prompt = tokenizer.apply_chat_template(messages, {
  tokenize: false,
  add_generation_prompt: true,
});

// Transformers.js returns JS Tensors directly — do NOT pass PyTorch `return_tensors: 'pt'`
const inputs = tokenizer(prompt);

let generated = '';
const streamer = new TextStreamer(tokenizer, {
  skip_prompt: true,
  callback_function: (chunk) => {
    generated += chunk;
    outputEl.textContent = generated;
  },
});

await model.generate({
  ...inputs,
  max_new_tokens: 256,
  do_sample: true,
  temperature: 0.7,
  top_p: 0.9,
  streamer,
});
```

### Batch Embeddings (Correct 2D Tensor Slicing)

In Transformers.js, calling a `feature-extraction` pipeline on an array of strings returns a single **2D `Tensor`** with shape `[batchSize, dims]` (not an array of Tensors). Slice rows via `tensor.dims` or `tensor.tolist()`:

```js
async function batchEmbed(embedder, texts, batchSize = 16) {
  const vectors = [];
  for (let i = 0; i < texts.length; i += batchSize) {
    const batch = texts.slice(i, i + batchSize);
    const tensor = await embedder(batch, { pooling: 'mean', normalize: true });
    const [rows, dims] = tensor.dims;
    for (let r = 0; r < rows; r++) {
      vectors.push(new Float32Array(tensor.data.subarray(r * dims, (r + 1) * dims)));
    }
  }
  return vectors;
}
```

---

## 4. WebLLM — Large Model Inference

### Engine Setup in a Web Worker

```js
// worker.js
import { MLCEngine } from '@mlc-ai/web-llm';

const engine = new MLCEngine();

self.onmessage = async ({ data }) => {
  switch (data.type) {
    case 'load':
      engine.setInitProgressCallback((report) => {
        self.postMessage({ type: 'progress', ...report });
      });
      await engine.reload(data.modelId, data.engineConfig);
      self.postMessage({ type: 'loaded' });
      break;

    case 'chat': {
      const stream = await engine.chat.completions.create({
        messages: data.messages,
        stream: true,
        temperature: data.temperature ?? 0.7,
        max_tokens: data.maxTokens ?? 1024,
        response_format: data.responseFormat,
      });
      for await (const chunk of stream) {
        const content = chunk.choices[0]?.delta?.content || '';
        if (content) self.postMessage({ type: 'chunk', content });
      }
      self.postMessage({ type: 'done', stats: await engine.runtimeStatsText() });
      break;
    }

    case 'reset':
      await engine.resetChat();
      self.postMessage({ type: 'reset' });
      break;
  }
};
```

### Structured JSON Output in WebLLM

```js
const response = await engine.chat.completions.create({
  messages: [{ role: 'user', content: 'Extract name and email from: "Contact Jane at jane@acme.com"' }],
  response_format: {
    type: 'json_object',
    schema: JSON.stringify({
      type: 'object',
      properties: {
        name: { type: 'string' },
        email: { type: 'string' },
      },
      required: ['name', 'email'],
    }),
  },
});
const extracted = JSON.parse(response.choices[0].message.content);
```

---

## 5. Worker Patterns

Always run WebGPU/ONNX inference in a dedicated Web Worker (`new Worker(new URL('./worker.js', import.meta.url), { type: 'module' })`) so model compilation and tokenization never block the main UI thread. Use Transferable `ArrayBuffer`s (`worker.postMessage({ embedding }, [embedding.buffer])`) for zero-copy vector transfers.

---

## 6. Model Caching Architecture

Transformers.js and WebLLM automatically cache model shards in the browser's **Cache API** (`transformers-cache`, `webllm/...`).

```js
async function clearAllModelCaches() {
  const keys = await caches.keys();
  await Promise.all(
    keys
      .filter((k) => k.startsWith('transformers-') || k.includes('webllm'))
      .map((k) => caches.delete(k))
  );
}
```

### Hardware Selection Caution (`maxBufferSize` ≠ Total VRAM)

WebGPU does **not** expose total GPU VRAM for fingerprinting/privacy reasons. `adapter.limits.maxBufferSize` is only the maximum size of a **single** GPU buffer (often capped at 256MB–4GB even on 16GB+ GPUs). Treat `maxBufferSize` + `navigator.deviceMemory` + `adapter.features.has('shader-f16')` as a coarse heuristic and always let users override the model tier or fall back cleanly on `OutOfMemoryError`.

---

## 7. RAG Pipeline with IDB

```js
import { pipeline } from '@huggingface/transformers';
import { CreateMLCEngine } from '@mlc-ai/web-llm';
import { openDB } from 'idb';

class BrowserRAG {
  async init({
    embeddingModel = 'onnx-community/embeddinggemma-300m-ONNX',
    llmModel = 'Qwen3-4B-q4f16_1-MLC',
  } = {}) {
    this.db = await openDB('rag-knowledge', 1, {
      upgrade(db) {
        const s = db.createObjectStore('chunks', { keyPath: 'id', autoIncrement: true });
        s.createIndex('by-collection', 'collection');
      },
    });

    this.embedder = await pipeline('feature-extraction', embeddingModel, {
      device: 'webgpu',
      dtype: 'q4',
    });

    this.llm = await CreateMLCEngine(llmModel, {
      initProgressCallback: (r) => console.log(`LLM: ${Math.round(r.progress * 100)}%`),
    });
  }

  async ingest(text, source, collection = 'default') {
    const words = text.split(/\s+/);
    for (let i = 0; i < words.length; i += 448) {
      const chunk = words.slice(i, i + 512).join(' ');
      const emb = await this.embedder(chunk, { pooling: 'mean', normalize: true });
      // IndexedDB natively stores Float32Array via Structured Clone
      await this.db.add('chunks', {
        text: chunk,
        source,
        collection,
        embedding: new Float32Array(emb.data),
        createdAt: Date.now(),
      });
    }
  }

  async retrieve(query, collection = 'default', topK = 5) {
    const qOut = await this.embedder(query, { pooling: 'mean', normalize: true });
    const qVec = qOut.data;
    const all = await this.db.getAllFromIndex('chunks', 'by-collection', collection);

    const cosine = (a, b) => {
      let dot = 0, na = 0, nb = 0;
      for (let i = 0; i < a.length; i++) { dot += a[i] * b[i]; na += a[i] ** 2; nb += b[i] ** 2; }
      return dot / (Math.sqrt(na) * Math.sqrt(nb) + 1e-10);
    };

    return all
      .map((c) => ({ ...c, score: cosine(qVec, c.embedding) }))
      .sort((a, b) => b.score - a.score)
      .slice(0, topK);
  }
}
```

---

## 8. ONNX Conversion, Quantization & Upload (`hf` CLI)

```bash
# Install exporter & ONNX Runtime quantization tools
uv pip install "optimum[exporters,onnxruntime]" onnxruntime-genai transformers huggingface_hub

# 1. Export model to ONNX (FP16 for GPU/WebGPU)
optimum-cli export onnx \
  --model Qwen/Qwen3-4B \
  --task text-generation-with-past \
  --dtype fp16 \
  ./qwen3-4b-onnx/

# 2. Quantize MatMul weights to 4-bit (q4f16) for WebGPU using ONNX Runtime MatMulNBits
python3 -m onnxruntime.quantization.matmul_nbits_quantizer \
  --input_model ./qwen3-4b-onnx/model.onnx \
  --output_model ./qwen3-4b-onnx/model_q4f16.onnx \
  --bits 4 \
  --block_size 32

# 3. Upload to HuggingFace Hub with the modern `hf` CLI (replaces deprecated `huggingface-cli`)
hf auth login
hf upload your-username/Qwen3-4B-ONNX ./qwen3-4b-onnx/
```

### Loading Self-Hosted ONNX Models

```js
import { AutoTokenizer, AutoModelForCausalLM, env } from '@huggingface/transformers';

env.allowRemoteModels = false;
env.allowLocalModels = true;
env.localModelPath = '/models/'; // Static path served by your app

const tokenizer = await AutoTokenizer.from_pretrained('qwen3-4b-custom');
const model = await AutoModelForCausalLM.from_pretrained('qwen3-4b-custom', {
  device: 'webgpu',
  dtype: 'q4f16',
});
```

---

## 9. Performance Tips

- Offload loading and inference to a **Web Worker**.
- Reuse the loaded pipeline/engine across turns (compiling WebGPU shaders takes seconds on first load).
- Stream tokens immediately to reduce perceived latency.
- Prefer `q4f16` over `q4` on WebGPU when `adapter.features.has('shader-f16')` is true.
- Inspect speed via `await engine.runtimeStatsText()` in WebLLM.

---

## 10. Multimodal Models

### Audio Transcription (Whisper WebGPU)

```js
import { pipeline } from '@huggingface/transformers';

const transcriber = await pipeline(
  'automatic-speech-recognition',
  'onnx-community/whisper-large-v3-turbo',
  {
    device: 'webgpu',
    dtype: { encoder_model: 'fp16', decoder_model_merged: 'q4' },
  }
);

const result = await transcriber(audioFile, {
  language: 'en',
  task: 'transcribe',
  chunk_length_s: 30,
  stride_length_s: 5,
  return_timestamps: 'word',
});
console.log(result.text);
```
