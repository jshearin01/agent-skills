# Deep Learning & Transformers Guide

## Table of Contents
1. [Choosing: Classical ML vs Deep Learning](#choosing-classical-ml-vs-deep-learning)
2. [PyTorch Fundamentals & Production Training Loop](#pytorch-fundamentals--production-training-loop)
3. [Architecture Patterns](#architecture-patterns)
4. [Training Stability & Optimization](#training-stability--optimization)
5. [Mixed Precision, Attention & Memory Optimization](#mixed-precision-attention--memory-optimization)
6. [Transfer Learning with Hugging Face Transformers](#transfer-learning-with-hugging-face-transformers)
7. [Fine-Tuning & Post-Training: LoRA, QLoRA, DPO, GRPO/RLVR](#fine-tuning--post-training-lora-qlora-dpo-grporlvr)
8. [Computer Vision](#computer-vision)
9. [NLP, Embeddings & High-Throughput LLM Serving](#nlp-embeddings--high-throughput-llm-serving)
10. [Regularization Techniques](#regularization-techniques)
11. [Distributed Training (DDP & FSDP2)](#distributed-training-ddp--fsdp2)
12. [Deep Learning Debugging Checklist](#deep-learning-debugging-checklist)

---

## Choosing: Classical ML vs Deep Learning

**Use classical / tabular ML (LightGBM, CatBoost, XGBoost, TabPFN v2) when:**
- Tabular data with < 1M rows (for small tabular sets < 10k rows, **TabPFN v2** is an extraordinarily strong zero-tuning foundation-model baseline alongside GBDTs)
- Interpretability or low CPU inference latency is required
- Limited GPU resources or fast iteration is needed

**Use deep learning when:**
- Unstructured data: text, images, audio, video, code, multimodal inputs
- Massive tabular/behavioral event streams (> 1M rows) with deep sequence or embedding interactions
- Pre-trained foundation models can be adapted via fine-tuning or post-training

**Task → modern architecture mapping:**

| Task | Recommended Architectures |
|---|---|
| Tabular (structured) | LightGBM / CatBoost / XGBoost; **TabPFN v2** (<10k rows); MLP / FT-Transformer (large scale) |
| Image classification | ConvNeXt, EfficientNetV2, ViT / SigLIP 2 |
| Object detection | **RF-DETR**, **YOLO12+** (Ultralytics), RT-DETR |
| Text classification / NER | **ModernBERT** (8k context, FlashAttention), **DeBERTa-v3** |
| Sentence / retrieval embeddings | **Qwen3-Embedding**, **EmbeddingGemma**, BGE-M3 |
| Text generation / reasoning LLMs | **Qwen3**, **Llama 4**, **Gemma 3/4**, **Phi-4**, **DeepSeek-V3.1** |
| Time series | PatchTST, Chronos-2, TimesFM, Temporal Fusion Transformer |
| Multimodal (Vision + Text) | **Qwen3-VL**, **Gemma 3/4**, Llama 4 Scout/Maverick |

---

## PyTorch Fundamentals & Production Training Loop

### Device Management

```python
import torch

def get_device() -> torch.device:
    """Return the best available compute device (CUDA, Apple Silicon MPS, or CPU)."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")

device = get_device()
model = MyModel().to(device)
```

### Dataset & DataLoader Pattern

```python
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

class TabularDataset(Dataset):
    def __init__(self, X: np.ndarray, y: np.ndarray):
        self.X = torch.as_tensor(X, dtype=torch.float32)
        self.y = torch.as_tensor(y, dtype=torch.long)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]

# DataLoader best practices:
# - num_workers > 0: parallel data loading
# - pin_memory=True: faster host→GPU async transfers (CUDA only)
# - persistent_workers=True: avoid respawning workers each epoch (only when num_workers > 0)
use_cuda = device.type == "cuda"
train_loader = DataLoader(
    train_dataset,
    batch_size=256,
    shuffle=True,
    num_workers=4,
    pin_memory=use_cuda,
    persistent_workers=True,
    drop_last=True,  # Prevents 1-sample batches breaking BatchNorm
)

val_loader = DataLoader(
    val_dataset,
    batch_size=512,
    shuffle=False,   # NEVER shuffle validation
    num_workers=4,
    pin_memory=use_cuda,
    persistent_workers=True,
)
```

### Production Training Loop (`torch.amp` + Safe Checkpointing)

```python
import mlflow
import torch
import torch.nn as nn
from torch.amp import GradScaler, autocast

def get_amp_config(device: torch.device) -> tuple[bool, torch.dtype, bool]:
    """Return (use_amp, amp_dtype, use_scaler). GradScaler is ONLY for float16."""
    if device.type != "cuda":
        return False, torch.float32, False
    if torch.cuda.is_bf16_supported():
        # bfloat16 has the same exponent range as fp32 — no GradScaler needed!
        return True, torch.bfloat16, False
    return True, torch.float16, True


def train_epoch(model, loader, optimizer, criterion, scaler, device,
                amp_dtype=torch.bfloat16, grad_clip=1.0):
    """One training epoch with modern torch.amp mixed precision and gradient clipping."""
    model.train()
    use_amp = device.type == "cuda"
    total_loss, n_correct, n_total = 0.0, 0, 0

    for X, y in loader:
        X, y = X.to(device, non_blocking=True), y.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)

        with autocast("cuda", dtype=amp_dtype, enabled=use_amp):
            logits = model(X)
            loss = criterion(logits, y)

        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        scaler.step(optimizer)
        scaler.update()

        total_loss += loss.item() * len(y)
        n_correct += (logits.argmax(dim=1) == y).sum().item()
        n_total += len(y)

    return total_loss / n_total, n_correct / n_total


@torch.inference_mode()
def evaluate(model, loader, criterion, device, amp_dtype=torch.bfloat16):
    """Evaluation with autograd completely disabled."""
    model.eval()
    use_amp = device.type == "cuda"
    total_loss, n_correct, n_total = 0.0, 0, 0

    for X, y in loader:
        X, y = X.to(device, non_blocking=True), y.to(device, non_blocking=True)
        with autocast("cuda", dtype=amp_dtype, enabled=use_amp):
            logits = model(X)
            loss = criterion(logits, y)

        total_loss += loss.item() * len(y)
        n_correct += (logits.argmax(dim=1) == y).sum().item()
        n_total += len(y)

    return total_loss / n_total, n_correct / n_total


def train(model, train_loader, val_loader, optimizer, scheduler, criterion,
          n_epochs, device, patience=10, checkpoint_path="best_model.pt"):
    """Full training loop with torch.amp, early stopping, MLflow, and safe checkpointing."""
    _, amp_dtype, use_scaler = get_amp_config(device)
    scaler = GradScaler("cuda", enabled=use_scaler)
    best_val_loss, patience_counter = float("inf"), 0

    for epoch in range(1, n_epochs + 1):
        train_loss, train_acc = train_epoch(
            model, train_loader, optimizer, criterion, scaler, device, amp_dtype=amp_dtype
        )
        val_loss, val_acc = evaluate(model, val_loader, criterion, device, amp_dtype=amp_dtype)

        if isinstance(scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
            scheduler.step(val_loss)
        else:
            scheduler.step()

        current_lr = optimizer.param_groups[0]["lr"]
        mlflow.log_metrics({
            "train_loss": train_loss, "train_acc": train_acc,
            "val_loss": val_loss, "val_acc": val_acc,
            "lr": current_lr,
        }, step=epoch)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            patience_counter = 0
            # Save only tensors & primitive types so weights_only=True always works
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "val_loss": float(val_loss),
            }, checkpoint_path)
        else:
            patience_counter += 1
            if patience_counter >= patience:
                print(f"Early stopping at epoch {epoch}")
                break

    # Safe deserialization (required default in PyTorch 2.6+)
    # For standalone weight distribution, prefer safetensors.torch.save_file / load_file
    ckpt = torch.load(checkpoint_path, map_location=device, weights_only=True)
    model.load_state_dict(ckpt["model_state_dict"])
    return model
```

---

## Architecture Patterns

### MLP for Tabular Data

```python
class MLP(nn.Module):
    """Production MLP with BatchNorm, GELU, Dropout, and residual connections."""
    def __init__(self, input_dim, hidden_dims, output_dim, dropout=0.3):
        super().__init__()
        dims = [input_dim] + hidden_dims

        layers = []
        for in_d, out_d in zip(dims[:-1], dims[1:]):
            layers.extend([
                nn.Linear(in_d, out_d),
                nn.BatchNorm1d(out_d),
                nn.GELU(),
                nn.Dropout(dropout),
            ])

        self.network = nn.Sequential(*layers)
        self.head = nn.Linear(hidden_dims[-1], output_dim)
        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.kaiming_normal_(m.weight, nonlinearity="relu")
                nn.init.zeros_(m.bias)

    def forward(self, x):
        return self.head(self.network(x))
```

### CNN / Vision Backbone (Modern Pattern)

```python
import torchvision.models as models

def build_image_classifier(num_classes, backbone="resnet50", freeze_backbone=False):
    """Build an image classifier with a pre-trained ImageNet backbone."""
    model = getattr(models, backbone)(weights="IMAGENET1K_V2")

    if freeze_backbone:
        for param in model.parameters():
            param.requires_grad = False

    in_features = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, 512),
        nn.GELU(),
        nn.Dropout(0.2),
        nn.Linear(512, num_classes),
    )
    return model

# For strong accuracy/compute efficiency, prefer ConvNeXt or EfficientNetV2 (or timm backbones)
model = models.convnext_small(weights="IMAGENET1K_V1")
```

---

## Training Stability & Optimization

### Optimizer Selection

```python
# AdamW with decoupled weight decay is the standard default
optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=1e-3,
    weight_decay=0.01,
    fused=torch.cuda.is_available(),  # Fused CUDA kernel is faster on modern GPUs
)

# Differential learning rates for fine-tuning pre-trained backbones
optimizer = torch.optim.AdamW([
    {"params": model.backbone.parameters(), "lr": 1e-5},
    {"params": model.head.parameters(), "lr": 1e-3},
], weight_decay=0.01)
```

### Learning Rate Scheduling

```python
from torch.optim.lr_scheduler import (
    CosineAnnealingLR, LinearLR, OneCycleLR, ReduceLROnPlateau, SequentialLR
)

# Cosine annealing with linear warmup (default for transformers & LLMs)
warmup_scheduler = LinearLR(optimizer, start_factor=0.1, total_iters=10)
cosine_scheduler = CosineAnnealingLR(optimizer, T_max=n_epochs - 10, eta_min=1e-6)
scheduler = SequentialLR(optimizer, [warmup_scheduler, cosine_scheduler], milestones=[10])

# OneCycleLR (strong for CNNs and tabular MLPs)
scheduler = OneCycleLR(
    optimizer,
    max_lr=1e-3,
    steps_per_epoch=len(train_loader),
    epochs=n_epochs,
    pct_start=0.3,
)

# ReduceLROnPlateau (NOTE: verbose=True was removed in PyTorch 2.6+ — log scheduler.get_last_lr() instead)
scheduler = ReduceLROnPlateau(optimizer, mode="min", patience=5, factor=0.5)
```

### Loss Functions

```python
criterion = nn.CrossEntropyLoss()                        # Multiclass
criterion = nn.CrossEntropyLoss(weight=class_weights)    # Imbalanced multiclass
criterion = nn.CrossEntropyLoss(label_smoothing=0.1)     # Better calibration
criterion = nn.BCEWithLogitsLoss()                       # Binary (outputs raw logits; threshold at >= 0.0)
criterion = nn.HuberLoss(delta=1.0)                      # Outlier-robust regression
```

---

## Mixed Precision, Attention & Memory Optimization

```python
import torch
from torch.amp import GradScaler, autocast

# ── Mixed Precision (torch.amp) ───────────────────────────────────────────
# Always import from torch.amp (torch.cuda.amp is deprecated).
# bfloat16 is preferred on Ampere/Hopper/Blackwell GPUs (A100, H100, B200, RTX 30/40/50xx)
# and MUST NOT be paired with GradScaler (bf16 has fp32 dynamic range).
amp_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
scaler = GradScaler("cuda", enabled=(amp_dtype == torch.float16))

with autocast("cuda", dtype=amp_dtype):
    output = model(inputs)
    loss = criterion(output, target)

scaler.scale(loss).backward()
scaler.step(optimizer)
scaler.update()

# ── FP8 / FP4 Training & Quantization ─────────────────────────────────────
# On Hopper (H100/H200) and Blackwell (B200/RTX 50xx), FP8 (torchao / Transformer Engine)
# and NVFP4 / MXFP4 further cut memory bandwidth and boost throughput 1.5–2x for large LLMs.
# Example: torchao.float8.convert_to_float8_training(model)

# ── Efficient Attention: PyTorch SDPA & FlashAttention-3 / 4 ──────────────
# Default: PyTorch scaled_dot_product_attention (SDPA) automatically dispatches to
# FlashAttention / cuDNN / Memory-Efficient kernels with zero extra install:
#   AutoModelForCausalLM.from_pretrained(..., attn_implementation="sdpa")
# On Hopper (H100/H200) use FlashAttention-3; on Blackwell (B200) use FlashAttention-4
# (or flash_attention_2 on Ampere).

# ── Gradient Checkpointing & torch.compile ────────────────────────────────
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
model = torch.compile(model)  # 15–40% speedup on PyTorch 2.x

# ── Safe Weight Serialization (safetensors) ───────────────────────────────
from safetensors.torch import save_file, load_file
save_file(model.state_dict(), "model.safetensors")
state_dict = load_file("model.safetensors", device="cpu")
```

---

## Transfer Learning with Hugging Face Transformers

### Text Classification (`ModernBERT` — 8k Context, Fast & Accurate)

```python
import evaluate
import torch
from datasets import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

# ModernBERT replaces legacy BERT/DistilBERT with native 8,192-token context, RoPE, and GeGLU
model_name = "answerdotai/ModernBERT-base"  # Use ModernBERT-large or microsoft/deberta-v3-large for max accuracy
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=2)

def tokenize(batch):
    return tokenizer(batch["text"], truncation=True, max_length=512)

train_tok = Dataset.from_pandas(train_df).map(tokenize, batched=True)
val_tok = Dataset.from_pandas(val_df).map(tokenize, batched=True)

accuracy_metric = evaluate.load("accuracy")
f1_metric = evaluate.load("f1")

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = logits.argmax(axis=-1)
    return {
        "accuracy": accuracy_metric.compute(predictions=predictions, references=labels)["accuracy"],
        "f1": f1_metric.compute(predictions=predictions, references=labels, average="weighted")["f1"],
    }

use_bf16 = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
training_args = TrainingArguments(
    output_dir="./checkpoints",
    num_train_epochs=3,
    per_device_train_batch_size=32,
    per_device_eval_batch_size=64,
    learning_rate=3e-5,
    warmup_ratio=0.06,
    weight_decay=0.01,
    bf16=use_bf16,
    fp16=torch.cuda.is_available() and not use_bf16,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="f1",
    logging_steps=50,
    report_to="mlflow",
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_tok,
    eval_dataset=val_tok,
    processing_class=tokenizer,  # Dynamic padding per batch
    compute_metrics=compute_metrics,
)
trainer.train()
trainer.save_model("./final-model")  # Saves as safetensors by default
```

### Choosing the Right Pre-Trained Model

| Task | Recommended Models | Notes |
|---|---|---|
| Fast / long-context text classification | `answerdotai/ModernBERT-base` / `-large` | Native 8k context, FlashAttention/SDPA friendly |
| Maximum accuracy NLU | `microsoft/deberta-v3-large` | Still top-tier for short-text NLU |
| Embeddings / Retrieval | `Qwen/Qwen3-Embedding-0.6B` / `4B`, `google/embeddinggemma-300m` | Matryoshka dims, multilingual, high MTEB |
| General open-weight LLMs | `Qwen/Qwen3-8B` / `32B`, `meta-llama/Llama-4-Scout`, `google/gemma-3-12b-it`, `deepseek-ai/DeepSeek-V3.1` | Strong tool-use, coding, reasoning |
| On-device / edge LLMs | `Qwen/Qwen3-4B`, `microsoft/Phi-4-mini-instruct`, `google/gemma-3n-E4B-it` | High quality per GB of VRAM |
| Vision-language (VLM) | `Qwen/Qwen3-VL-8B-Instruct`, `google/gemma-3-12b-it` | Native image/document/video understanding |
| Object detection | `RF-DETR`, `YOLO12` / `YOLO26` | Real-time accuracy/latency frontier |

---

## Fine-Tuning & Post-Training: LoRA, QLoRA, DPO, GRPO/RLVR

### QLoRA SFT with TRL (`SFTTrainer` + `SFTConfig`) + Correct 4-Bit Merge

> **Critical bugs to avoid:**
> 1. In modern TRL, `dataset_text_field` and `max_length` (renamed from `max_seq_length`) belong inside `SFTConfig`, **not** `SFTTrainer.__init__`.
> 2. Never wrap a model with `get_peft_model()` AND also pass `peft_config=` to `SFTTrainer` (double-wrapping fails). Pass `peft_config=lora_config` directly to `SFTTrainer`.
> 3. Never call `merge_and_unload()` directly on a 4-bit quantized base model — always save the adapter, reload the base model in `bfloat16`/`float16` (unquantized), load the adapter via `PeftModel.from_pretrained`, and then merge.

```python
import torch
from datasets import load_dataset
from peft import LoraConfig, PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

model_id = "Qwen/Qwen3-8B"

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_use_double_quant=True,
)

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto",
    dtype=torch.bfloat16,
    attn_implementation="sdpa",  # Or "flash_attention_2" / FA-3 on Hopper+
)
tokenizer = AutoTokenizer.from_pretrained(model_id)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

lora_config = LoraConfig(
    r=16,
    lora_alpha=16,
    target_modules="all-linear",
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    use_rslora=True,
)

dataset = load_dataset("json", data_files="data/train.jsonl", split="train")

training_args = SFTConfig(
    output_dir="./qlora-output",
    num_train_epochs=2,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=8,
    gradient_checkpointing=True,
    gradient_checkpointing_kwargs={"use_reentrant": False},
    learning_rate=2e-4,
    lr_scheduler_type="cosine",
    warmup_ratio=0.1,
    bf16=True,
    logging_steps=10,
    save_steps=500,
    dataset_text_field="text",   # Inside SFTConfig (not SFTTrainer)
    max_length=2048,             # Renamed from max_seq_length
    packing=True,
    optim="paged_adamw_32bit",
    report_to="mlflow",
)

# Pass base model + peft_config (do NOT call get_peft_model beforehand)
trainer = SFTTrainer(
    model=model,
    args=training_args,
    train_dataset=dataset,
    processing_class=tokenizer,
    peft_config=lora_config,
)
trainer.train()

adapter_dir = "./qlora-output/adapter"
trainer.save_model(adapter_dir)
tokenizer.save_pretrained(adapter_dir)

# Free quantized model, then reload unquantized bf16 base for a clean merge
del trainer, model
torch.cuda.empty_cache()

base_bf16 = AutoModelForCausalLM.from_pretrained(
    model_id, dtype=torch.bfloat16, device_map="auto"
)
merged_model = PeftModel.from_pretrained(base_bf16, adapter_dir).merge_and_unload()
merged_model.save_pretrained("./merged-model", safe_serialization=True)
tokenizer.save_pretrained("./merged-model")
```

### Unsloth & torchtune (Fast Single-Node & Native PyTorch Fine-Tuning)
- **Unsloth**: Drop-in custom Triton kernels for LoRA/QLoRA/GRPO on Qwen3, Llama 4, Gemma 3/4, and Phi-4 — delivers ~2× training speed and 50–70% lower VRAM on single GPUs with zero accuracy loss, and exports directly to `safetensors`, GGUF, or vLLM.
- **torchtune**: PyTorch-native, hackable fine-tuning library with first-class `torch.compile`, FSDP2, LoRA/QLoRA, DPO, and GRPO recipes without heavyweight framework abstractions.

### Alignment & Reasoning Post-Training: DPO, GRPO & RLVR
SFT teaches format and style; post-training optimizes **preferences and verifiable correctness**:

- **DPO (`trl.DPOTrainer`)**: Direct Preference Optimization on `(prompt, chosen, rejected)` pairs — stable, no separate reward model required. Ideal for tone, safety, and formatting preferences.
- **GRPO / RLVR (`trl.GRPOTrainer` / `verl` / `OpenRLHF`)**: Group Relative Policy Optimization with Reinforcement Learning from Verifiable Rewards (unit tests, math solvers, SQL execution, JSON schema validators). Samples a group of completions per prompt, scores them with deterministic reward functions, and updates policy weights without a critic network.

```python
from trl import GRPOConfig, GRPOTrainer

def format_and_correctness_reward(completions, answer, **kwargs):
    """Deterministic verifiable reward (RLVR) — e.g., math/code/schema verification."""
    return [1.0 if extract_final_answer(c) == a else 0.0 for c, a in zip(completions, answer)]

grpo_args = GRPOConfig(
    output_dir="./grpo-output",
    num_generations=8,
    max_completion_length=1024,
    learning_rate=5e-6,
    bf16=True,
    use_vllm=True,  # Offload fast rollout generation to vLLM
)

trainer = GRPOTrainer(
    model="Qwen/Qwen3-4B",
    reward_funcs=[format_and_correctness_reward],
    args=grpo_args,
    train_dataset=verifiable_dataset,
)
trainer.train()
```

---

## Computer Vision

### Image Augmentation (`torchvision.transforms.v2`)

```python
import torch
import torchvision.transforms.v2 as T

train_transform = T.Compose([
    T.RandomResizedCrop(224, scale=(0.8, 1.0)),
    T.RandomHorizontalFlip(p=0.5),
    T.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1),
    T.ToImage(),
    T.ToDtype(torch.float32, scale=True),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

val_transform = T.Compose([
    T.Resize(256),
    T.CenterCrop(224),
    T.ToImage(),
    T.ToDtype(torch.float32, scale=True),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])
```

### Object Detection (RF-DETR & YOLO12+)

- **RF-DETR** (Apache-2.0, DINOv2 backbone): End-to-end transformer detector with no NMS post-processing, top accuracy/latency tradeoff, and permissive commercial licensing.
- **YOLO12+** (Ultralytics): Attention-centric real-time detector (check AGPL-3.0 vs. commercial license requirements).

```python
# RF-DETR (Apache-2.0)
from rfdetr import RFDETRBase
model = RFDETRBase()
model.train(dataset_dir="path/to/coco_dataset", epochs=50, batch_size=8, lr=1e-4)

# Or Ultralytics YOLO12+
from ultralytics import YOLO
yolo = YOLO("yolo12n.pt")
yolo.train(data="dataset.yaml", epochs=100, imgsz=640, batch=16, optimizer="AdamW")
```

---

## NLP, Embeddings & High-Throughput LLM Serving

```python
# Modern sentence embeddings
from sentence_transformers import SentenceTransformer

encoder = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B")
embeddings = encoder.encode(texts, batch_size=64, normalize_embeddings=True)
```

### Production LLM Serving: vLLM & SGLang

Never serve production LLMs with Hugging Face `model.generate()` — use **vLLM** or **SGLang** for PagedAttention / RadixAttention prefix caching, continuous batching, FP8/AWQ/GPTQ quantization, structured decoding, and disaggregated prefill/decode:

```bash
# vLLM OpenAI-compatible server
vllm serve Qwen/Qwen3-8B \
  --dtype bfloat16 \
  --enable-prefix-caching \
  --max-model-len 32768 \
  --port 8000

# SGLang OpenAI-compatible server (RadixAttention excels on multi-turn & agentic workloads)
python3 -m sglang.launch_server \
  --model-path Qwen/Qwen3-8B \
  --dtype bfloat16 \
  --port 8000
```

---

## Regularization Techniques

- `nn.Dropout(p=0.3)` — FC layers; avoid immediately before BatchNorm
- `nn.BatchNorm1d/2d` vs. `nn.LayerNorm` / `nn.RMSNorm` (standard in modern transformers)
- Decoupled weight decay via `AdamW(..., weight_decay=0.01)`
- Label smoothing (`nn.CrossEntropyLoss(label_smoothing=0.1)`)
- Stochastic depth (`DropPath` in `timm`) for ViTs and ConvNeXt
- Early stopping on validation metric

---

## Distributed Training (DDP & FSDP2)

- **DDP**: Use when the entire model fits comfortably on 1 GPU (`torchrun --nproc_per_node=4 train.py`).
- **FSDP2 (`torch.distributed.fsdp.fully_shard`)**: Modern per-parameter DTensor-based sharding in PyTorch 2.4+ — replaces legacy `FullyShardedDataParallel` (FSDP1), composes cleanly with `torch.compile`, activation checkpointing, and tensor parallelism.

```python
# FSDP2 (PyTorch 2.4+) — launch with: torchrun --nproc_per_node=4 train.py
import os
import torch
import torch.distributed as dist
from torch.distributed.fsdp import MixedPrecisionPolicy, fully_shard

def main():
    dist.init_process_group("nccl")
    local_rank = int(os.environ["LOCAL_RANK"])
    torch.cuda.set_device(local_rank)

    model = MyTransformer().to(local_rank)
    mp_policy = MixedPrecisionPolicy(
        param_dtype=torch.bfloat16,
        reduce_dtype=torch.float32,
    )

    # Shard each transformer block bottom-up, then shard the root model
    for layer in model.layers:
        fully_shard(layer, mp_policy=mp_policy)
    fully_shard(model, mp_policy=mp_policy)

    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    # Standard forward / backward / step loop — FSDP2 all-gathers & reduce-scatters automatically
    dist.destroy_process_group()
```

For simplified multi-GPU orchestration, use **Hugging Face Accelerate**, **torchtune**, or **DeepSpeed ZeRO**.

---

## Deep Learning Debugging Checklist

**Loss doesn't decrease:**
- [ ] Overfit a single batch first — if it can't memorize 1 batch, you have a shape, loss, or label bug
- [ ] Sweep LR across `1e-2 → 1e-5` (transformers need `1e-5–5e-5`; LoRA needs `1e-4–3e-4`)
- [ ] Verify binary logits match loss (`BCEWithLogitsLoss` expects raw logits, threshold `>= 0.0`, no sigmoid inside `forward`)

**Loss is NaN or Inf:**
- [ ] Switch from `fp16` to `bf16` (if Ampere+) or verify `GradScaler` is enabled for `fp16`
- [ ] Add `clip_grad_norm_(model.parameters(), 1.0)`
- [ ] Check `torch.autograd.set_detect_anomaly(True)` on 1–2 steps

**Out of GPU memory:**
- [ ] Lower micro-batch size and raise `gradient_accumulation_steps`
- [ ] Enable gradient checkpointing (`use_reentrant=False`)
- [ ] Use QLoRA / Unsloth or shard with FSDP2
