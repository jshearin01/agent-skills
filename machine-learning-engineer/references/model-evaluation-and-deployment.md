# Model Evaluation and Deployment Guide

## Table of Contents
1. [Evaluation Strategy](#evaluation-strategy)
2. [Metrics by Task Type](#metrics-by-task-type)
3. [Error Analysis & SHAP (0.45+)](#error-analysis--shap-045)
4. [Model Fairness](#model-fairness)
5. [Deployment Patterns & Serving Engines](#deployment-patterns--serving-engines)
6. [Serving with FastAPI (Lifespan + Pydantic v2)](#serving-with-fastapi-lifespan--pydantic-v2)
7. [Containerization](#containerization)
8. [Deployment Strategies & Alias Rollback](#deployment-strategies--alias-rollback)

---

## Evaluation Strategy

### The Golden Rules

1. **Split once, evaluate once**: Define train/val/test splits before modeling. Touch the held-out test set exactly once at the end.
2. **Match evaluation to production**: Mirror real latency budgets, batch sizes, input schemas, and class prevalence.
3. **Baseline first**: Beat a simple baseline (majority class, linear model, or TabPFN v2 on small tabular data) before adding complexity.
4. **Optimize business value, not vanity metrics**: Choose decision thresholds using actual FP/FN business costs.

### Splitting Strategies

```python
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, StratifiedKFold, train_test_split

# Stratified random split (i.i.d. classification)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Temporal split (time-series / event data — NEVER shuffle)
df_sorted = df.sort_values("event_date")
cutoff = df_sorted["event_date"].quantile(0.8)
train_df = df_sorted[df_sorted["event_date"] <= cutoff]
test_df = df_sorted[df_sorted["event_date"] > cutoff]

# Group-aware split (prevent same user/entity leaking across splits)
gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train_idx, test_idx = next(gss.split(X, y, groups=df["user_id"]))

# Nested CV (unbiased model selection + evaluation)
outer_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
inner_cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
```

---

## Metrics by Task Type

### Binary Classification

```python
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss,
    classification_report, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)

def evaluate_binary_classifier(model, X_test, y_test, threshold: float = 0.5):
    y_proba = model.predict_proba(X_test)[:, 1]
    y_pred = (y_proba >= threshold).astype(int)

    metrics = {
        "AUC-ROC": roc_auc_score(y_test, y_proba),
        "AUC-PR": average_precision_score(y_test, y_proba),  # Preferred for imbalanced classes
        "F1": f1_score(y_test, y_pred),
        "Precision": precision_score(y_test, y_pred),
        "Recall": recall_score(y_test, y_pred),
        "Accuracy": accuracy_score(y_test, y_pred),
        "Brier Score": brier_score_loss(y_test, y_proba),    # Probability calibration
    }
    print(classification_report(y_test, y_pred))
    print(f"Confusion Matrix:\n{confusion_matrix(y_test, y_pred)}")
    return metrics
```

### Multiclass Classification

```python
from sklearn.metrics import classification_report, cohen_kappa_score, f1_score

f1_macro = f1_score(y_test, y_pred, average="macro")        # Equal weight per class
f1_weighted = f1_score(y_test, y_pred, average="weighted")  # Weighted by support
kappa = cohen_kappa_score(y_test, y_pred, weights="quadratic")  # Ordinal targets
print(classification_report(y_test, y_pred))
```

### Regression & Ranking

```python
import numpy as np
from sklearn.metrics import (
    mean_absolute_error, mean_absolute_percentage_error,
    ndcg_score, r2_score, root_mean_squared_error,
)

def evaluate_regressor(model, X_test, y_test):
    y_pred = model.predict(X_test)
    return {
        "MAE": mean_absolute_error(y_test, y_pred),
        "RMSE": root_mean_squared_error(y_test, y_pred),
        "MAPE": mean_absolute_percentage_error(y_test, y_pred),
        "R2": r2_score(y_test, y_pred),
    }

# Ranking: NDCG@10
ndcg = ndcg_score(y_true_relevance.reshape(1, -1), y_scores.reshape(1, -1), k=10)
```

---

## Error Analysis & SHAP (0.45+)

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

def error_analysis(model, X_test, y_test, feature_names, threshold: float = 0.5):
    """Identify high-confidence false positives and false negatives."""
    y_proba = model.predict_proba(X_test)[:, 1]
    y_pred = (y_proba >= threshold).astype(int)

    results = pd.DataFrame(X_test, columns=feature_names)
    results["y_true"] = np.asarray(y_test)
    results["y_pred"] = y_pred
    results["y_proba"] = y_proba
    results["error_type"] = "correct"
    results.loc[(results.y_true == 1) & (results.y_pred == 0), "error_type"] = "false_negative"
    results.loc[(results.y_true == 0) & (results.y_pred == 1), "error_type"] = "false_positive"

    high_conf_errors = results[
        (results["error_type"] != "correct") & (~results["y_proba"].between(0.1, 0.9))
    ]
    print(results["error_type"].value_counts())
    print(f"High-confidence errors: {len(high_conf_errors)}")
    return results


def _select_positive_class_shap(shap_values):
    """Normalize SHAP output across SHAP <0.45 (list of 2D) and SHAP 0.45+ (3D ndarray)."""
    if isinstance(shap_values, list):
        return shap_values[1] if len(shap_values) > 1 else shap_values[0]
    if isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
        return shap_values[:, :, 1]
    return shap_values


def explain_predictions(model, X, feature_names, n_samples: int = 100):
    sample = X[:n_samples]
    explainer = shap.TreeExplainer(model)
    shap_values = _select_positive_class_shap(explainer.shap_values(sample))

    shap.summary_plot(shap_values, sample, feature_names=feature_names, show=False)
    plt.savefig("reports/shap_summary.png", bbox_inches="tight")
    plt.close()

    top_features = np.abs(shap_values).mean(axis=0).argsort()[-3:][::-1]
    for feat_idx in top_features:
        shap.dependence_plot(feat_idx, shap_values, sample,
                             feature_names=feature_names, show=False)
        plt.savefig(f"reports/shap_dependence_{feature_names[feat_idx]}.png",
                    bbox_inches="tight")
        plt.close()
```

---

## Model Fairness

```python
from sklearn.metrics import confusion_matrix

def evaluate_fairness(model, X_test, y_test, sensitive_col: str, sensitive_values):
    """Evaluate TPR (Equal Opportunity), FPR (Equalized Odds), and Demographic Parity."""
    y_pred = model.predict(X_test)

    for value in sensitive_values:
        mask = X_test[sensitive_col] == value
        if mask.sum() < 10:
            continue

        tn, fp, fn, tp = confusion_matrix(
            y_test[mask], y_pred[mask], labels=[0, 1]
        ).ravel()

        tpr = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
        ppv = tp / (tp + fp) if (tp + fp) > 0 else 0.0

        print(f"Group {sensitive_col}={value} (n={mask.sum()}): "
              f"TPR={tpr:.3f} FPR={fpr:.3f} Precision={ppv:.3f} PosRate={y_pred[mask].mean():.3f}")
```

---

## Deployment Patterns & Serving Engines

### Choosing a Serving Pattern

| Pattern | Use Case | Latency | Throughput |
|---|---|---|---|
| **REST / gRPC API** | Real-time predictions, interactive apps | <100ms | Medium–High |
| **LLM Inference Server** | Streaming chat, agents, structured extraction | 20–100ms TTFT | Very High (batched) |
| **Batch inference** | Nightly scoring, large Parquet tables | Minutes–hours | Very High |
| **Streaming (Kafka/Redpanda)** | Continuous event scoring | ~100ms–1s | High |
| **Edge / Browser** | Offline, privacy-sensitive (ONNX / WebGPU) | <10–50ms | Local |

### Serving Engine Selection *(Note: TorchServe was officially archived in Aug 2025)*

| Engine | Best For |
|---|---|
| **vLLM** | Production LLM & VLM serving (PagedAttention, continuous batching, prefix caching, OpenAI API, FP8/AWQ) |
| **SGLang** | High-throughput LLM/VLM serving with RadixAttention prefix sharing (ideal for multi-turn agents & structured decoding) |
| **NVIDIA Triton Inference Server** | Multi-framework GPU serving (PyTorch/TensorRT/ONNX/vLLM), dynamic batching, model ensembles |
| **LitServe** | Lightweight, high-throughput Python serving for custom PyTorch, multimodal, and classical models (2×+ faster than raw FastAPI with automatic batching) |
| **FastAPI / BentoML** | Classical ML pipelines, custom business logic, lightweight REST APIs |

---

## Serving with FastAPI (Lifespan + Pydantic v2)

```python
# src/serving/app.py
from contextlib import asynccontextmanager
import logging
import time

from fastapi import FastAPI, HTTPException
import mlflow.pyfunc
import pandas as pd
from pydantic import BaseModel

logger = logging.getLogger(__name__)

MODEL_NAME = "FraudDetector"
MODEL_ALIAS = "champion"  # MLflow 3.x Model Alias (replaces deprecated /Production stage)
model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model once on startup and clean up on shutdown (replaces deprecated on_event)."""
    global model
    model = mlflow.pyfunc.load_model(f"models:/{MODEL_NAME}@{MODEL_ALIAS}")
    logger.info("Loaded %s@%s", MODEL_NAME, MODEL_ALIAS)
    yield
    model = None


app = FastAPI(title="ML Model API", version="2.0.0", lifespan=lifespan)


class PredictionRequest(BaseModel):
    amount: float
    merchant_category: str
    hour: int
    day_of_week: int
    country: str


class PredictionResponse(BaseModel):
    prediction: int
    probability: float
    model_alias: str
    latency_ms: float


@app.post("/predict", response_model=PredictionResponse)
def predict(request: PredictionRequest):
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    start = time.perf_counter()
    try:
        # Pydantic v2: model_dump() replaces deprecated .dict()
        df = pd.DataFrame([request.model_dump()])
        result = model.predict(df)
        proba = float(result[0]) if hasattr(result[0], "__float__") else 0.5

        return PredictionResponse(
            prediction=int(proba >= 0.5),
            probability=proba,
            model_alias=MODEL_ALIAS,
            latency_ms=(time.perf_counter() - start) * 1000,
        )
    except Exception as e:
        logger.error("Prediction error: %s", e)
        raise HTTPException(status_code=500, detail="Internal prediction error")


@app.get("/health")
def health_check():
    return {
        "status": "healthy" if model is not None else "starting",
        "model": MODEL_NAME,
        "alias": MODEL_ALIAS,
    }


@app.get("/model-info")
def model_info():
    return {
        "model_name": MODEL_NAME,
        "model_alias": MODEL_ALIAS,
        # Pydantic v2: model_fields replaces removed __fields__
        "features": list(PredictionRequest.model_fields.keys()),
    }
```

---

## Containerization

```dockerfile
# Dockerfile (using uv for fast, reproducible locked installs)
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Install locked dependencies first for Docker layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src/serving/ ./serving/
COPY configs/ ./configs/

RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

ENV PORT=8080
EXPOSE ${PORT}

CMD ["uv", "run", "--no-sync", "uvicorn", "serving.app:app", \
     "--host", "0.0.0.0", "--port", "8080", "--workers", "4"]
```

---

## Deployment Strategies & Alias Rollback

### Blue-Green Deployment

```bash
kubectl apply -f k8s/deployment-green.yaml
kubectl port-forward svc/model-api-green 8080:80   # Smoke test green
kubectl patch service model-api -p '{"spec":{"selector":{"version":"green"}}}'
# Instant rollback:
kubectl patch service model-api -p '{"spec":{"selector":{"version":"blue"}}}'
```

### Canary Deployment (Kubernetes Gateway API `HTTPRoute` & Istio `v1`)

**Preferred (Kubernetes Gateway API — portable across Envoy Gateway, Istio, Cilium, GKE, EKS):**
```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: model-api
spec:
  parentRefs:
    - name: ml-gateway
  rules:
    - backendRefs:
        - name: model-api-champion
          port: 8080
          weight: 90
        - name: model-api-challenger
          port: 8080
          weight: 10
```

**Istio `networking.istio.io/v1` (replaces deprecated `v1alpha3`):**
```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: model-api
spec:
  hosts:
    - model-api
  http:
    - route:
        - destination:
            host: model-api-champion
          weight: 90
        - destination:
            host: model-api-challenger
          weight: 10
```

### Shadow Mode & Deterministic A/B Assignment

```python
import hashlib

def get_model_for_user(user_id: str, salt: str = "exp-v1", traffic_split: float = 0.5) -> str:
    """Deterministically bucket users using SHA-256."""
    digest = hashlib.sha256(f"{salt}:{user_id}".encode()).hexdigest()
    bucket = int(digest[:8], 16) % 100
    return "challenger" if bucket < (traffic_split * 100) else "champion"
```

### Automated Rollback Procedure (MLflow Model Aliases)

```python
import logging
from mlflow.tracking import MlflowClient

logger = logging.getLogger(__name__)

def rollback_champion(model_name: str) -> str:
    """Atomically revert @champion to @previous-champion."""
    client = MlflowClient()

    current = client.get_model_version_by_alias(model_name, "champion")
    previous = client.get_model_version_by_alias(model_name, "previous-champion")

    client.set_registered_model_alias(
        name=model_name,
        alias="champion",
        version=previous.version,
    )
    client.set_model_version_tag(
        model_name, current.version, "rolled_back_to", previous.version
    )

    logger.critical(
        "ROLLBACK: %s @champion reverted from v%s to v%s",
        model_name, current.version, previous.version,
    )
    return previous.version
```
