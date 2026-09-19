"""T26 regression tests for the medium audit items M3 / M6.

Run: venv\Scripts\python.exe tests\test_loader_engine_t26.py   (no pytest needed)
  1. news_loader._load_cache does not re-read parquet from disk on every call (usable in a bar loop),
     hands callers a private copy, and still sees a rewritten file
  2. BacktestEngine.calculate_metrics takes periods_per_year; the default (252) reproduces the old numbers
"""
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import modules.news_loader as nl  # noqa: E402
from modules.backtest_engine import BacktestEngine  # noqa: E402


def _rows(n):
    return pd.DataFrame({"source": ["edgar"] * n, "ticker": ["TST"] * n,
                         "published_at": pd.date_range("2020-01-01", periods=n),
                         "headline": ["h"] * n, "url": [f"u{i}" for i in range(n)], "full_text": ["t"] * n})


def test_load_cache_is_memoised_copy_and_invalidates_on_rewrite():
    with tempfile.TemporaryDirectory() as tmp:
        saved = nl._CACHE_DIR
        try:
            nl._CACHE_DIR = tmp
            nl._save_cache(_rows(3), "edgar", "TST")
            a = nl._load_cache("edgar", "TST")
            reads = {"n": 0}
            orig = pd.read_parquet
            pd.read_parquet = lambda *x, **k: (reads.__setitem__("n", reads["n"] + 1), orig(*x, **k))[1]
            try:
                for _ in range(50):
                    b = nl._load_cache("edgar", "TST")
            finally:
                pd.read_parquet = orig
            assert reads["n"] == 0, f"{reads['n']} disk reads in 50 calls (should be memoised)"
            b["headline"] = "mutated"
            assert (nl._load_cache("edgar", "TST")["headline"] == "h").all(), "caller mutation leaked into the cache"
            time.sleep(0.05)
            nl._save_cache(_rows(5), "edgar", "TST")
            assert len(nl._load_cache("edgar", "TST")) == 5, "rewritten cache file not picked up"
        finally:
            nl._CACHE_DIR = saved


def test_periods_per_year_param():
    data = pd.DataFrame({"Close": [10, 11, 10, 12, 13, 12, 14, 15]},
                        index=pd.date_range("2020-01-01", periods=8, freq="D"))
    eng = BacktestEngine().run(data, lambda h, i: 100 if i < 7 else 0)   # one round trip -> win_rate not NaN
    m_default = eng.calculate_metrics()
    m_252 = eng.calculate_metrics(periods_per_year=252)
    m_1min = eng.calculate_metrics(periods_per_year=252 * 390)
    assert m_default == m_252
    assert m_1min["sharpe_ratio"] != m_252["sharpe_ratio"] and m_1min["annualised_return"] != m_252["annualised_return"]
    assert m_1min["total_return"] == m_252["total_return"] and m_1min["max_drawdown"] == m_252["max_drawdown"]


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"PASS {name}")
            except Exception as e:
                failed += 1; print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failed else 0)
