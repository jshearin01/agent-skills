# MLOps Tools and Workflow Guide

## Table of Contents
1. [MLflow 3.x — Experiment Tracking & Model Aliases](#mlflow-3x--experiment-tracking--model-aliases)
2. [DVC — Data & Pipeline Versioning](#dvc--data--pipeline-versioning)
3. [Safe Model Serialization](#safe-model-serialization)
4. [CI/CD for Machine Learning (with `uv`)](#cicd-for-machine-learning-with-uv)
5. [Pipeline Orchestration](#pipeline-orchestration)
6. [Drift Detection & Monitoring (Evidently 0.7+)](#drift-detection--monitoring-evidently-07)
7. [Recommended MLOps Stack by Team Size](#recommended-mlops-stack-by-team-size)

---

## MLflow 3.x — Experiment Tracking & Model Aliases

MLflow 3.x unifies classical ML tracking, deep learning / GenAI tracing, LoggedModel lineage, and **Model Aliases** (replacing legacy Model Registry Stages, which were deprecated in 2.9 and emit warnings/removals in MLflow 3.x).

### Production Setup

```yaml
# docker-compose.yml — production MLflow 3.x server
services:
  mlflow-server:
    image: ghcr.io/mlflow/mlflow:v3.1.0
    ports:
      - "5000:5000"
    environment:
      MLFLOW_BACKEND_STORE_URI: "postgresql://mlflow:${DB_PASSWORD}@postgres:5432/mlflowdb"
      MLFLOW_DEFAULT_ARTIFACT_ROOT: "s3://mlflow-artifacts-prod/"
    command: >
      mlflow server
        --backend-store-uri postgresql://mlflow:${DB_PASSWORD}@postgres:5432/mlflowdb
        --default-artifact-root s3://mlflow-artifacts-prod/
        --host 0.0.0.0
        --port 5000
        --workers 4
  postgres:
    image: postgres:17-alpine
    environment:
      POSTGRES_USER: mlflow
      POSTGRES_PASSWORD: "${DB_PASSWORD}"
      POSTGRES_DB: mlflowdb
```

### Non-Negotiable Logging Per Run

```python
import subprocess
import sys
from pathlib import Path

import mlflow
import mlflow.sklearn
import yaml
from mlflow.models import infer_signature
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score


def get_git_hash() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()


def get_dvc_data_hash(data_path: str) -> str:
    """Read the content MD5 hash from the file's .dvc metadata (note: `dvc status` only reports dirty state, NOT hashes)."""
    dvc_file = Path(f"{data_path}.dvc")
    if dvc_file.exists():
        meta = yaml.safe_load(dvc_file.read_text())
        outs = meta.get("outs") or []
        if outs and "md5" in outs[0]:
            return str(outs[0]["md5"])
    return "untracked"


mlflow.set_tracking_uri("http://mlflow.internal:5000")
mlflow.set_experiment("fraud-detection-v3")

with mlflow.start_run(tags={
    "git_commit": get_git_hash(),
    "data_version": get_dvc_data_hash("data/features/train.csv"),
    "team": "ml-platform",
    "task_type": "binary_classification",
}):
    mlflow.log_params(params)
    mlflow.log_param("n_training_samples", len(X_train))
    mlflow.log_param("n_features", X_train.shape[1])
    mlflow.log_param("python_version", sys.version.split()[0])

    model.fit(X_train, y_train)
    y_pred = model.predict(X_val)
    y_proba = model.predict_proba(X_val)[:, 1]

    mlflow.log_metrics({
        "val_auc": roc_auc_score(y_val, y_proba),
        "val_f1": f1_score(y_val, y_pred),
        "val_precision": precision_score(y_val, y_pred),
        "val_recall": recall_score(y_val, y_pred),
        "train_auc": roc_auc_score(y_train, model.predict_proba(X_train)[:, 1]),
    })

    mlflow.log_artifact("reports/confusion_matrix.png")
    mlflow.log_artifact("configs/params.yaml")

    # MLflow 3.x uses `name="model"` (replacing deprecated `artifact_path`)
    signature = infer_signature(X_train, model.predict(X_train))
    mlflow.sklearn.log_model(
        model,
        name="model",
        signature=signature,
        input_example=X_train.iloc[:5],
        registered_model_name="FraudDetector",
    )
```

### Model Registry Promotion Workflow (Model Aliases)

Use **Model Aliases** (`@challenger`, `@champion`, `@previous-champion`) instead of deprecated stages (`Staging`, `Production`, `Archived`). Serving endpoints load `models:/FraudDetector@champion`.

```python
from datetime import datetime, timezone
from mlflow.tracking import MlflowClient

client = MlflowClient()

def promote_to_champion(model_name: str, version: str | int, approved_by: str,
                        min_auc: float = 0.90) -> None:
    """Promote a registered model version to the @champion alias with quality gates."""
    version_str = str(version)
    mv = client.get_model_version(model_name, version_str)
    run = client.get_run(mv.run_id)
    val_auc = float(run.data.metrics.get("val_auc", 0.0))

    if val_auc < min_auc:
        raise ValueError(
            f"Model AUC {val_auc:.3f} below threshold {min_auc}. Promotion blocked."
        )

    # Preserve current champion under @previous-champion for instant rollback
    try:
        current_champ = client.get_model_version_by_alias(model_name, "champion")
        if current_champ.version != version_str:
            client.set_registered_model_alias(
                name=model_name,
                alias="previous-champion",
                version=current_champ.version,
            )
    except Exception:
        pass  # First champion deployment

    # Atomically point @champion to the new version
    client.set_registered_model_alias(
        name=model_name,
        alias="champion",
        version=version_str,
    )

    # Governance metadata via tags
    client.set_model_version_tag(model_name, version_str, "approved_by", approved_by)
    client.set_model_version_tag(
        model_name, version_str, "promoted_at", datetime.now(timezone.utc).isoformat()
    )
    client.set_model_version_tag(model_name, version_str, "val_auc_at_promotion", f"{val_auc:.4f}")

    print(f"Promoted {model_name} v{version_str} → @champion (AUC={val_auc:.4f}) by {approved_by}")
```

---

## DVC — Data & Pipeline Versioning

DVC is "Git for data" — it versions large datasets/artifacts via `.dvc` pointer files and defines reproducible DAG pipelines in `dvc.yaml`.

```bash
git init
dvc init

# Configure remote storage (S3, GCS, Azure, SSH)
dvc remote add -d myremote s3://my-ml-bucket/dvc-cache
dvc remote modify myremote region us-east-1

# Track dataset
dvc add data/raw/transactions.parquet
git add data/raw/transactions.parquet.dvc .gitignore
git commit -m "Track raw transactions data with DVC"
dvc push
```

```yaml
# dvc.yaml — reproducible pipeline stages
stages:
  prepare:
    cmd: uv run python src/data/prepare.py
    deps:
      - src/data/prepare.py
      - data/raw/transactions.parquet
    params:
      - params.yaml:
          - prepare.test_size
          - prepare.random_seed
    outs:
      - data/processed/train.parquet
      - data/processed/val.parquet
      - data/processed/test.parquet

  train:
    cmd: uv run python src/models/train.py
    deps:
      - src/models/train.py
      - data/processed/train.parquet
      - data/processed/val.parquet
    params:
      - params.yaml:
          - train.n_estimators
          - train.max_depth
          - train.learning_rate
    outs:
      - models/model.skops
    metrics:
      - reports/metrics.json:
          cache: false
```

```bash
dvc repro                       # Run only stages whose deps/params changed
dvc exp run --set-param train.n_estimators=200
dvc exp show                    # Compare experiments
git checkout v1.0 && dvc checkout
```

---

## Safe Model Serialization

Avoid raw `pickle` / `joblib.load()` on untrusted artifacts — arbitrary code executes on load.

| Framework | Safe Format | Notes |
|---|---|---|
| PyTorch / Hugging Face | **`safetensors`** (or `torch.load(..., weights_only=True)`) | Zero-copy mmap, safe tensor-only format |
| scikit-learn | **`skops.io`** or **ONNX** (`skl2onnx`) | Explicit allowlist of trusted types in `skops.io.load` |
| XGBoost / LightGBM / CatBoost | Native JSON/UBJ/CBM (`.ubj`, `.txt`, `.cbm`) or ONNX | Portable across Python versions, no pickle execution |

```python
import skops.io as sio

sio.dump(pipeline, "models/model.skops")
unknown_types = sio.get_untrusted_types(file="models/model.skops")
# Inspect/verify unknown_types against an explicit allowlist before loading
loaded = sio.load("models/model.skops", trusted=unknown_types)
```

---

## CI/CD for Machine Learning (with `uv`)

```yaml
# .github/workflows/ml-pipeline.yml
name: ML Training Pipeline

on:
  push:
    paths:
      - 'src/**'
      - 'params.yaml'
      - 'dvc.yaml'
      - 'pyproject.toml'
      - 'uv.lock'
  workflow_dispatch:

jobs:
  train-and-evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up uv & Python
        uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true

      - name: Sync locked environment
        run: uv sync --frozen

      - name: Pull data from DVC remote
        env:
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        run: uv run dvc pull data/processed/

      - name: Run pipeline
        env:
          MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_TRACKING_URI }}
        run: uv run dvc repro

      - name: Gate on performance
        run: |
          uv run python scripts/check_performance_gate.py \
            --metrics-file reports/metrics.json \
            --min-auc 0.88 \
            --max-latency-ms 50

      - name: Register challenger model if gate passes
        if: github.ref == 'refs/heads/main'
        env:
          MLFLOW_TRACKING_URI: ${{ secrets.MLFLOW_TRACKING_URI }}
        run: uv run python scripts/register_model.py --alias challenger
```

---

## Pipeline Orchestration

| Tool | Best For | Key Feature |
|---|---|---|
| **Prefect** | Python-native ML workflows, fast iteration | Lightweight decorators, easy local dev |
| **Dagster** | Asset-centric data + ML pipelines | First-class data lineage & partitions |
| **Apache Airflow** | Mature data engineering DAGs | Broad operator ecosystem |
| **Kubeflow Pipelines** | Kubernetes-native containerized ML | Native K8s GPU scheduling |
| **Metaflow** | Data science teams scaling to cloud | Seamless local-to-cloud parallelism |

```python
import kfp
from kfp import dsl

@dsl.component(base_image="python:3.12-slim", packages_to_install=["polars", "scikit-learn"])
def prepare_data(data_path: str, output_path: kfp.dsl.Output[kfp.dsl.Dataset]):
    import polars as pl
    df = pl.read_parquet(data_path)
    df.write_parquet(output_path.path)

@dsl.component(base_image="python:3.12-slim", packages_to_install=["scikit-learn", "mlflow"])
def train_model(
    dataset: kfp.dsl.Input[kfp.dsl.Dataset],
    model_output: kfp.dsl.Output[kfp.dsl.Model],
    n_estimators: int = 100,
):
    import mlflow
    # ... train ...
    mlflow.sklearn.save_model(model, model_output.path)

@dsl.pipeline(name="fraud-detection-pipeline")
def ml_pipeline(data_path: str = "gs://my-bucket/data/train.parquet"):
    prepare_task = prepare_data(data_path=data_path)
    train_model(dataset=prepare_task.outputs["output_path"])

kfp.compiler.Compiler().compile(ml_pipeline, "pipeline.yaml")
```

---

## Drift Detection & Monitoring (Evidently 0.7+)

Model quality silently degrades when feature distributions shift (covariate shift), target priors move (label shift), or feature-target relationships change (concept drift).

### Evidently AI (0.7+ API)

> **Migration note:** Evidently 0.7 replaced `evidently.report.Report`, `evidently.metric_preset`, and `ColumnMapping` with `Dataset`, `DataDefinition`, `Report`, and `evidently.presets`.

```python
from evidently import BinaryClassification, DataDefinition, Dataset, Report
from evidently.presets import ClassificationPreset, DataDriftPreset

# Define dataset schema & classification columns
definition = DataDefinition(
    numerical_columns=["amount", "hour", "day_of_week"],
    categorical_columns=["merchant_category", "country"],
    classification=[
        BinaryClassification(
            target="is_fraud",
            prediction_labels="predicted_fraud",
            prediction_probas="predicted_proba",
        )
    ],
)

reference_ds = Dataset.from_pandas(train_df, data_definition=definition)
current_ds = Dataset.from_pandas(production_df_last_week, data_definition=definition)

report = Report(metrics=[
    DataDriftPreset(drift_share=0.3),  # Flag dataset drift if >30% of columns drift
    ClassificationPreset(),
])

snapshot = report.run(current_data=current_ds, reference_data=reference_ds)
snapshot.save_html("reports/drift_report.html")

# Programmatic alerting
result = snapshot.dict()
drift_metric = next(
    (m for m in result.get("metrics", []) if "DriftedColumnsCount" in str(m.get("metric_id", ""))),
    None,
)
if drift_metric and drift_metric.get("value", {}).get("share", 0.0) >= 0.3:
    trigger_retraining_pipeline()
```

### Prometheus + Custom Serving Metrics

```python
import time
from prometheus_client import Counter, Histogram

prediction_counter = Counter("ml_predictions_total", "Total predictions", ["model_alias"])
prediction_latency = Histogram(
    "ml_prediction_latency_seconds", "Prediction latency",
    buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0],
)
prediction_score = Histogram(
    "ml_prediction_score", "Prediction probability distribution",
    buckets=[0.1 * i for i in range(11)],
)

def record_prediction(model_alias: str, score: float, start_ts: float) -> None:
    prediction_counter.labels(model_alias=model_alias).inc()
    prediction_latency.observe(time.perf_counter() - start_ts)
    prediction_score.observe(score)
```

---

## Recommended MLOps Stack by Team Size

### Solo / Small Team (1–5)
- **Packaging**: `uv` + `pyproject.toml`
- **Tracking & Registry**: MLflow 3.x (local or managed) with Model Aliases
- **Data versioning**: DVC + Parquet/Polars
- **Orchestration**: Prefect
- **Serving**: FastAPI / LitServe (classical & PyTorch), vLLM / SGLang (LLMs)
- **Monitoring**: Scheduled Evidently 0.7+ HTML/JSON reports

### Medium Team (5–20)
- **Tracking**: MLflow 3.x (PostgreSQL + S3/GCS) or Weights & Biases
- **Data & Features**: DVC + lakeFS or Feast
- **Orchestration**: Dagster, Prefect, or Airflow
- **Serving**: BentoML, Ray Serve, NVIDIA Triton, vLLM / SGLang
- **Monitoring**: Evidently + Prometheus + Grafana + OpenTelemetry
- **CI/CD**: GitHub Actions with `uv` and automated metric/latency gates

### Large / Enterprise (20+)
- **Tracking**: Managed MLflow 3.x / Databricks / W&B Teams
- **Feature Store**: Tecton, Vertex AI Feature Store, or SageMaker Feature Store
- **Orchestration**: Kubeflow Pipelines, Vertex AI Pipelines, or Dagster
- **Serving**: KServe, vLLM/SGLang on Kubernetes with Gateway API, Triton, Vertex AI / SageMaker
- **Monitoring**: Arize AI, Fiddler, Evidently Cloud + OTel
