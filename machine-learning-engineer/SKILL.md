---
name: machine-learning-engineer
description: "Expert ML engineering skill covering the full lifecycle — data ingestion, feature engineering, model training, evaluation, MLOps, and production deployment. Covers classical ML (scikit-learn, XGBoost, LightGBM, CatBoost, TabPFN v2) AND deep learning (PyTorch 2.x, CNNs, ModernBERT, LLMs, LoRA/QLoRA, DPO/GRPO/RLVR). Trigger on building ML pipelines, training/evaluating models, experiment tracking, model versioning/deployment, drift detection, hyperparameter tuning, PyTorch training loops, fine-tuning encoders or LLMs, building CNNs, LoRA/Unsloth/torchtune fine-tuning, MLflow 3.x setup, DVC, BentoML, vLLM/SGLang, FastAPI serving, or any MLOps question. Use for architecture decisions around PyTorch, scikit-learn, XGBoost, LightGBM, CatBoost, Polars, DuckDB, Hugging Face Transformers, PEFT, TRL, Kubeflow, or any ML framework."
---

# Machine Learning Engineer Skill

## Overview

This skill provides end-to-end ML engineering guidance — from problem framing and data processing through model training, evaluation, MLOps, and production deployment — following current production ML and deep learning best practices.

**Follow these phases in order:**
1. **Understand the problem** — Frame the ML task and success metrics before writing code
2. **Data & Feature Engineering** — Build leak-free, reproducible data pipelines
3. **Model Development** — Train, tune, and evaluate models systematically
4. **MLOps & Experiment Tracking** — Log everything; version data, code, environments (`uv`), and models
5. **Deployment & Serving** — Package and deploy models safely with schema validation and safe serialization
6. **Monitoring & Maintenance** — Detect drift and automate retraining triggers

For deep guidance on each phase, read the reference files listed at the bottom.

---

## Quick Reference: ML Engineering Checklist

### Problem Framing (Do First!)
- [ ] Define the business objective and translate it to an ML task type (classification, regression, ranking, generation, anomaly detection, clustering)
- [ ] Identify success metrics: both ML metrics (AUC-PR, RMSE) and business metrics (revenue, churn, cost)
- [ ] Determine data availability, label quality, and latency/throughput SLAs
- [ ] Assess class imbalance and subgroup fairness risks early

### Data Pipeline
- [ ] EDA: distributions, correlations, missingness mechanisms (MCAR/MAR/MNAR), outliers
- [ ] Define train/val/test splits first (temporal or group-aware when applicable — avoid leakage!)
- [ ] Version datasets with DVC, lakeFS, or a feature store (Feast)
- [ ] Use Polars/DuckDB for fast ETL on large tabular files; encapsulate transforms in a scikit-learn `Pipeline`
- [ ] Document feature definitions, types, and lineage

### Model Training
- [ ] Start with a strong baseline (logistic regression, ridge, or TabPFN v2 for small tabular sets <10k rows)
- [ ] Use experiment tracking (MLflow 3.x, Weights & Biases) from day one
- [ ] Log: hyperparameters, metrics, dataset version/hash, git commit, model signature, and artifacts
- [ ] Automate hyperparameter search (Optuna, Ray Tune)
- [ ] Use stratified CV for small i.i.d. datasets; time-based splits for temporal data

### Evaluation
- [ ] Evaluate on the held-out test set **once** — never tune on the test set
- [ ] Use task-appropriate metrics (see [references/model-evaluation-and-deployment.md](references/model-evaluation-and-deployment.md))
- [ ] Perform error analysis (especially high-confidence errors) and subgroup fairness checks
- [ ] Benchmark p95/p99 latency and memory footprint under realistic batch sizes

### MLOps & Versioning
- [ ] Register models in MLflow Model Registry (or cloud registry) with input/output signatures
- [ ] Tag every version with: dataset hash, git commit, key metrics, `approved_by`
- [ ] Promote via **Model Aliases** (`@challenger` → `@champion`, retaining `@previous-champion` for instant rollback; do **not** use deprecated Stages)
- [ ] Prefer safe model serialization (`safetensors` for PyTorch/HF, `skops` or ONNX for scikit-learn) over raw `pickle`

