"""T26 regression test for train_module_01c label/neuron alignment (audit C4). No model download.

Run: venv\Scripts\python.exe tests\test_train_labelmap_t26.py
  FinBERT's head is {0: positive, 1: negative, 2: neutral}; "bearish" must land on the NEGATIVE neuron.
  A fresh head (no sentiment labels) keeps bearish/neutral/bullish = 0/1/2.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from train_module_01c import label_index_order  # noqa: E402


def test_finbert_head_order_puts_bearish_on_negative_neuron():
    finbert = {0: "positive", 1: "negative", 2: "neutral"}          # ProsusAI/finbert config.id2label
    names = label_index_order(finbert)
    assert names == ["bullish", "bearish", "neutral"], names
    assert names.index("bearish") == 1 and names.index("bullish") == 0


def test_fresh_head_keeps_default_order():
    assert label_index_order({0: "LABEL_0", 1: "LABEL_1"}) == ["bearish", "neutral", "bullish"]
    assert label_index_order({}) == ["bearish", "neutral", "bullish"]


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"PASS {name}")
            except Exception as e:
                failed += 1; print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failed else 0)
