"""T25 regression test for run_ge_backtest.py (audit H9): the 2018-2019 collapse comparison must be
printed even though 2018-01-01 is a market holiday and not in the GE index.

Run: venv\Scripts\python.exe tests\test_run_ge_backtest_t25.py   (~30 s: two GE backtests, in-sample only)
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_collapse_block_is_printed():
    out = subprocess.run([sys.executable, "run_ge_backtest.py"], cwd=REPO,
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "2018-2019 Collapse Period" in out.stdout, \
        "collapse block skipped (collapse_start not in index?)\n" + out.stdout[-1500:]
    line = next(l for l in out.stdout.splitlines() if "Buy-and-Hold return:" in l)
    print("   ", line.strip())


if __name__ == "__main__":
    test_collapse_block_is_printed()
    print("PASS test_collapse_block_is_printed")
