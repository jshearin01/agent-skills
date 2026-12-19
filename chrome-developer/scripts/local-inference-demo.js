/**
 * local-inference-demo.js
 *
 * Demonstrates multi-backend ML inference with graceful degradation:
 *   1. Chrome Built-in AI (Gemini Nano) — free, private, zero-bundle
 *   2. Transformers.js (v3/v4) with WebGPU/WASM — local ONNX models
 *   3. ONNX Runtime Web — production custom ONNX models
 *   4. WebLLM — larger MLC-compiled LLMs on WebGPU
 *   5. Backend API proxy fallback (never embed provider API keys in client JS)
 *
 * Dependencies (install as needed):
 *   npm install @huggingface/transformers onnxruntime-web @mlc-ai/web-llm
 */

// ─────────────────────────────────────────────────────────
// BACKEND DETECTOR
// ─────────────────────────────────────────────────────────

export class BackendDetector {
  static async getAvailableBackends() {
    const backends = [];

    // 1. Chrome Built-in AI (Prompt API — Chrome 148+ stable on web & extensions)
    if ('LanguageModel' in globalThis) {
      const status = await LanguageModel.availability().catch(() => 'unavailable');
      backends.push({
        name: 'chrome-builtin-ai',
        available: status === 'available',
        downloadable: status === 'downloadable',
        label: `Chrome Built-in AI (Gemini Nano) — ${status}`,
        cost: 'free',
        privacy: 'on-device',
        latency: 'low',
      });
    }

    // 2. WebGPU (for Transformers.js / ONNX Runtime Web / WebLLM)
    const webgpuAvailable = !!(navigator.gpu && (await navigator.gpu.requestAdapter()));
    backends.push({
      name: 'webgpu',
      available: webgpuAvailable,
      label: `WebGPU — ${webgpuAvailable ? 'available' : 'unavailable'}`,
      cost: 'free',
      privacy: 'on-device',
      latency: 'medium',
    });

    // 3. WebAssembly (CPU fallback)
    backends.push({
      name: 'wasm',
      available: typeof WebAssembly !== 'undefined',
      label: 'WebAssembly (CPU) — available',
      cost: 'free',
      privacy: 'on-device',
      latency: 'high',
    });

    // 4. WebNN
    if ('ml' in navigator) {
      const ctx = await navigator.ml.createContext({ deviceType: 'gpu' }).catch(() => null);
      backends.push({
        name: 'webnn',
        available: !!ctx,
        label: `WebNN — ${ctx ? 'available' : 'unavailable'}`,
        cost: 'free',
        privacy: 'on-device',
        latency: 'low',
      });
    }

    return backends;
  }

  static async report() {
    const backends = await this.getAvailableBackends();
    console.table(
      backends.map((b) => ({
        backend: b.name,
        available: b.available ? '✅' : '❌',
        privacy: b.privacy,
        latency: b.latency,
      }))
    );
    return backends;
  }
}

// ─────────────────────────────────────────────────────────
// CHROME BUILT-IN AI BACKEND
// ─────────────────────────────────────────────────────────

class ChromeBuiltinAIBackend {
  name = 'chrome-builtin-ai';
  session = null;

  async init(task, systemPrompt, onDownloadProgress = null) {
    if (!('LanguageModel' in globalThis)) throw new Error('Built-in AI not available');

    const status = await LanguageModel.availability();
    if (status === 'unavailable') throw new Error('Gemini Nano not supported on this device');

    if (status === 'downloadable' && typeof navigator !== 'undefined' && !navigator.userActivation?.isActive) {
      throw new Error('Model download requires user activation (call from a click/gesture handler)');
    }

    // Use `initialPrompts` (legacy `systemPrompt` option was removed)
    this.session = await LanguageModel.create({
      initialPrompts: [
        { role: 'system', content: systemPrompt || this._getSystemPrompt(task) },
      ],
      monitor(m) {
        m.addEventListener('downloadprogress', (e) => {
          // e.loaded is normalized to 0..1
          const pct = Math.round(e.loaded * 100);
          onDownloadProgress?.(pct);
          console.log(`[chrome-ai] Download: ${pct}%`);
        });
      },
    });

    const remaining = this.session.inputQuota - this.session.inputUsage;
    console.log(`[chrome-ai] Ready. Input quota remaining: ${remaining} / ${this.session.inputQuota}`);
  }

  _getSystemPrompt(task) {
    const prompts = {
      summarization: 'Summarize the following text concisely in 2-3 sentences.',
      classification: 'Classify the following text. Respond with only the category name.',
      extraction: 'Extract key information from the following text as a JSON object.',
      qa: 'Answer the following question based on the provided context.',
      translation: 'Translate the following text accurately.',
      default: 'Process the following text and provide a helpful response.',
    };
    return prompts[task] || prompts.default;
  }

