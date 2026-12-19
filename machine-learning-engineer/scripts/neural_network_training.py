#!/usr/bin/env python3
"""
Neural Network Training Script (PyTorch)
==========================================
Production-ready training loop for neural networks covering:
  - Tabular MLP, image CNN, and Hugging Face Transformer fine-tuning (ModernBERT / encoder)
  - Modern torch.amp mixed precision (bfloat16 without GradScaler, float16 with GradScaler)
  - Gradient clipping, early stopping, learning rate scheduling
  - MLflow 3.x experiment tracking
  - Safe checkpoint loading (weights_only=True)
  - TRL QLoRA fine-tuning with proper SFTConfig and unquantized bf16 merge

Usage:
    # Tabular MLP
    python neural_network_training.py --mode tabular

    # Fine-tune ModernBERT for text classification (supply --data dir with train.csv/val.csv or omit for demo)
    python neural_network_training.py --mode transformer --model answerdotai/ModernBERT-base

    # QLoRA fine-tuning of an LLM
    python neural_network_training.py --mode qlora --model Qwen/Qwen3-8B --data data/train.jsonl

Requirements:
    uv pip install torch torchvision transformers peft trl accelerate bitsandbytes
    uv pip install datasets evaluate mlflow scikit-learn pandas numpy safetensors
"""

import argparse
import logging
import time
import warnings
from pathlib import Path
from typing import Optional

import mlflow
import numpy as np
import torch
import torch.nn as nn
from torch.amp import GradScaler, autocast

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Device & Environment Setup
# ──────────────────────────────────────────────

def get_device() -> torch.device:
    """Return the best available compute device."""
    if torch.cuda.is_available():
        logger.info(f"Using CUDA: {torch.cuda.get_device_name(0)}")
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        logger.info("Using Apple Silicon MPS")
        return torch.device("mps")
    logger.info("Using CPU")
    return torch.device("cpu")


def get_amp_config(device: torch.device) -> tuple[bool, torch.dtype, bool]:
    """
    Return (use_amp, amp_dtype, use_grad_scaler).
    Prefer bfloat16 on Ampere+ GPUs and NEVER enable GradScaler with bfloat16.
    """
    if device.type != "cuda":
        return False, torch.float32, False
    if torch.cuda.is_bf16_supported():
        return True, torch.bfloat16, False
    return True, torch.float16, True


def seed_everything(seed: int = 42):
    """Set all random seeds for reproducibility."""
    import random
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


# ──────────────────────────────────────────────
# Model Architectures
# ──────────────────────────────────────────────

class MLP(nn.Module):
    """
    Production MLP for tabular data.
    Uses BatchNorm + GELU + Dropout + residual connections.
    """
    def __init__(self, input_dim: int, hidden_dims: list[int], output_dim: int,
                 dropout: float = 0.3):
        super().__init__()
        dims = [input_dim] + hidden_dims

        self.blocks = nn.ModuleList()
        for in_d, out_d in zip(dims[:-1], dims[1:]):
            self.blocks.append(nn.Sequential(
                nn.Linear(in_d, out_d),
                nn.BatchNorm1d(out_d),
                nn.GELU(),
                nn.Dropout(dropout),
            ))

        self.shortcuts = nn.ModuleList([
            nn.Linear(in_d, out_d, bias=False) if in_d != out_d else nn.Identity()
            for in_d, out_d in zip(dims[:-1], dims[1:])
        ])

        self.head = nn.Linear(hidden_dims[-1], output_dim)
        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.kaiming_normal_(m.weight, nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        for block, shortcut in zip(self.blocks, self.shortcuts):
            x = block(x) + shortcut(x)
        return self.head(x)


def build_image_classifier(num_classes: int, backbone: str = "resnet50",
                           pretrained: bool = True, freeze_layers: int = 0) -> nn.Module:
    """Image classifier with a pre-trained vision backbone."""
    import torchvision.models as models

    weights = "IMAGENET1K_V2" if pretrained else None
    model = getattr(models, backbone)(weights=weights)

    if freeze_layers > 0:
        layers = list(model.children())
        for layer in layers[:freeze_layers]:
            for param in layer.parameters():
                param.requires_grad = False

    if hasattr(model, "fc"):
        in_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(in_features, 512),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(512, num_classes),
        )
    elif hasattr(model, "classifier"):
        in_features = model.classifier[-1].in_features
        model.classifier[-1] = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(in_features, num_classes),
        )

    return model


