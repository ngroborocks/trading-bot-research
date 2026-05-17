"""
module_01c Training Script
Fine-tune FinBERT on EDGAR filings labeled with forward returns.

Runs on NGC GPU or local GPU.
"""

import pandas as pd
import numpy as np
import torch
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments
from datasets import Dataset, DatasetDict
import json

print(f"GPU available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")

# ============================================================================
# Step 1: Load and prepare data
# ============================================================================

print("\n[1/4] Loading training data...")

# Load EDGAR filings
edgar_path = Path("data/news/edgar/AAPL.parquet")
if not edgar_path.exists():
    raise FileNotFoundError(f"EDGAR cache not found at {edgar_path}")

filings = pd.read_parquet(edgar_path)
print(f"Loaded {len(filings)} AAPL filings")

# Load price data
from modules.data_loader import load
aapl = load("AAPL")
print(f"Loaded {len(aapl)} price bars")

# Create labels: forward 30-day return
filings['filing_date'] = pd.to_datetime(filings['published_at'])
filings = filings.sort_values('filing_date').reset_index(drop=True)

labels = []
for idx, row in filings.iterrows():
    filing_date = row['filing_date']

    # Get prices after filing date
    prices_after = aapl[aapl.index >= filing_date]
    if len(prices_after) < 30:
        labels.append(None)
        continue

    price_now = prices_after.iloc[0]['Close']
    price_30d = prices_after.iloc[min(30, len(prices_after)-1)]['Close']

    forward_return = (price_30d - price_now) / price_now

    # Label: 1 if > 5%, 0 if between, -1 if < -5%
    if forward_return > 0.05:
        label = 1  # Bullish
    elif forward_return < -0.05:
        label = -1  # Bearish
    else:
        label = 0  # Neutral

    labels.append(label)

filings['label'] = labels

# Filter to labeled rows only
training_data = filings[['full_text', 'label']].dropna().copy()
training_data = training_data.rename(columns={'full_text': 'text'})

print(f"\nTraining data: {len(training_data)} labeled filings")
print(f"Label distribution:")
print(training_data['label'].value_counts().sort_index())

# ============================================================================
# Step 2: Load model and tokenizer
# ============================================================================

print("\n[2/4] Loading FinBERT model...")

model_name = "ProsusAI/finbert"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=3)

# Shift labels from {-1, 0, 1} to {0, 1, 2} for HF (which expects 0-indexed)
training_data['label'] = training_data['label'] + 1

# ============================================================================
# Step 3: Tokenize data
# ============================================================================

print("\n[3/4] Tokenizing filings...")

def tokenize_fn(batch):
    return tokenizer(
        batch['text'],
        truncation=True,
        max_length=512,
        padding='max_length'
    )

dataset = Dataset.from_pandas(training_data[['text', 'label']])
dataset = dataset.map(tokenize_fn, batched=True, remove_columns=['text'])

# Train/eval split
split_dataset = dataset.train_test_split(test_size=0.2, seed=42)

print(f"Training set: {len(split_dataset['train'])} samples")
print(f"Eval set: {len(split_dataset['test'])} samples")

# ============================================================================
# Step 4: Fine-tune
# ============================================================================

print("\n[4/4] Fine-tuning FinBERT...")

training_args = TrainingArguments(
    output_dir="./finbert_01c",
    num_train_epochs=3,
    per_device_train_batch_size=8,
    per_device_eval_batch_size=8,
    learning_rate=2e-5,
    weight_decay=0.01,
    warmup_steps=100,
    logging_steps=10,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="accuracy",
    push_to_hub=False,
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=split_dataset['train'],
    eval_dataset=split_dataset['test'],
)

trainer.train()

# ============================================================================
# Step 5: Save model
# ============================================================================

print("\nSaving fine-tuned model...")
model.save_pretrained("./finbert_01c/final")
tokenizer.save_pretrained("./finbert_01c/final")

# Save training metadata
metadata = {
    "model": "ProsusAI/finbert",
    "num_filings": len(training_data),
    "num_labels": 3,
    "label_names": ["Bearish (-1)", "Neutral (0)", "Bullish (1)"],
    "label_distribution": training_data['label'].value_counts().sort_index().to_dict(),
}

with open("./finbert_01c/final/metadata.json", "w") as f:
    json.dump(metadata, f, indent=2)

print(f"\n✓ Training complete!")
print(f"  Model saved to: ./finbert_01c/final")
print(f"  Metadata: {metadata}")