  async run(input, options = {}) {
    if (!this.session) throw new Error('Not initialized');

    const { stream = false, signal, responseConstraint } = options;

    // Measure input usage against remaining inputQuota
    const remaining = this.session.inputQuota - this.session.inputUsage;
    const promptUsage = await this.session.measureInputUsage(input);
    if (promptUsage > remaining && remaining > 0) {
      const ratio = (remaining / promptUsage) * 0.9;
      input = input.slice(0, Math.floor(input.length * ratio));
      console.warn('[chrome-ai] Input truncated to fit inputQuota');
    }

    const promptOpts = {};
    if (signal) promptOpts.signal = signal;
    if (responseConstraint) promptOpts.responseConstraint = responseConstraint;

    if (stream) {
      return this.session.promptStreaming(input, promptOpts);
    }
    return this.session.prompt(input, promptOpts);
  }

  async summarize(text) {
    if (!('Summarizer' in globalThis)) throw new Error('Summarizer API unavailable');
    const summarizer = await Summarizer.create({ type: 'tldr', length: 'short' });
    try {
      return await summarizer.summarize(text);
    } finally {
      summarizer.destroy();
    }
  }

  destroy() {
    this.session?.destroy();
    this.session = null;
  }
}

// ─────────────────────────────────────────────────────────
// TRANSFORMERS.JS BACKEND
// ─────────────────────────────────────────────────────────

class TransformersJSBackend {
  name = 'transformers-js';
  pipeline = null;

  static MODELS = {
    summarization: 'Xenova/distilbart-cnn-6-6',
    classification: 'Xenova/distilbert-base-uncased-finetuned-sst-2-english',
    ner: 'Xenova/bert-base-NER',
    qa: 'Xenova/distilbert-base-uncased-distilled-squad',
    translation_en_fr: 'Xenova/opus-mt-en-fr',
    'feature-extraction': 'onnx-community/embeddinggemma-300m-ONNX',
    'text-generation': 'onnx-community/Qwen3-0.6B-ONNX',
    zero_shot: 'Xenova/nli-deberta-v3-small',
  };

  async init(task, modelOverride = null, progressCallback = null) {
    const { pipeline, env } = await import('@huggingface/transformers');
    env.allowRemoteModels = true;
    env.useBrowserCache = true;

    const pipelineTask = task === 'chat' ? 'text-generation' : task;
    const model =
      modelOverride ||
      TransformersJSBackend.MODELS[pipelineTask] ||
      TransformersJSBackend.MODELS['feature-extraction'];

    const device = await this._selectDevice();
    console.log(`[transformers-js] Loading ${model} on ${device}...`);

    this.pipeline = await pipeline(pipelineTask, model, {
      device,
      dtype: device === 'webgpu' ? 'q4f16' : 'q8',
      progress_callback:
        progressCallback ||
        ((p) => {
          if (p.status === 'progress') {
            console.log(`[transformers-js] ${p.file}: ${Math.round(p.progress)}%`);
          }
        }),
    });

    console.log(`[transformers-js] Model loaded on ${device}`);
  }

  async _selectDevice() {
    if (navigator.gpu && (await navigator.gpu.requestAdapter())) return 'webgpu';
    return 'wasm';
  }

  async run(input, options = {}) {
    if (!this.pipeline) throw new Error('Not initialized');
    return this.pipeline(input, options);
  }
}

// ─────────────────────────────────────────────────────────
// ONNX RUNTIME WEB BACKEND
// ─────────────────────────────────────────────────────────

class ONNXBackend {
  name = 'onnx-runtime-web';
  session = null;

  async init(modelUrl, options = {}) {
    const ort = await import('onnxruntime-web');
    ort.env.wasm.wasmPaths =
      options.wasmPaths || 'https://cdn.jsdelivr.net/npm/onnxruntime-web@latest/dist/';
    ort.env.wasm.numThreads = navigator.hardwareConcurrency || 4;

    this.session = await ort.InferenceSession.create(modelUrl, {
      executionProviders: ['webgpu', 'wasm'],
      graphOptimizationLevel: 'all',
      ...options.sessionOptions,
    });

    console.log('[onnx] Session created. Inputs:', this.session.inputNames);
  }

  async run(feeds) {
    if (!this.session) throw new Error('Not initialized');
    return this.session.run(feeds);
  }

  async runClassification(inputData, shape) {
    const ort = await import('onnxruntime-web');
    const tensor = new ort.Tensor('float32', inputData, shape);
    const feeds = { [this.session.inputNames[0]]: tensor };
    const output = await this.session.run(feeds);
    return output[this.session.outputNames[0]].data;
  }
}

// ─────────────────────────────────────────────────────────
// WEBLLM BACKEND (Full LLM Chat on WebGPU)
// ─────────────────────────────────────────────────────────

class WebLLMBackend {
  name = 'web-llm';
  engine = null;

  static MODELS = {
    small: 'SmolLM2-1.7B-Instruct-q4f16_1-MLC',
    medium: 'Qwen3-4B-q4f16_1-MLC',
    large: 'Qwen3-8B-q4f16_1-MLC',
    phi: 'Phi-4-mini-instruct-q4f16_1-MLC',
    gemma: 'gemma-3-4b-it-q4f16_1-MLC',
    coder: 'Qwen2.5-Coder-7B-Instruct-q4f16_1-MLC',
  };