# ──────────────────────────────────────────────
# Training Loop Components
# ──────────────────────────────────────────────

def _count_correct(logits: torch.Tensor, y: torch.Tensor) -> int:
    """Count correct predictions for multiclass or binary-logit (BCEWithLogitsLoss) outputs."""
    if logits.dim() > 1 and logits.size(1) > 1:
        return int((logits.argmax(dim=1) == y).sum().item())
    # Raw binary logits: sigmoid(0.0) == 0.5, so threshold logits at >= 0.0
    return int(((logits.squeeze(-1) >= 0.0).long() == y.long()).sum().item())


def train_epoch(model: nn.Module, loader, optimizer: torch.optim.Optimizer,
                criterion: nn.Module, scaler: GradScaler, device: torch.device,
                amp_dtype: torch.dtype = torch.bfloat16,
                grad_clip: float = 1.0, scheduler=None) -> tuple[float, float]:
    """One full training epoch with torch.amp mixed precision and gradient clipping."""
    model.train()
    use_amp = device.type == "cuda"
    total_loss, n_correct, n_total = 0.0, 0, 0

    for X, y in loader:
        X = X.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)

        optimizer.zero_grad(set_to_none=True)

        with autocast("cuda", dtype=amp_dtype, enabled=use_amp):
            logits = model(X)
            loss = criterion(logits, y)

        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        scaler.step(optimizer)
        scaler.update()

        if scheduler is not None and isinstance(scheduler, torch.optim.lr_scheduler.OneCycleLR):
            scheduler.step()

        total_loss += loss.item() * len(y)
        n_correct += _count_correct(logits, y)
        n_total += len(y)

    return total_loss / max(n_total, 1), n_correct / max(n_total, 1)


@torch.inference_mode()
def evaluate(model: nn.Module, loader, criterion: nn.Module,
             device: torch.device, amp_dtype: torch.dtype = torch.bfloat16) -> tuple[float, float]:
    """Evaluate the model without gradient tracking."""
    model.eval()
    use_amp = device.type == "cuda"
    total_loss, n_correct, n_total = 0.0, 0, 0

    for X, y in loader:
        X = X.to(device, non_blocking=True)
        y = y.to(device, non_blocking=True)

        with autocast("cuda", dtype=amp_dtype, enabled=use_amp):
            logits = model(X)
            loss = criterion(logits, y)

        total_loss += loss.item() * len(y)
        n_correct += _count_correct(logits, y)
        n_total += len(y)

    return total_loss / max(n_total, 1), n_correct / max(n_total, 1)