### Deployment
- [ ] Match serving stack to workload: FastAPI/BentoML/LitServe (classical & custom PyTorch), **vLLM** or **SGLang** (LLMs), **NVIDIA Triton** (multi-framework GPU), batch, streaming, or edge (ONNX/WebGPU)
- [ ] Containerize with slim base images, `uv`-pinned lockfiles, non-root user, and `/health` + `/predict` endpoints
- [ ] Roll out via shadow mode, canary (Kubernetes Gateway API `HTTPRoute` / Istio `v1`), or blue-green
- [ ] Gate deployments behind automated accuracy, calibration, and latency tests

### Monitoring
- [ ] Monitor prediction distribution, input feature drift, latency/errors, and downstream business KPIs
- [ ] Use Evidently AI (0.7+ API), Arize, or Prometheus + Grafana for drift detection
- [ ] Define clear retraining triggers: scheduled, drift-triggered, or performance-gated

### Deep Learning & LLM Training (Additional Checks)
- [ ] Start from modern pre-trained backbones — never train from scratch if a strong foundation model exists
- [ ] Use modern `torch.amp.autocast("cuda", dtype=...)`; prefer `bfloat16` on Ampere/Hopper/Blackwell GPUs (and **never** pair `GradScaler` with `bfloat16`)
- [ ] Add gradient clipping (`clip_grad_norm_`, max=1.0) and `torch.compile(model)` where supported
- [ ] Use PyTorch SDPA (`attn_implementation="sdpa"`) or FlashAttention-3/4 for transformer attention
- [ ] For LLM adaptation: use LoRA/QLoRA (PEFT/TRL/Unsloth/torchtune) for SFT, and **DPO / GRPO / RLVR** for alignment & verifiable reasoning tasks
- [ ] Scale multi-GPU training with DDP or **FSDP2** (`fully_shard`) and FP8/FP4 where hardware supports it

---

## Core Technology Stack

| Category | Recommended Tools |
|---|---|
| Languages & Packaging | Python 3.11–3.13, SQL, **`uv`** (fast lockfile dependency management) |
| Data Processing | **Polars**, **DuckDB**, pandas, PyArrow |
| Classical / Tabular ML | scikit-learn, XGBoost, LightGBM, **CatBoost**, **TabPFN v2** (small tabular) |
| Deep Learning | PyTorch 2.x (`torch.amp`, `torch.compile`, SDPA, FSDP2), torchvision, timm |
| Transformers & Post-Training | Hugging Face Transformers, PEFT, TRL (`SFTTrainer`, `DPOTrainer`, `GRPOTrainer`), **Unsloth**, **torchtune**, FlashAttention-3/4 |
| Experiment Tracking & Registry | **MLflow 3.x** (Model Aliases), Weights & Biases |
| Data Versioning & Features | DVC, lakeFS, Feast (feature store) |
| Pipeline Orchestration | Prefect, Airflow, Kubeflow Pipelines, Dagster |
| Model Serving | **vLLM**, **SGLang** (LLMs); FastAPI, BentoML, **LitServe**, **NVIDIA Triton**, Ray Serve, KServe *(note: TorchServe was archived in Aug 2025)* |
| Safe Serialization | **`safetensors`**, **`skops`**, ONNX Runtime |
| Monitoring & Observability | Evidently AI (0.7+), Prometheus, Grafana, OpenTelemetry |
| Containerization & CI/CD | Docker, Kubernetes (Gateway API `HTTPRoute`), GitHub Actions |

---

## Workflow: End-to-End ML Project

### Phase 1 — Problem Setup

```text
ml_project/
├── data/               # .dvc tracked, never commit raw data
│   ├── raw/
│   ├── processed/
│   └── features/
├── notebooks/          # Exploration only, never production code
├── src/
│   ├── data/           # Polars/DuckDB loaders, split logic
│   ├── features/       # Feature engineering pipelines
│   ├── models/         # Model definitions and training
│   ├── evaluation/     # Metrics, calibration, fairness, error analysis
│   └── serving/        # FastAPI / vLLM / BentoML serving
├── tests/              # Unit + integration + data-contract tests
├── configs/            # Hydra or YAML configs (no hardcoded params)
├── pyproject.toml      # Managed with uv (uv.lock committed)
├── dvc.yaml            # DVC pipeline stages
└── params.yaml         # Hyperparameters versioned with Git
```