  async init(modelSize = 'medium', onProgress = null) {
    const { MLCEngine } = await import('@mlc-ai/web-llm');
    this.engine = new MLCEngine();
    if (onProgress) {
      this.engine.setInitProgressCallback((report) => onProgress(report));
    }

    const model = WebLLMBackend.MODELS[modelSize] || modelSize;
    console.log(`[webllm] Loading ${model}...`);
    await this.engine.reload(model);
    console.log('[webllm] Model ready');
  }

  async chat(messages, options = {}) {
    if (!this.engine) throw new Error('Not initialized');
    const { stream = false, temperature = 0.7, maxTokens = 1024 } = options;

    const completion = await this.engine.chat.completions.create({
      messages,
      stream,
      temperature,
      max_tokens: maxTokens,
    });

    if (stream) return completion;
    return completion.choices[0]?.message?.content;
  }

  async simplePrompt(userMessage, systemMessage = 'You are a helpful assistant.') {
    return this.chat([
      { role: 'system', content: systemMessage },
      { role: 'user', content: userMessage },
    ]);
  }
}

// ─────────────────────────────────────────────────────────
// UNIFIED INFERENCE API (with degradation chain)
// ─────────────────────────────────────────────────────────

export class LocalInference {
  /**
   * @param {object} options
   * @param {string} [options.task='chat'] - 'summarization' | 'classification' | 'chat' | 'feature-extraction'
   * @param {string} [options.systemPrompt] - System instructions for Built-in AI
   * @param {string} [options.proxyEndpoint] - Your own backend proxy URL (never put provider API keys in client JS)
   */
  constructor(options = {}) {
    this.task = options.task || 'chat';
    this.systemPrompt = options.systemPrompt;
    this.proxyEndpoint = options.proxyEndpoint || null;
    this.activeBackend = null;
    this.backendName = null;
  }

  async init(onProgress = null) {
    const errors = [];

    const chain = [
      () => this._tryBuiltinAI(onProgress),
      () => this._tryTransformersJS(onProgress),
    ];

    for (const tryBackend of chain) {
      try {
        await tryBackend();
        return;
      } catch (e) {
        errors.push(e.message);
        console.warn(`[inference] Backend failed: ${e.message}`);
      }
    }

    if (this.proxyEndpoint) {
      console.log('[inference] Using backend proxy fallback');
      this.backendName = 'backend-proxy';
      return;
    }

    throw new Error(`All local backends failed and no proxyEndpoint configured:\n${errors.join('\n')}`);
  }

  async _tryBuiltinAI(onProgress) {
    if (!('LanguageModel' in globalThis)) throw new Error('Built-in AI API not present');
    const backend = new ChromeBuiltinAIBackend();
    await backend.init(this.task, this.systemPrompt, onProgress);
    this.activeBackend = backend;
    this.backendName = 'chrome-builtin-ai';
    console.log('[inference] Using Chrome Built-in AI (Gemini Nano)');
  }

  async _tryTransformersJS(onProgress) {
    const backend = new TransformersJSBackend();
    await backend.init(this.task, null, onProgress);
    this.activeBackend = backend;
    this.backendName = 'transformers-js';
    console.log('[inference] Using Transformers.js');
  }

  async run(input, options = {}) {
    if (this.backendName === 'backend-proxy') {
      return this._runBackendProxy(input);
    }
    if (!this.activeBackend) throw new Error('Not initialized. Call init() first.');
    return this.activeBackend.run(input, options);
  }

  async runStream(input) {
    if (this.backendName === 'chrome-builtin-ai') {
      return this.activeBackend.run(input, { stream: true });
    }
    const result = await this.run(input);
    return (async function* () {
      yield result;
    })();
  }

  async _runBackendProxy(input) {
    if (!this.proxyEndpoint) throw new Error('proxyEndpoint not configured');
    const response = await fetch(this.proxyEndpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ input, task: this.task, systemPrompt: this.systemPrompt }),
    });
    if (!response.ok) throw new Error(`Backend proxy error: ${response.status}`);
    const data = await response.json();
    return data.output || data.result || data.text;
  }

  get backend() {
    return this.backendName;
  }

  destroy() {
    this.activeBackend?.destroy?.();
    this.activeBackend = null;
  }
}

export { ChromeBuiltinAIBackend, TransformersJSBackend, ONNXBackend, WebLLMBackend };

if (typeof window !== 'undefined') {
  window.demoInference = async () => {
    await BackendDetector.report();
    const ai = new LocalInference({
      task: 'summarization',
      systemPrompt: 'Summarize the following text in 1-2 sentences.',
    });
    await ai.init();
    const result = await ai.run(
      'WebGPU brings modern GPU compute shaders to the browser, enabling fast local AI inference and graphics.'
    );
    console.log(`Result (${ai.backend}):`, result);
    ai.destroy();
    return result;
  };
}