def run_training(
    model: nn.Module,
    train_loader,
    val_loader,
    optimizer: torch.optim.Optimizer,
    criterion: nn.Module,
    device: torch.device,
    n_epochs: int = 100,
    patience: int = 10,
    checkpoint_path: str = "best_model.pt",
    experiment_name: str = "neural-network-training",
    run_name: str = "run",
    scheduler=None,
    grad_clip: float = 1.0,
    log_interval: int = 1,
) -> nn.Module:
    """Full training orchestration with early stopping, MLflow logging, and safe checkpointing."""
    _, amp_dtype, use_scaler = get_amp_config(device)
    scaler = GradScaler("cuda", enabled=use_scaler)
    best_val_loss = float("inf")
    patience_counter = 0

    mlflow.set_experiment(experiment_name)
    with mlflow.start_run(run_name=run_name):
        mlflow.log_params({
            "n_epochs": n_epochs,
            "patience": patience,
            "optimizer": type(optimizer).__name__,
            "lr": optimizer.param_groups[0]["lr"],
            "grad_clip": grad_clip,
            "device": str(device),
            "amp_dtype": str(amp_dtype),
            "n_params": sum(p.numel() for p in model.parameters() if p.requires_grad),
        })

        for epoch in range(1, n_epochs + 1):
            t0 = time.time()

            train_loss, train_acc = train_epoch(
                model, train_loader, optimizer, criterion, scaler, device,
                amp_dtype=amp_dtype, grad_clip=grad_clip,
                scheduler=scheduler if isinstance(
                    scheduler, torch.optim.lr_scheduler.OneCycleLR
                ) else None,
            )
            val_loss, val_acc = evaluate(model, val_loader, criterion, device, amp_dtype=amp_dtype)

            if scheduler is not None and not isinstance(
                scheduler, torch.optim.lr_scheduler.OneCycleLR
            ):
                if isinstance(scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
                    scheduler.step(val_loss)
                else:
                    scheduler.step()

            current_lr = optimizer.param_groups[0]["lr"]
            epoch_time = time.time() - t0

            if epoch % log_interval == 0:
                logger.info(
                    f"Epoch {epoch:03d}/{n_epochs} | "
                    f"Train Loss: {train_loss:.4f} Acc: {train_acc:.4f} | "
                    f"Val Loss: {val_loss:.4f} Acc: {val_acc:.4f} | "
                    f"LR: {current_lr:.2e} | {epoch_time:.1f}s"
                )

            mlflow.log_metrics({
                "train_loss": train_loss, "train_acc": train_acc,
                "val_loss": val_loss, "val_acc": val_acc,
                "lr": current_lr, "epoch_time_s": epoch_time,
            }, step=epoch)

            if val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
                torch.save({
                    "epoch": int(epoch),
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "val_loss": float(val_loss),
                    "val_acc": float(val_acc),
                }, checkpoint_path)
                logger.info(f"  ✓ New best val_loss: {val_loss:.4f}")
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    logger.info(f"Early stopping triggered at epoch {epoch}")
                    break

        # Safe deserialization (weights_only=True)
        ckpt = torch.load(checkpoint_path, map_location=device, weights_only=True)
        model.load_state_dict(ckpt["model_state_dict"])
        logger.info(f"Best model: epoch {ckpt['epoch']}, val_loss={ckpt['val_loss']:.4f}")

        mlflow.pytorch.log_model(model, name="model")
        mlflow.log_artifact(checkpoint_path)

    return model


# ──────────────────────────────────────────────
# Transformer Fine-Tuning (Hugging Face)
# ──────────────────────────────────────────────

def finetune_transformer(
    model_name: str,
    train_df,
    val_df,
    text_col: str = "text",
    label_col: str = "label",
    num_labels: int = 2,
    num_epochs: int = 3,
    batch_size: int = 32,
    learning_rate: float = 3e-5,
    output_dir: str = "./transformer-output",
    use_lora: bool = False,
    lora_r: int = 16,
):
    """Fine-tune an encoder transformer (e.g., ModernBERT or DeBERTa-v3) for classification."""
    from datasets import Dataset
    import evaluate
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        Trainer,
        TrainingArguments,
    )

    logger.info(f"Loading tokenizer and model: {model_name}")
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    def tokenize_batch(batch):
        return tokenizer(
            batch[text_col],
            truncation=True,
            max_length=512,
        )

    train_hf = Dataset.from_pandas(train_df[[text_col, label_col]].reset_index(drop=True))
    val_hf = Dataset.from_pandas(val_df[[text_col, label_col]].reset_index(drop=True))
    train_tok = train_hf.map(tokenize_batch, batched=True, remove_columns=[text_col])
    val_tok = val_hf.map(tokenize_batch, batched=True, remove_columns=[text_col])
    train_tok = train_tok.rename_column(label_col, "labels")
    val_tok = val_tok.rename_column(label_col, "labels")

    model = AutoModelForSequenceClassification.from_pretrained(
        model_name, num_labels=num_labels
    )

    if use_lora:
        from peft import LoraConfig, TaskType, get_peft_model
        lora_config = LoraConfig(
            task_type=TaskType.SEQ_CLS,
            r=lora_r,
            lora_alpha=lora_r * 2,
            target_modules="all-linear",
            lora_dropout=0.1,
            bias="none",
        )
        model = get_peft_model(model, lora_config)
        model.print_trainable_parameters()

    accuracy = evaluate.load("accuracy")
    f1 = evaluate.load("f1")

    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        preds = logits.argmax(axis=-1)
        return {
            "accuracy": accuracy.compute(predictions=preds, references=labels)["accuracy"],
            "f1": f1.compute(predictions=preds, references=labels, average="weighted")["f1"],
        }

    use_bf16 = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=num_epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size * 2,
        learning_rate=learning_rate,
        warmup_ratio=0.06,
        weight_decay=0.01,
        bf16=use_bf16,
        fp16=torch.cuda.is_available() and not use_bf16,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        report_to="mlflow",
        logging_steps=50,
        dataloader_num_workers=2,
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_tok,
        eval_dataset=val_tok,
        processing_class=tokenizer,
        compute_metrics=compute_metrics,
    )

    logger.info("Starting fine-tuning...")
    trainer.train()
    final_dir = Path(output_dir) / "final"
    trainer.save_model(str(final_dir))
    tokenizer.save_pretrained(str(final_dir))
    logger.info(f"Model saved to {final_dir}")
    return model, tokenizer


