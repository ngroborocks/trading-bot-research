"""
train_module_04.py — TF-IDF + Logistic Regression on EDGAR 8-Ks (module_04).

The canonical text-classification baseline, and the "custom ML classifier"
deferred in Finding 02. Chosen over LDA because we want a *predictive directional
signal*, not topic exploration — and over transformers (01c) because a linear
model with class_weight='balanced' is far more robust at n=136 and can actually
predict the rare bearish class instead of collapsing to the majority.

Same labels (data/training/module_01c_labels.parquet) and temporal split
(train < 2016, eval 2016-2023) as module_01c, so the three approaches
(keywords 01a / transformers 01c / linear TF-IDF 04) are directly comparable.

Outputs models/tfidf_lr_04/model.joblib (vectorizer + classifier) and prints the
top bullish/bearish terms the model learned (data-driven keyword extraction).
No GPU needed — this is CPU sklearn.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix

LABELS_PATH = Path("data/training/module_01c_labels.parquet")
OUT_DIR = Path("models/tfidf_lr_04")
SPLIT_DATE = pd.Timestamp("2016-01-01")
LABEL_NAMES = ["bearish", "neutral", "bullish"]   # classes 0,1,2 (= label+1)


def main():
    df = pd.read_parquet(LABELS_PATH)
    df["published_at"] = pd.to_datetime(df["published_at"])
    df["y"] = df["label"].astype(int) + 1

    train = df[df["published_at"] < SPLIT_DATE]
    eval_ = df[df["published_at"] >= SPLIT_DATE]
    print(f"train (pre-2016): {len(train)}   eval (2016-2023): {len(eval_)}")

    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=5000, ngram_range=(1, 2),
                                  stop_words="english", min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0)),
    ])
    pipe.fit(train["full_text"], train["y"])

    pred = pipe.predict(eval_["full_text"])
    acc = accuracy_score(eval_["y"], pred)
    f1 = f1_score(eval_["y"], pred, average="macro", zero_division=0)
    cm = confusion_matrix(eval_["y"], pred, labels=[0, 1, 2])
    print(f"\neval accuracy={acc:.4f}  macro_f1={f1:.4f}")
    print("Confusion matrix (rows=true, cols=pred) [bearish,neutral,bullish]:")
    print(cm)

    # Data-driven keyword extraction: terms most pushing bearish vs bullish.
    vec = pipe.named_steps["tfidf"]
    clf = pipe.named_steps["clf"]
    terms = np.array(vec.get_feature_names_out())
    bear_coef = clf.coef_[0]    # class 0 = bearish
    bull_coef = clf.coef_[2]    # class 2 = bullish
    print("\nTop 12 BEARISH terms:", list(terms[np.argsort(bear_coef)[-12:]][::-1]))
    print("Top 12 BULLISH terms:", list(terms[np.argsort(bull_coef)[-12:]][::-1]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, OUT_DIR / "model.joblib")
    meta = {
        "model": "tfidf(5000,1-2gram)+logreg(balanced)",
        "n_train": len(train), "n_eval": len(eval_),
        "eval_accuracy": round(float(acc), 4), "eval_macro_f1": round(float(f1), 4),
        "confusion_matrix": cm.tolist(),
        "top_bearish": list(terms[np.argsort(bear_coef)[-12:]][::-1]),
        "top_bullish": list(terms[np.argsort(bull_coef)[-12:]][::-1]),
    }
    (OUT_DIR / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"\nSaved -> {OUT_DIR/'model.joblib'}")


if __name__ == "__main__":
    main()
