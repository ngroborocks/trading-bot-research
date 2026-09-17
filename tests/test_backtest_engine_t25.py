"""T25 regression tests for BacktestEngine (audit H1 / H2 / M1).

Run: venv\Scripts\python.exe tests\test_backtest_engine_t25.py   (no pytest needed)
  1. win_rate pairs each sell with its preceding buy(s) — a price move while flat is not a "win"
  2. the hold-out guard works on a tz-aware index (no TypeError; still raises ValueError on 2024+)
  3. plot_results places buy/sell markers at the trade's bar index, not its ordinal in the trade list
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from modules.backtest_engine import BacktestEngine  # noqa: E402


def _frame(closes, start="2020-01-01", tz=None):
    idx = pd.date_range(start, periods=len(closes), freq="D", tz=tz)
    return pd.DataFrame({"Close": closes}, index=idx)


def test_win_rate_counts_round_trips_only():
    # trip 1: buy @10, sell @8  -> loss ; flat while price falls 8 -> 5 (must NOT count as a win)
    # trip 2: buy @5,  sell @6  -> win  => win_rate = 1/2
    data = _frame([10, 8, 5, 6, 6])
    targets = {0: 100, 1: 0, 2: 100, 3: 0}
    eng = BacktestEngine().run(data, lambda h, i: targets.get(i, 0))
    assert len(eng.trades) == 4
    wr = eng.calculate_metrics()["win_rate"]
    assert abs(wr - 0.5) < 1e-9, f"win_rate={wr}, expected 0.5 (flat-period move counted as a trade?)"


def test_holdout_guard_handles_tz_aware_index():
    data = _frame([10, 11, 12], tz="UTC")
    BacktestEngine().run(data, lambda h, i: 0)                       # pre-2024 tz-aware: must not raise
    data_2024 = _frame([10, 11, 12], start="2024-01-02", tz="UTC")
    try:
        BacktestEngine().run(data_2024, lambda h, i: 0)
    except ValueError:
        pass                                                         # correct: hold-out guard fired
    else:
        raise AssertionError("hold-out guard did not fire on tz-aware 2024+ data")


def test_plot_markers_use_bar_index():
    data = _frame([10] * 10)
    targets = {5: 100, 8: 0}                                          # buy at bar 5, sell at bar 8
    eng = BacktestEngine().run(data, lambda h, i: targets.get(i, None))
    assert [t["date"] for t in eng.trades] == [data.index[5], data.index[8]]
    orig_show = plt.show
    try:
        plt.show = lambda *a, **k: None
        eng.plot_results("TEST")
        ax_price = plt.gcf().axes[1]
        buy_x, sell_x = (c.get_offsets()[:, 0].tolist() for c in ax_price.collections[:2])
    finally:
        plt.show = orig_show
        plt.close("all")
    assert buy_x == [5] and sell_x == [8], f"markers at buy={buy_x} sell={sell_x}; expected [5] / [8]"


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"PASS {name}")
            except Exception as e:
                failed += 1; print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failed else 0)