# ──────────────────────────────────────────────
# QLoRA LLM Fine-Tuning (TRL SFTConfig + Safe bf16 Merge)
# ──────────────────────────────────────────────

def finetune_qlora(
    model_name: str,
    dataset_path: str,
    output_dir: str = "./qlora-output",
    lora_r: int = 16,
    lora_alpha: int = 16,
    num_epochs: int = 1,
    per_device_batch_size: int = 4,
    gradient_accumulation_steps: int = 8,
    max_length: int = 2048,
    learning_rate: float = 2e-4,
    merge_weights: bool = True,
):
    """
    QLoRA fine-tuning for LLMs with modern TRL SFTConfig.
    Avoids double-wrapping PEFT and reloads unquantized bf16 base weights before merging.
    """
    try:
        import bitsandbytes  # noqa: F401
        from datasets import load_dataset
        from peft import LoraConfig, PeftModel
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
        )
        from trl import SFTConfig, SFTTrainer
    except ImportError as e:
        raise ImportError(
            f"Missing dependency: {e}\n"
            "Run: uv pip install transformers peft trl bitsandbytes datasets"
        )

    logger.info(f"Loading {model_name} in 4-bit QLoRA mode...")

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=bnb_config,
        device_map="auto",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
    )
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    lora_config = LoraConfig(
        r=lora_r,
        lora_alpha=lora_alpha,
        target_modules="all-linear",
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        use_rslora=True,
    )

    dataset = load_dataset("json", data_files=dataset_path, split="train")

    # Modern TRL: dataset_text_field and max_length belong inside SFTConfig
    training_args = SFTConfig(
        output_dir=output_dir,
        num_train_epochs=num_epochs,
        per_device_train_batch_size=per_device_batch_size,
        gradient_accumulation_steps=gradient_accumulation_steps,
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        learning_rate=learning_rate,
        lr_scheduler_type="cosine",
        warmup_ratio=0.1,
        bf16=True,
        logging_steps=10,
        save_steps=100,
        dataset_text_field="text",
        max_length=max_length,
        packing=True,
        report_to="mlflow",
        optim="paged_adamw_32bit",
    )

    # Pass un-wrapped base model + peft_config (never double-wrap with get_peft_model)
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=dataset,
        processing_class=tokenizer,
        peft_config=lora_config,
    )

    logger.info("Starting QLoRA fine-tuning...")
    trainer.train()

    adapter_dir = str(Path(output_dir) / "adapter")
    trainer.save_model(adapter_dir)
    tokenizer.save_pretrained(adapter_dir)
    logger.info(f"LoRA adapter saved to {adapter_dir}")

    if merge_weights:
        # Release quantized model before reloading base in bf16/fp16 for a lossless merge
        del trainer, model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        logger.info("Reloading base model in bfloat16 and merging adapter...")
        base_model = AutoModelForCausalLM.from_pretrained(
            model_name,
            dtype=torch.bfloat16,
            device_map="auto",
        )
        merged = PeftModel.from_pretrained(base_model, adapter_dir).merge_and_unload()
        merged_dir = str(Path(output_dir) / "merged")
        merged.save_pretrained(merged_dir, safe_serialization=True)
        tokenizer.save_pretrained(merged_dir)
        logger.info(f"Merged safetensors model saved to {merged_dir}")
        return merged, tokenizer

    return adapter_dir, tokenizer


