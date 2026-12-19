# WebGPU, WebNN & WebAssembly 3.0 — Deep Reference

## Table of Contents
1. [WebGPU: Render Pipeline & Render Bundles](#1-webgpu-render-pipeline--render-bundles)
2. [WGSL Language Reference](#2-wgsl-language-reference)
3. [WebGPU for ML Workloads](#3-webgpu-for-ml-workloads)
4. [WebGPU Compatibility & Feature Detection](#4-webgpu-compatibility--feature-detection)
5. [WebNN: Complete API Reference (`MLTensor`)](#5-webnn-complete-api-reference-mltensor)
6. [WebAssembly 3.0 Features](#6-webassembly-30-features)
7. [Toolchain Recipes (Rust, Emscripten, Vite)](#7-toolchain-recipes-rust-emscripten-vite)
8. [WASM ↔ WebGPU Interop](#8-wasm--webgpu-interop)
9. [Performance Patterns](#9-performance-patterns)

---

## 1. WebGPU: Render Pipeline & Render Bundles

### Full Render Pipeline Example (Triangle)

```js
const adapter = await navigator.gpu.requestAdapter({
  powerPreference: 'high-performance',
});
if (!adapter) throw new Error('WebGPU not supported');

const device = await adapter.requestDevice();

const canvas = document.querySelector('canvas');
const context = canvas.getContext('webgpu');
const format = navigator.gpu.getPreferredCanvasFormat();
context.configure({ device, format, alphaMode: 'premultiplied' });

const shaderCode = /* wgsl */ `
@vertex
fn vs_main(@builtin(vertex_index) vi: u32) -> @builtin(position) vec4f {
  var pos = array<vec2f, 3>(
    vec2f(0.0, 0.5),
    vec2f(-0.5, -0.5),
    vec2f(0.5, -0.5)
  );
  return vec4f(pos[vi], 0.0, 1.0);
}

@fragment
fn fs_main() -> @location(0) vec4f {
  return vec4f(1.0, 0.0, 0.0, 1.0);
}
`;

const shaderModule = device.createShaderModule({ code: shaderCode });

const pipeline = device.createRenderPipeline({
  layout: 'auto',
  vertex: { module: shaderModule, entryPoint: 'vs_main' },
  fragment: {
    module: shaderModule,
    entryPoint: 'fs_main',
    targets: [{ format }],
  },
  primitive: { topology: 'triangle-list' },
});

function frame() {
  const encoder = device.createCommandEncoder();
  const pass = encoder.beginRenderPass({
    colorAttachments: [{
      view: context.getCurrentTexture().createView(),
      clearValue: { r: 0, g: 0, b: 0, a: 1 },
      loadOp: 'clear',
      storeOp: 'store',
    }],
  });
  pass.setPipeline(pipeline);
  pass.draw(3);
  pass.end();
  device.queue.submit([encoder.finish()]);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
```

### Render Bundles (Pre-Recorded Draw Calls)

> **API note:** Create bundles with `device.createRenderBundleEncoder(...)` and call `.finish()` — there is no `device.createRenderBundle()` method.

```js
const bundleEncoder = device.createRenderBundleEncoder({
  colorFormats: [format],
});
bundleEncoder.setPipeline(pipeline);
bundleEncoder.setVertexBuffer(0, vertexBuffer);
bundleEncoder.draw(vertexCount);
const bundle = bundleEncoder.finish();

// Replay inside a render pass
renderPass.executeBundles([bundle]);
```

---

## 2. WGSL Language Reference

### Types & Address Spaces

```wgsl
// Scalar & vector types
var a: bool = true;
var b: i32 = -42;
var c: u32 = 42u;
var d: f32 = 3.14;
var e: f16 = 1.0h;  // requires `enable f16;` + 'shader-f16' device feature

var v2: vec2f = vec2f(1.0, 2.0);
var v4: vec4f = vec4f(0.0, 0.0, 0.0, 1.0);
var m4: mat4x4f;

// Address spaces
@group(0) @binding(0) var<uniform> ubo: MyUniforms;
@group(0) @binding(1) var<storage, read> input: array<f32>;
@group(0) @binding(2) var<storage, read_write> output: array<f32>;
var<workgroup> shared_data: array<f32, 256>;
```

### Parallel Workgroup Reduction

```wgsl
@group(0) @binding(0) var<storage, read> input: array<f32>;
@group(0) @binding(1) var<storage, read_write> output: array<f32>;

var<workgroup> partial: array<f32, 256>;

@compute @workgroup_size(256)
fn reduce(@builtin(global_invocation_id) gid: vec3u,
          @builtin(local_invocation_id) lid: vec3u,
          @builtin(workgroup_id) wgid: vec3u) {
  let i = gid.x;
  partial[lid.x] = select(0.0, input[i], i < arrayLength(&input));
  workgroupBarrier();

  var stride = 128u;
  while (stride > 0u) {
    if (lid.x < stride) {
      partial[lid.x] += partial[lid.x + stride];
    }
    workgroupBarrier();
    stride >>= 1u;
  }

  if (lid.x == 0u) {
    output[wgid.x] = partial[0];
  }
}
```

---

## 3. WebGPU for ML Workloads

### Matrix Multiplication (WGSL)

```wgsl
struct Dims { M: u32, N: u32, K: u32 }

@group(0) @binding(0) var<storage, read> matA: array<f32>;
@group(0) @binding(1) var<storage, read> matB: array<f32>;
@group(0) @binding(2) var<storage, read_write> matC: array<f32>;
@group(0) @binding(3) var<uniform> dims: Dims;

@compute @workgroup_size(16, 16)
fn matmul(@builtin(global_invocation_id) gid: vec3u) {
  let row = gid.y;
  let col = gid.x;
  if (row >= dims.M || col >= dims.N) { return; }

  var sum = 0.0f;
  for (var k = 0u; k < dims.K; k++) {
    sum += matA[row * dims.K + k] * matB[k * dims.N + col];
  }
  matC[row * dims.N + col] = sum;
}
```

### ONNX Runtime Web

```js
import * as ort from 'onnxruntime-web';

// Point to matching bundled or CDN dist/ assets for your installed onnxruntime-web version
ort.env.wasm.wasmPaths = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@latest/dist/';
ort.env.wasm.numThreads = navigator.hardwareConcurrency || 4;

async function runModel(modelUrl, inputData) {
  const session = await ort.InferenceSession.create(modelUrl, {
    executionProviders: ['webgpu', 'wasm'],
    graphOptimizationLevel: 'all',
  });

  const feeds = {
    [session.inputNames[0]]: new ort.Tensor('float32', inputData, [1, 3, 224, 224]),
  };
  const results = await session.run(feeds);
  return results[session.outputNames[0]].data;
}
```

### Transformers.js (v3 / v4) & WebLLM

> **Note:** **Transformers.js v4** (released Feb 2026) introduces a C++-rewritten WebGPU runtime with major speedups across browser and server/edge runtimes while preserving the familiar `pipeline` API from v3.

```js
// Transformers.js (WebGPU embeddings)
import { pipeline, env } from '@huggingface/transformers';

env.allowRemoteModels = true;
env.useBrowserCache = true;

const extractor = await pipeline(
  'feature-extraction',
  'onnx-community/Qwen3-Embedding-0.6B-ONNX',
  { device: 'webgpu', dtype: 'q4f16' }
);
const output = await extractor('WebGPU compute shaders', { pooling: 'last_token', normalize: true });
const embedding = output.data;
```

```js
// WebLLM (browser streaming — no Node-only APIs)
import { CreateMLCEngine } from '@mlc-ai/web-llm';

const engine = await CreateMLCEngine('Qwen3-4B-q4f16_1-MLC', {
  initProgressCallback: (report) => console.log(report.text),
});

const chunks = await engine.chat.completions.create({
  messages: [
    { role: 'system', content: 'You are a helpful assistant.' },
    { role: 'user', content: 'Explain WebGPU in 2 sentences.' },
  ],
  stream: true,
  temperature: 0.7,
});

let fullText = '';
for await (const chunk of chunks) {
  const delta = chunk.choices[0]?.delta?.content || '';
  fullText += delta;
  outputEl.textContent = fullText;
}
```

---

## 4. WebGPU Compatibility & Feature Detection

> **Breaking API change:** `adapter.requestAdapterInfo()` was removed in Chrome 127+. Read the synchronous **`adapter.info`** property instead.

```js
async function getWebGPUCapabilities() {
  if (!navigator.gpu) return { supported: false, reason: 'navigator.gpu unavailable' };

  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) return { supported: false, reason: 'No adapter found' };

  // Synchronous property (adapter.requestAdapterInfo() was removed)
  const info = adapter.info;
  const features = [...adapter.features];
  const limits = adapter.limits;

  return {
    supported: true,
    vendor: info.vendor,
    architecture: info.architecture,
    device: info.device,
    description: info.description,
    features,
    // NOTE: maxBufferSize is a per-buffer allocation cap (not total GPU VRAM)
    maxBufferSize: limits.maxBufferSize,
    maxComputeWorkgroupSizeX: limits.maxComputeWorkgroupSizeX,
    maxStorageBufferBindingSize: limits.maxStorageBufferBindingSize,
    hasFloat16: features.includes('shader-f16'),
    hasSubgroups: features.includes('subgroups'),
    hasTimestampQuery: features.includes('timestamp-query'),
  };
}

// Compatibility mode for older OpenGL ES 3.1 / D3D11 GPUs
const compatAdapter = await navigator.gpu.requestAdapter({
  featureLevel: 'compatibility',
});
```

### Required HTTP Headers for `SharedArrayBuffer` / Wasm Threads

```http
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Embedder-Policy: require-corp
```

---

## 5. WebNN: Complete API Reference (`MLTensor`)

> **Breaking API changes:** The legacy `dimensions` descriptor field and `context.compute()` method were removed from the W3C WebNN spec and Chromium. Use **`shape`** in operand descriptors and the **`MLTensor`** lifecycle: `context.createTensor()` → `context.writeTensor()` → `context.dispatch()` → `context.readTensor()`.

### Context, Graph Build & `MLTensor` Execution

```js
if (!('ml' in navigator)) {
  throw new Error('WebNN not supported — fall back to WebGPU/Wasm');
}

// deviceType: 'cpu' | 'gpu' | 'npu'
const context = await navigator.ml.createContext({
  deviceType: 'gpu',
  powerPreference: 'high-performance',
});
const builder = new MLGraphBuilder(context);

// Use `shape` (NOT legacy `dimensions`)
const input = builder.input('input', { dataType: 'float32', shape: [1, 784] });
const weights = builder.constant(
  { dataType: 'float32', shape: [784, 128] },
  new Float32Array(784 * 128)
);
const bias = builder.constant(
  { dataType: 'float32', shape: [128] },
  new Float32Array(128)
);

const output = builder.relu(builder.add(builder.matmul(input, weights), bias));
const graph = await builder.build({ output });

// Allocate explicit MLTensors
const inputTensor = await context.createTensor({
  dataType: 'float32',
  shape: [1, 784],
  writable: true,
});
const outputTensor = await context.createTensor({
  dataType: 'float32',
  shape: [1, 128],
  readable: true,
});

// Upload → dispatch → read back
context.writeTensor(inputTensor, new Float32Array(784));
context.dispatch(graph, { input: inputTensor }, { output: outputTensor });
const resultBuffer = await context.readTensor(outputTensor);
const scores = new Float32Array(resultBuffer);

// Clean up GPU/NPU allocations
inputTensor.destroy();
outputTensor.destroy();
graph.destroy();
```

### Supported `MLGraphBuilder` Operations

```js
// Arithmetic & element-wise
builder.add(a, b); builder.sub(a, b); builder.mul(a, b); builder.div(a, b);
builder.pow(a, b); builder.abs(x); builder.neg(x); builder.sqrt(x); builder.exp(x); builder.log(x);

// Matrix & convolution
builder.matmul(a, b);
builder.gemm(a, b, options);
builder.conv2d(input, filter, options);
builder.convTranspose2d(input, filter, options);

// Quantization (for INT8 / UINT8 / INT4 NPU execution)
builder.quantizeLinear(input, scale, zeroPoint);
builder.dequantizeLinear(input, scale, zeroPoint);

// Pooling (Note: there is NO `globalAveragePool`; omit windowDimensions in averagePool2d for global pooling)
builder.averagePool2d(input, options); // global average pool when windowDimensions omitted
builder.maxPool2d(input, options);
builder.l2Pool2d(input, options);

// Normalization & activation
builder.batchNormalization(input, mean, variance, options);
builder.instanceNormalization(input, options);
builder.layerNormalization(input, options);
builder.relu(x); builder.gelu(x); builder.sigmoid(x); builder.tanh(x); builder.softmax(x, axis);

// Tensor manipulation
builder.reshape(x, newShape); builder.transpose(x, options);
builder.concat(inputs, axis); builder.split(x, splits, options);
builder.pad(x, beginningPadding, endingPadding, options);
builder.slice(x, starts, sizes); builder.gather(input, indices, options);
builder.cast(x, dataType); builder.clamp(x, options);
builder.argMax(x, axis, options); builder.argMin(x, axis, options);
```

### MobileNet-Style Conv Block (`shape` Descriptor)

```js
async function buildMobileNetBlock(builder, w, mean, variance, gamma, beta) {
  const input = builder.input('input', { dataType: 'float32', shape: [1, 224, 224, 3] });

  const conv = builder.conv2d(input, builder.constant(w.desc, w.data), {
    padding: [1, 1, 1, 1],
    strides: [2, 2],
    inputLayout: 'nhwc',
    filterLayout: 'ohwi',
  });
  const bn = builder.batchNormalization(
    conv,
    builder.constant(mean.desc, mean.data),
    builder.constant(variance.desc, variance.data),
    {
      scale: builder.constant(gamma.desc, gamma.data),
      bias: builder.constant(beta.desc, beta.data),
    }
  );
  const pooled = builder.averagePool2d(builder.relu(bn), { layout: 'nhwc' }); // global average pool
  return builder.build({ output: pooled });
}
```

---

## 6. WebAssembly 3.0 Features

### Feature Detection (`wasm-feature-detect` Named Imports)

```js
// Use named imports (`exceptions`, NOT `exceptionHandling`)
import {
  simd,
  relaxedSimd,
  threads,
  gc,
  memory64,
  tailCall,
  exceptions,
  multiMemory,
} from 'wasm-feature-detect';

const features = {
  simd: await simd(),
  relaxedSimd: await relaxedSimd(),
  threads: await threads(),
  gc: await gc(),
  memory64: await memory64(),
  tailCall: await tailCall(),
  exceptions: await exceptions(),
  multiMemory: await multiMemory(),
};
console.log('Wasm 3.0 support:', features);
```

### Streaming Instantiation & Memory64

```js
async function loadWasm(url, imports = {}) {
  try {
    const { instance } = await WebAssembly.instantiateStreaming(fetch(url), imports);
    return instance.exports;
  } catch {
    const bytes = await fetch(url).then((r) => r.arrayBuffer());
    const { instance } = await WebAssembly.instantiate(bytes, imports);
    return instance.exports;
  }
}

// Memory64 (Wasm 3.0 — >4GB address space)
const memory64 = new WebAssembly.Memory({
  initial: 256n,
  maximum: 65536n,
  index: 'i64',
});
```

---

## 7. Toolchain Recipes (Rust, Emscripten, Vite)

### Rust → WebAssembly (Replacing Archived `wasm-pack`)

> **Toolchain note:** `wasm-pack` was officially archived. Use standard `cargo build --target wasm32-unknown-unknown` + **`wasm-bindgen-cli`** (for libraries) or **`trunk`** (for Rust web apps).

```bash
# One-time setup
rustup target add wasm32-unknown-unknown
cargo install wasm-bindgen-cli

# Compile & generate ES module bindings for browsers
cargo build --target wasm32-unknown-unknown --release
wasm-bindgen target/wasm32-unknown-unknown/release/my_crate.wasm \
  --out-dir pkg \
  --target web

# Optional: optimize binary size & enable SIMD with Binaryen wasm-opt
wasm-opt -O3 --enable-simd pkg/my_crate_bg.wasm -o pkg/my_crate_bg.wasm

# Or for full Rust WASM web apps (auto-builds & serves with HMR):
cargo install trunk
trunk serve
```

### Emscripten (C/C++)

```bash
# Basic compile
emcc -O3 -s WASM=1 -s EXPORTED_FUNCTIONS='["_myFunc"]' \
     -s EXPORTED_RUNTIME_METHODS='["cwrap"]' \
     -o output.js input.c

# With WebGPU via Dawn port
emcc -O3 -s WASM=1 --use-port=emdawnwebgpu -s ASYNCIFY=1 -o app.html app.cpp

# With threads (modern `-pthread` flag replaces deprecated `-s USE_PTHREADS=1`; requires COOP/COEP)
emcc -O3 -pthread -s PTHREAD_POOL_SIZE=4 -o app.js app.cpp
```

### Vite + Wasm + COOP/COEP

```js
// vite.config.js
import { defineConfig } from 'vite';
import wasm from 'vite-plugin-wasm';

export default defineConfig({
  plugins: [wasm()],
  server: {
    headers: {
      'Cross-Origin-Opener-Policy': 'same-origin',
      'Cross-Origin-Embedder-Policy': 'require-corp',
    },
  },
});
```

---

## 8. WASM ↔ WebGPU Interop

### Rust + `wgpu` (Compiles to WebGPU via WASM)

```rust
use wgpu::util::DeviceExt;

pub async fn run_compute(data: &[f32]) -> Vec<f32> {
    let instance = wgpu::Instance::default();
    let adapter = instance.request_adapter(&Default::default()).await.unwrap();
    // Modern wgpu (v25+): request_device takes a single &DeviceDescriptor argument
    let (device, queue) = adapter.request_device(&Default::default()).await.unwrap();

    let _buffer = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
        label: Some("input-buffer"),
        contents: bytemuck::cast_slice(data),
        usage: wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_SRC,
    });
    let _ = queue;
    vec![]
}
```

---

## 9. Performance Patterns

- **Batch JS↔Wasm calls** — pass typed arrays instead of calling across the boundary per element.
- **Cache compiled `GPUComputePipeline`s** — shader compilation is expensive; create once and reuse.
- **Async GPU readback** — copy to a `MAP_READ | COPY_DST` staging buffer, `await readbackBuffer.mapAsync(GPUMapMode.READ)`, copy via `.slice()`, `unmap()`, and `destroy()`.
