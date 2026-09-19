"""
train_module_01c.py — fine-tune a transformer classifier on labeled EDGAR 8-Ks.

Used for both module_01c submodules (same code, different base model):
    01c-i  : python train_module_01c.py ProsusAI/finbert        models/finbert_01c_v2    finbert
    01c-ii : python train_module_01c.py distilbert-base-uncased  models/distilbert_01c_v2 distilbert
  (v1 dirs = the F09 cover-page models; v2 = body text, T26)

Labels come from create_training_data.py (data/training/module_01c_labels.parquet):
    -1 bearish / 0 neutral / +1 bullish   (mapped to 0/1/2 for HuggingFace)

Methodology:
  - Text = filing BODY (modules/edgar_text.filing_body: from the first Item heading onward).
    Before T26 the tokenizer's 512-token window fell entirely on the SEC cover page, so the
    F09 models were trained on boilerplate (Finding 81). Labels: forward return measured from
    the first close strictly AFTER the filing date (create_training_data.py).
  - Temporal split: train on filings < 2016-01-01, evaluate on 2016-2023.
    This is an honest out-of-time test (no look-ahead) on AAPL's own filings.
  - Tiny, imbalanced data (~136 train / ~72 eval) -> we report macro-F1 and a
    confusion matrix, not just accuracy (majority-class baseline ~49%).

HARD RULE — all training on the 4070 Ti (cuda:1), never the 5090 (cuda:0):
  We mask the 5090 entirely with CUDA_VISIBLE_DEVICES=1 *before* importing torch,
  so the process physically cannot see cuda:0. Inside the process the 4070 Ti is
  the only visible device (it appears as cuda:0, but it IS the 4070 Ti).
"""

import os
import sys
import json
from pathlib import Path

# MUST be set before torch/transformers import their CUDA context.
os.environ["CUDA_VISIBLE_DEVICES"] = "1"          # 4070 Ti only; 5090 invisible
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    DataCollatorWithPadding,
    Trainer,
    TrainingArguments,
    set_seed,
)
from datasets import Dataset

from modules.edgar_text import filing_body

LABELS_PATH = Path("data/training/module_01c_labels.parquet")
SPLIT_DATE = pd.Timestamp("2016-01-01")
MAX_LEN = 512
SEED = 42
LABEL_NAMES = ["bearish", "neutral", "bullish"]   # index 0,1,2  <- label+1


def main(base_model: str, out_dir: str, run_name: str):
    set_seed(SEED)
    print(f"=== train_module_01c | base={base_model} | run={run_name} ===")
    print(f"visible CUDA device: "
          f"{torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'} "
          f"(masked to 4070 Ti via CUDA_VISIBLE_DEVICES=1)")

    if not LABELS_PATH.exists():
        raise FileNotFoundError(
            f"{LABELS_PATH} not found. Run: python create_training_data.py")

    df = pd.read_parquet(LABELS_PATH)
    df["published_at"] = pd.to_datetime(df["published_at"])
    df["labels"] = df["label"].astype(int) + 1     # {-1,0,1} -> {0,1,2}

    train_df = df[df["published_at"] < SPLIT_DATE].copy()
    eval_df = df[df["published_at"] >= SPLIT_DATE].copy()
    print(f"train (pre-2016): {len(train_df)}   eval (2016-2023): {len(eval_df)}")
    print("train label dist:", train_df["labels"].value_counts().sort_index().to_dict())
    print("eval  label dist:", eval_df["labels"].value_counts().sort_index().to_dict())

    tokenizer = AutoTokenizer.from_pretrained(base_model)

    def tok(batch):
        return tokenizer([filing_body(t) for t in batch["full_text"]],
                         truncation=True, max_length=MAX_LEN)

    keep = ["full_text", "labels"]
    train_ds = Dataset.from_pandas(train_df[keep], preserve_index=False).map(
        tok, batched=True, remove_columns=["full_text"])
    eval_ds = Dataset.from_pandas(eval_df[keep], preserve_index=False).map(
        tok, batched=True, remove_columns=["full_text"])

    model = AutoModelForSequenceClassification.from_pretrained(
        base_model, num_labels=3,
        id2label={i: n for i, n in enumerate(LABEL_NAMES)},
        label2id={n: i for i, n in enumerate(LABEL_NAMES)},
    )

    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        preds = np.argmax(logits, axis=-1)
        return {
            "accuracy": accuracy_score(labels, preds),
            "macro_f1": f1_score(labels, preds, average="macro", zero_division=0),
        }

    args = TrainingArguments(
        output_dir=out_dir,
        num_train_epochs=5,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=16,
        learning_rate=2e-5,
        weight_decay=0.01,
        warmup_ratio=0.1,
        logging_steps=5,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="macro_f1",
        greater_is_better=True,
        save_total_limit=1,
        seed=SEED,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=eval_ds,
        processing_class=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer),
        compute_metrics=compute_metrics,
    )

    trainer.train()

    metrics = trainer.evaluate()
    print("\nFinal eval metrics:", {k: round(v, 4) for k, v in metrics.items()
                                    if isinstance(v, float)})

    preds = np.argmax(trainer.predict(eval_ds).predictions, axis=-1)
    cm = confusion_matrix(eval_df["labels"], preds, labels=[0, 1, 2])
    print("Confusion matrix (rows=true, cols=pred) [bearish, neutral, bullish]:")
    print(cm)

    final_dir = Path(out_dir) / "final"
    model.save_pretrained(final_dir)
    tokenizer.save_pretrained(final_dir)
    meta = {
        "base_model": base_model,
        "run_name": run_name,
        "n_train": len(train_df),
        "n_eval": len(eval_df),
        "split_date": str(SPLIT_DATE.date()),
        "label_names": LABEL_NAMES,
        "eval_accuracy": round(float(metrics.get("eval_accuracy", float("nan"))), 4),
        "eval_macro_f1": round(float(metrics.get("eval_macro_f1", float("nan"))), 4),
        "confusion_matrix": cm.tolist(),
    }
    (final_dir / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"\nSaved model -> {final_dir}")
    print("metadata:", json.dumps(meta, indent=2))


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "ProsusAI/finbert"
    outd = sys.argv[2] if len(sys.argv) > 2 else "models/finbert_01c_v2"
    name = sys.argv[3] if len(sys.argv) > 3 else "finbert"
    main(base, outd, name)