# ──────────────────────────────────────────────
# Tabular MLP Example
# ──────────────────────────────────────────────

def run_tabular_example(epochs: int = 100, lr: float = 1e-3, batch_size: int = 512):
    """Demo: Train an MLP on synthetic tabular data."""
    from sklearn.datasets import make_classification
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from torch.utils.data import DataLoader, TensorDataset

    seed_everything(42)
    device = get_device()

    X, y = make_classification(
        n_samples=20000, n_features=50, n_informative=30,
        n_redundant=10, random_state=42
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_val = scaler.transform(X_val)

    train_ds = TensorDataset(torch.as_tensor(X_train, dtype=torch.float32),
                             torch.as_tensor(y_train, dtype=torch.long))
    val_ds = TensorDataset(torch.as_tensor(X_val, dtype=torch.float32),
                           torch.as_tensor(y_val, dtype=torch.long))

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                              num_workers=2, pin_memory=device.type == "cuda")
    val_loader = DataLoader(val_ds, batch_size=batch_size * 2, shuffle=False,
                            num_workers=2, pin_memory=device.type == "cuda")

    model = MLP(input_dim=50, hidden_dims=[256, 256, 128], output_dim=2).to(device)
    logger.info(f"Model parameters: {sum(p.numel() for p in model.parameters()):,}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(epochs, 1), eta_min=1e-5)

    model = run_training(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        optimizer=optimizer,
        criterion=criterion,
        device=device,
        n_epochs=epochs,
        patience=15,
        scheduler=scheduler,
        experiment_name="tabular-mlp-demo",
        run_name="mlp-synthetic-v1",
    )

    logger.info("Training complete!")
    return model


# ──────────────────────────────────────────────
# CLI Entry Point
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Neural Network Training")
    parser.add_argument("--mode", choices=["tabular", "transformer", "qlora"],
                        default="tabular", help="Training mode")
    parser.add_argument("--model", default=None, help="Model ID (for transformer/qlora)")
    parser.add_argument("--data", default=None, help="Path to data directory (transformer) or JSONL (qlora)")
    parser.add_argument("--output", default="./output", help="Output directory")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--lr", type=float, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--tracking-uri", default="http://localhost:5000")
    parser.add_argument("--lora", action="store_true", help="Use LoRA (transformer mode)")
    parser.add_argument("--no-merge", action="store_true", help="Skip bf16 base+adapter merge in qlora mode")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    seed_everything(args.seed)
    mlflow.set_tracking_uri(args.tracking_uri)

    if args.mode == "tabular":
        logger.info("Running tabular MLP demo...")
        run_tabular_example(
            epochs=args.epochs or 100,
            lr=args.lr or 1e-3,
            batch_size=args.batch_size or 512,
        )

    elif args.mode == "transformer":
        import pandas as pd
        model_name = args.model or "answerdotai/ModernBERT-base"
        if not args.data:
            raise SystemExit(
                "Error: --data <dir> is required for --mode transformer "
                "(directory containing train.csv and val.csv with 'text' and 'label' columns)."
            )
        data_dir = Path(args.data)
        train_df = pd.read_csv(data_dir / "train.csv")
        val_df = pd.read_csv(data_dir / "val.csv")
        num_labels = int(train_df["label"].nunique())
        finetune_transformer(
            model_name=model_name,
            train_df=train_df,
            val_df=val_df,
            num_labels=num_labels,
            num_epochs=args.epochs or 3,
            batch_size=args.batch_size or 32,
            learning_rate=args.lr or 3e-5,
            output_dir=args.output,
            use_lora=args.lora,
        )

    elif args.mode == "qlora":
        model_name = args.model or "Qwen/Qwen3-8B"
        data_path = args.data or "data/train.jsonl"
        finetune_qlora(
            model_name=model_name,
            dataset_path=data_path,
            output_dir=args.output,
            num_epochs=args.epochs or 1,
            learning_rate=args.lr or 2e-4,
            per_device_batch_size=args.batch_size or 4,
            merge_weights=not args.no_merge,
        )


if __name__ == "__main__":
    main()
