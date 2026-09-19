"""T25 regression test for create_training_data.py (audit C5). The Desktop snapshot crashed on a
non-existent `filing_text` column and wrote CSV; this repo already reads `full_text` and writes
Parquet (commit 4ae33d8). This pins that so it cannot regress.

Run: venv\Scripts\python.exe tests\test_create_training_data_t25.py   (reads caches only; writes nothing)
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from create_training_data import build_labels, OUT_PATH  # noqa: E402


def test_uses_full_text_and_parquet():
    assert OUT_PATH.suffix == ".parquet", OUT_PATH
    df = build_labels("AAPL")
    assert list(df.columns) == ["published_at", "price_date", "full_text", "forward_return", "label"], list(df.columns)
    assert (df["price_date"] > df["published_at"]).all(), "'now' price must be strictly after the filing date (T26)"
    assert len(df) > 0 and set(df["label"].unique()) <= {-1, 0, 1}
    assert df["published_at"].max() < __import__("pandas").Timestamp("2024-01-01")   # holdout-safe


if __name__ == "__main__":
    test_uses_full_text_and_parquet()
    print("PASS test_uses_full_text_and_parquet")