### Phase 2 — Data & Feature Engineering

See: [references/feature-engineering-guide.md](references/feature-engineering-guide.md)  
See script: [scripts/feature_pipeline.py](scripts/feature_pipeline.py)

Key principles:
- **Encapsulate preprocessing in a scikit-learn `Pipeline`** — prevents train-serve skew
- **Never fit on validation/test data** — fit transformers on train only, transform all splits
- **Use Polars or DuckDB** when datasets outgrow single-threaded pandas memory
- **Use native `sklearn.preprocessing.TargetEncoder`** for leak-safe cross-fitted target encoding

```python
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

preprocessor = ColumnTransformer([
    ("num", StandardScaler(), numeric_features),
    ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
])

pipeline = Pipeline([
    ("preprocessor", preprocessor),
    ("model", XGBClassifier(**params)),
])

pipeline.fit(X_train, y_train)  # Fit ONLY on training data
```

### Phase 3 — Experiment Tracking (MLflow 3.x)

See: [references/mlops-tools-and-workflow.md](references/mlops-tools-and-workflow.md)  
See script: [scripts/experiment_tracking.py](scripts/experiment_tracking.py)

**Non-negotiable logging per run:** hyperparameters, DVC data MD5 hash, git commit SHA, train/val/test metrics, model signature + input example, and environment metadata.

```python
import mlflow
from mlflow.models import infer_signature

mlflow.set_tracking_uri("http://mlflow.internal:5000")
mlflow.set_experiment("fraud-detection-v3")

with mlflow.start_run(tags={"git_commit": get_git_hash(), "data_md5": get_dvc_md5("data/features/train.csv")}):
    mlflow.log_params(params)
    # ... train ...
    mlflow.log_metrics({"val_auc": auc, "val_f1": f1, "val_precision": precision})
    mlflow.sklearn.log_model(
        pipeline,
        name="model",  # MLflow 3.x (replaces deprecated artifact_path)
        signature=infer_signature(X_train, y_pred),
        input_example=X_train.iloc[:5],
        registered_model_name="FraudDetector",
    )
```

### Phase 4 — Model Evaluation

See: [references/model-evaluation-and-deployment.md](references/model-evaluation-and-deployment.md)  
See script: [scripts/model_evaluation.py](scripts/model_evaluation.py)

**Always ask:**
1. What is the naive baseline (majority class / mean / heuristic)?
2. What is the asymmetric business cost of FP vs. FN (tune threshold accordingly)?
3. Are predicted probabilities calibrated (check Brier score & reliability curve)?
4. Does performance degrade on subgroups (demographic, temporal, geographic)?
5. What is p95/p99 inference latency under realistic load?

### Phase 5 — Deployment (FastAPI + MLflow Model Aliases)

See: [references/model-evaluation-and-deployment.md](references/model-evaluation-and-deployment.md)

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
import mlflow.pyfunc
import pandas as pd

model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global model
    # Load by Model Alias (@champion), NOT deprecated stages (/Production)
    model = mlflow.pyfunc.load_model("models:/FraudDetector@champion")
    yield

app = FastAPI(lifespan=lifespan)

class Features(BaseModel):
    amount: float
    hour: int
    country: str

@app.post("/predict")
def predict(features: Features):
    df = pd.DataFrame([features.model_dump()])
    prediction = model.predict(df)
    return {"prediction": prediction.tolist()}

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": model is not None}
```

### Phase 6 — Deep Learning, Transformers & Post-Training

See: [references/deep-learning-and-transformers.md](references/deep-learning-and-transformers.md)  
See script: [scripts/neural_network_training.py](scripts/neural_network_training.py)

**Decision guide:**
- **Tabular (<10k rows)** → Benchmark **TabPFN v2** alongside LightGBM / CatBoost / XGBoost
- **Tabular (10k–1M+ rows)** → LightGBM / CatBoost / XGBoost first; neural net (FT-Transformer/MLP) only if trees plateau
- **Text classification / retrieval** → **ModernBERT** or **DeBERTa-v3**; embeddings via **Qwen3-Embedding** or **EmbeddingGemma**
- **Image classification / detection** → ConvNeXt / EfficientNetV2 / ViT; **RF-DETR** or **YOLO12+** for detection
- **Multimodal** → **Qwen3-VL** or **Gemma 3/4**
- **LLM fine-tuning & post-training** → **Qwen3**, **Llama 4**, **Gemma 3/4**, **Phi-4**, **DeepSeek-V3.1** with LoRA/QLoRA (`TRL`/`Unsloth`/`torchtune`), plus **DPO / GRPO / RLVR** for preference or verifiable reasoning tasks

```python
import torch
from torch.amp import GradScaler, autocast

