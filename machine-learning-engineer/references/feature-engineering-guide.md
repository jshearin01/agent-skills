# Feature Engineering Guide

## Table of Contents
1. [Core Principles](#core-principles)
2. [Fast Tabular Processing (Polars & DuckDB)](#fast-tabular-processing-polars--duckdb)
3. [Numeric Features](#numeric-features)
4. [Categorical Features](#categorical-features)
5. [Text Features](#text-features)
6. [Datetime Features](#datetime-features)
7. [Missing Value Handling](#missing-value-handling)
8. [Outlier Treatment](#outlier-treatment)
9. [Feature Selection](#feature-selection)
10. [Feature Stores](#feature-stores)
11. [Anti-Patterns](#anti-patterns)

---

## Core Principles

1. **Fit on train, transform all** — Never let validation/test statistics leak into feature transformers.
2. **Encapsulate in Pipelines** — Use scikit-learn `Pipeline` / `ColumnTransformer` so training and serving execute identical code.
3. **Document every feature** — Name, definition, dtype, source table, and null semantics.
4. **Log feature statistics** — Persist distribution summaries to catch production drift early.
5. **Version your features** — Track transformations in Git and datasets in DVC or a feature store.

---

## Fast Tabular Processing (Polars & DuckDB)

For datasets > 500MB or complex joins/aggregations, **Polars** (lazy Rust-backed DataFrames) and **DuckDB** (in-process vectorized SQL over Parquet/CSV/S3) are 5–50× faster and far more memory-efficient than single-threaded pandas:

```python
import polars as pl
import duckdb

# Polars lazy pipeline (predicate & projection pushdown before reading Parquet)
features = (
    pl.scan_parquet("data/raw/transactions_*.parquet")
    .filter(pl.col("amount") > 0)
    .with_columns([
        pl.col("amount").log1p().alias("log_amount"),
        pl.col("timestamp").dt.hour().alias("hour"),
        pl.col("amount").mean().over("user_id").alias("user_avg_amount"),
    ])
    .collect()
)

# DuckDB SQL directly on Parquet files (zero-copy export to Polars/Arrow/pandas)
df = duckdb.sql("""
    SELECT user_id,
           COUNT(*) AS tx_count_30d,
           AVG(amount) AS avg_amount_30d
    FROM 'data/raw/transactions_*.parquet'
    WHERE event_ts >= CURRENT_TIMESTAMP - INTERVAL 30 DAY
    GROUP BY user_id
""").pl()
```

---

## Numeric Features

### Scaling

```python
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

# StandardScaler: zero mean, unit variance — linear models, SVMs, neural nets
# MinMaxScaler: [0, 1] range — bounded inputs
# RobustScaler: median/IQR — preferred when heavy outliers are present
# Tree models (XGBoost, LightGBM, CatBoost): scaling NOT required

scaler = RobustScaler()
X_train_scaled = scaler.fit_transform(X_train[numeric_cols])
X_val_scaled = scaler.transform(X_val[numeric_cols])  # Never fit on val/test!
```

### Transformations for Skewed Distributions

```python
import numpy as np
from sklearn.preprocessing import PowerTransformer, QuantileTransformer

# Log transform for right-skewed positive values (prices, counts)
X["log_price"] = np.log1p(X["price"])

# Yeo-Johnson works on any real value (generalizes Box-Cox)
pt = PowerTransformer(method="yeo-johnson")
X_transformed = pt.fit_transform(X[["skewed_feature"]])

# Quantile transform maps heavy-tailed features to normal/uniform
qt = QuantileTransformer(output_distribution="normal", n_quantiles=1000, random_state=42)
X_transformed = qt.fit_transform(X[["heavy_tailed"]])
```

### Binning & Interaction Features

```python
import pandas as pd
from sklearn.preprocessing import KBinsDiscretizer, PolynomialFeatures

kbd = KBinsDiscretizer(n_bins=10, encode="onehot-dense", strategy="quantile")
X_binned = kbd.fit_transform(X[["age"]])

# Domain-guided manual interactions (usually beat blind polynomial expansion)
X["price_per_sqft"] = X["price"] / (X["sqft"] + 1e-9)

poly = PolynomialFeatures(degree=2, interaction_only=True, include_bias=False)
X_interactions = poly.fit_transform(X[key_features])
```

---

## Categorical Features

### When to Use Each Encoding

| Encoding | Use Case | Cardinality |
|---|---|---|
| One-Hot Encoding | Linear models, neural nets | Low (< 15 categories) |
| Native Categorical Support | **LightGBM / CatBoost / XGBoost** (`enable_categorical=True`) | Low–High (often beats manual encoding!) |
| Native **`sklearn.preprocessing.TargetEncoder`** | Built-in cross-fitted target encoding (zero leakage!) | High (> 30 categories) |
| Ordinal Encoding | Ordered categories (`XS < S < M < L < XL`) | Any |
| Hashing Trick (`FeatureHasher`) | Online learning, massive dynamic vocabularies | Very High (10k+) |

```python
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, TargetEncoder

# One-Hot Encoding
ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False)

# Native scikit-learn TargetEncoder (built-in since sklearn 1.3; uses internal CV to prevent leakage)
te = TargetEncoder(target_type="binary", smooth="auto", cv=5, random_state=42)
X_train_te = te.fit_transform(X_train[["merchant_id", "city"]], y_train)
X_val_te = te.transform(X_val[["merchant_id", "city"]])

# Ordinal encoding for ordered categories
size_order = ["XS", "S", "M", "L", "XL"]
oe = OrdinalEncoder(categories=[size_order], handle_unknown="use_encoded_value", unknown_value=-1)
X["size_ordinal"] = oe.fit_transform(X[["size"]])
```

### Handling High Cardinality

```python
# Frequency-based capping: fit rare set on TRAIN only, map val/test to "OTHER"
def fit_frequent_categories(series: pd.Series, min_freq: float = 0.01) -> set:
    freq = series.value_counts(normalize=True)
    return set(freq[freq >= min_freq].index)

# Feature hashing: input_type="string" expects an iterable of iterables of strings!
# Passing 1D X["city"].values directly would hash individual characters — wrap each row as [val].
from sklearn.feature_extraction import FeatureHasher

fh = FeatureHasher(n_features=64, input_type="string")
city_tokens = [[str(v)] for v in X["city"].fillna("MISSING")]
X_hashed = fh.transform(city_tokens)
```

---

## Text Features

```python
from sklearn.feature_extraction.text import TfidfVectorizer

# Fast, strong classical baseline
tfidf = TfidfVectorizer(
    max_features=50000,
    ngram_range=(1, 2),
    sublinear_tf=True,
    strip_accents="unicode",
    min_df=3,
    max_df=0.9,
)
X_tfidf = tfidf.fit_transform(X_train["text"])

# Modern dense embeddings (replaces older mini models when GPU/compute allows)
from sentence_transformers import SentenceTransformer

# Lightweight fast option: "google/embeddinggemma-300m" or "all-MiniLM-L6-v2"
# High-accuracy retrieval/classification option: "Qwen/Qwen3-Embedding-0.6B"
encoder = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B")
embeddings = encoder.encode(X["text"].tolist(), batch_size=64, normalize_embeddings=True)
```

---

## Datetime Features

```python
import numpy as np
import pandas as pd

def extract_datetime_features(df: pd.DataFrame, col: str,
                               reference_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Extract standard calendar, cyclical, and recency features."""
    dt = pd.to_datetime(df[col])
    df[f"{col}_year"] = dt.dt.year
    df[f"{col}_month"] = dt.dt.month
    df[f"{col}_day"] = dt.dt.day
    df[f"{col}_dayofweek"] = dt.dt.dayofweek
    df[f"{col}_hour"] = dt.dt.hour
    df[f"{col}_is_weekend"] = (dt.dt.dayofweek >= 5).astype(int)
    df[f"{col}_quarter"] = dt.dt.quarter

    # Cyclical encoding avoids discontinuity between 23:00→00:00 and Dec→Jan
    df[f"{col}_hour_sin"] = np.sin(2 * np.pi * dt.dt.hour / 24)
    df[f"{col}_hour_cos"] = np.cos(2 * np.pi * dt.dt.hour / 24)
    df[f"{col}_month_sin"] = np.sin(2 * np.pi * dt.dt.month / 12)
    df[f"{col}_month_cos"] = np.cos(2 * np.pi * dt.dt.month / 12)

    # Recency relative to fixed domain epoch or train split start date
    ref = reference_date if reference_date is not None else dt.min()
    df[f"{col}_days_since_ref"] = (dt - ref).dt.days
    return df

# Lag & rolling features — ALWAYS shift(1) before rolling to prevent target leakage!
def add_lag_and_rolling(df: pd.DataFrame, target_col: str,
                        lags=(1, 7, 14, 30), windows=(7, 30), group_col=None):
    for lag in lags:
        if group_col:
            df[f"{target_col}_lag_{lag}"] = df.groupby(group_col)[target_col].shift(lag)
        else:
            df[f"{target_col}_lag_{lag}"] = df[target_col].shift(lag)
    for w in windows:
        if group_col:
            df[f"{target_col}_rolling_mean_{w}"] = df.groupby(group_col)[target_col].transform(
                lambda s: s.shift(1).rolling(w).mean()
            )
        else:
            df[f"{target_col}_rolling_mean_{w}"] = df[target_col].shift(1).rolling(w).mean()
    return df
```

---

## Missing Value Handling

```python
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import IterativeImputer, KNNImputer, SimpleImputer

# Simple imputation (add_indicator=True automatically appends missingness flags)
num_imputer = SimpleImputer(strategy="median", add_indicator=True)
cat_imputer = SimpleImputer(strategy="most_frequent")

# Multivariate (MICE) for MAR data
mice_imputer = IterativeImputer(random_state=42, max_iter=10)

# Note: XGBoost, LightGBM, and CatBoost handle NaN natively — often better than naive imputation!
```

---

## Outlier Treatment

```python
from scipy import stats
from sklearn.ensemble import IsolationForest

# Fit Winsorization quantiles on TRAIN only, apply to val/test
def fit_winsorize_bounds(series: pd.Series, lower: float = 0.01, upper: float = 0.99):
    return series.quantile(lower), series.quantile(upper)

low, high = fit_winsorize_bounds(X_train["income"])
X_train["clipped_income"] = X_train["income"].clip(low, high)
X_val["clipped_income"] = X_val["income"].clip(low, high)

# Isolation Forest for multivariate anomaly scoring
iso = IsolationForest(contamination=0.01, random_state=42)
X_train["is_outlier"] = iso.fit_predict(X_train[numeric_cols])  # -1 = outlier
```

---

## Feature Selection

```python
import numpy as np
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import (
    RFE, SelectFromModel, SelectKBest, VarianceThreshold, mutual_info_classif
)
from sklearn.linear_model import LogisticRegression

# 1. Remove near-zero variance features
vt = VarianceThreshold(threshold=0.01)
X_filtered = vt.fit_transform(X_train)

# 2. Univariate mutual information
selector = SelectKBest(mutual_info_classif, k=50)
X_selected = selector.fit_transform(X_train, y_train)

# 3. Model-based selection (L1 logistic regression or tree importance)
lasso = SelectFromModel(LogisticRegression(penalty="l1", C=0.1, solver="saga", max_iter=1000))
rf_selector = SelectFromModel(RandomForestClassifier(n_estimators=100, random_state=42), threshold="median")

# 4. Recursive Feature Elimination
rfe = RFE(estimator=RandomForestClassifier(random_state=42), n_features_to_select=30)
X_rfe = rfe.fit_transform(X_train, y_train)

# 5. SHAP-based feature importance (compatible with SHAP 0.45+ 3D arrays & legacy lists)
explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X_val)
if isinstance(shap_values, list):
    shap_values = shap_values[1]
elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
    shap_values = shap_values[:, :, 1]

feature_importance = np.abs(shap_values).mean(axis=0)
top_features = X_val.columns[np.argsort(-feature_importance)[:50]]
```

---

## Feature Stores

Use a feature store when multiple models share online + offline features:
- **Feast** (open source): Git-versioned feature definitions, works with DuckDB/BigQuery/Snowflake/Redis/Valkey
- **Tecton / Vertex AI Feature Store / SageMaker Feature Store**: Managed real-time + batch stores

```python
from feast import FeatureStore

store = FeatureStore(repo_path="feature_repo/")
training_df = store.get_historical_features(
    entity_df=entity_df,
    features=["driver_stats:conv_rate", "driver_stats:acc_rate"],
).to_df()

online_features = store.get_online_features(
    features=["driver_stats:conv_rate"],
    entity_rows=[{"driver_id": 1001}],
).to_dict()
```

---

## Anti-Patterns

| Anti-Pattern | Problem | Fix |
|---|---|---|
| Fitting scalers/encoders on all data | Data leakage | Fit only on train split inside a `Pipeline` |
| Naive target encoding without CV | Severe target leakage & overfitting | Use native `sklearn.preprocessing.TargetEncoder` |
| Passing 1D string Series to `FeatureHasher` | Hashes individual characters | Wrap each row as `[[str(v)] for v in series]` |
| Dropping rows with nulls indiscriminately | Biases sample and drops signal | Impute with `add_indicator=True` or use native tree NaN handling |
| Creating rolling features without `.shift(1)` | Future target leakage | Always `.shift(1)` before rolling aggregations |
| Computing quantiles/caps on train+test | Distribution leakage | Fit bounds on train and clip val/test with train bounds |