device = get_device()
amp_dtype = torch.bfloat16 if (device.type == "cuda" and torch.cuda.is_bf16_supported()) else torch.float16
# GradScaler is ONLY needed for float16 — never enable it with bfloat16
scaler = GradScaler("cuda", enabled=(device.type == "cuda" and amp_dtype == torch.float16))

model.train()
optimizer.zero_grad(set_to_none=True)

with autocast(device_type=device.type, dtype=amp_dtype, enabled=(device.type == "cuda")):
    logits = model(X.to(device))
    loss = criterion(logits, y.to(device))

scaler.scale(loss).backward()
scaler.unscale_(optimizer)
torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
scaler.step(optimizer)
scaler.update()
```

---

## Common Pitfalls to Avoid

| Pitfall | Prevention |
|---|---|
| **Data leakage** | Fit all transformers only on training data; use scikit-learn `Pipeline` & native `TargetEncoder` |
| **Training-serving skew** | Reuse the exact fitted `Pipeline` or feature store definitions in serving |
| **Test set contamination** | Evaluate on the test split exactly once at the end |
| **Deprecated MLflow stages** | Use Model Aliases (`@champion`, `@challenger`) and `name="model"` on MLflow 3.x |
| **AMP / `GradScaler` mismatch** | Use `torch.amp.autocast("cuda", dtype=...)` and enable `GradScaler` only for `float16` (never `bfloat16`) |
| **Unsafe deserialization** | Pass `weights_only=True` to `torch.load()`, prefer `safetensors`, `skops`, or ONNX over raw `pickle` |
| **4-bit LoRA merge corruption** | Save adapter, reload base model in `bf16`/`fp16` (unquantized), then `PeftModel.from_pretrained` + `merge_and_unload()` |
| **Not versioning data or envs** | Track datasets with DVC and lock Python environments with `uv.lock` |
| **No monitoring in prod** | Deploy Evidently 0.7+ / Prometheus drift checks alongside every model |

---

## Reference Files

- [references/feature-engineering-guide.md](references/feature-engineering-guide.md) — Polars/DuckDB ETL, native `TargetEncoder`, hashing, scaling, imputation, feature selection, time-series features, feature stores
- [references/mlops-tools-and-workflow.md](references/mlops-tools-and-workflow.md) — MLflow 3.x with Model Aliases, DVC pipelines, `uv` CI/CD, orchestration, Evidently 0.7+ drift detection
- [references/model-evaluation-and-deployment.md](references/model-evaluation-and-deployment.md) — Metrics, calibration, SHAP 0.45+, fairness, FastAPI `lifespan` + Pydantic v2, vLLM/SGLang/Triton/LitServe, Gateway API / Istio v1 canary, alias-based rollback
- [references/deep-learning-and-transformers.md](references/deep-learning-and-transformers.md) — PyTorch 2.x AMP/SDPA/FlashAttention-3/4/FSDP2, ModernBERT/Qwen3/Llama 4/Gemma 3/4/Phi-4/RF-DETR/YOLO12+, TRL `SFTConfig`, Unsloth/torchtune, DPO/GRPO/RLVR, FP8/FP4

## Scripts

- [scripts/feature_pipeline.py](scripts/feature_pipeline.py) — End-to-end feature engineering pipeline with scikit-learn
- [scripts/experiment_tracking.py](scripts/experiment_tracking.py) — MLflow 3.x experiment tracking & Optuna hyperparameter search template
- [scripts/model_evaluation.py](scripts/model_evaluation.py) — Comprehensive evaluation suite with metrics, calibration, fairness, and SHAP 0.45+
- [scripts/neural_network_training.py](scripts/neural_network_training.py) — Production PyTorch training loop (`torch.amp`), Hugging Face ModernBERT/encoder fine-tuning, and TRL QLoRA fine-tuning with safe bf16 merge
