"""T26 regression tests for features_loader (audit H5 / H6). No network.

Run: venv\Scripts\python.exe tests\test_features_loader_t26.py   (no pytest needed)
  1. quarterly fundamentals become known only after a filing lag, not on the period-end date
  2. no point-in-time `.info` snapshot ratio is broadcast over history
  3. EDGAR rows contribute their filing text to sent_score, not the "8-K: <accession>" headline
"""
import sys
import tempfile
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import modules.features_loader as fl  # noqa: E402
import modules.news_loader as nl  # noqa: E402


def test_fundamentals_are_lagged_to_filing_date():
    daily = pd.date_range("2020-01-01", "2020-06-30", freq="B")
    fund = pd.DataFrame({"fund_inc_x": [1.0]}, index=pd.to_datetime(["2020-03-31"]))  # Q1 period end
    out = fl._align_fundamentals(fund, daily)
    assert pd.isna(out.loc["2020-04-01", "fund_inc_x"]), "Q1 statement visible the day after period end (look-ahead)"
    first_known = out["fund_inc_x"].first_valid_index()
    assert first_known >= pd.Timestamp("2020-03-31") + pd.Timedelta(days=fl._FILING_LAG_DAYS), first_known
    assert out.loc["2020-06-30", "fund_inc_x"] == 1.0


def test_no_snapshot_ratios_in_fundamentals_source():
    src = (REPO / "modules" / "features_loader.py").read_text(encoding="utf-8")
    assert "trailingPE" not in src and "t.info" not in src, "point-in-time .info ratios must not be broadcast over history"


def test_edgar_sentiment_uses_filing_text():
    daily = pd.date_range("2020-01-01", "2020-01-10", freq="B")
    edgar = pd.DataFrame({
        "source": ["edgar"], "ticker": ["TST"],
        "published_at": [pd.Timestamp("2020-01-06")],
        "headline": ["8-K: 0000000000-20-000001"],          # what the real cache holds
        "url": ["u"],
        "full_text": ["Item 2.02 The company reported a terrible loss, a goodwill impairment and a going concern warning."],
    })
    with tempfile.TemporaryDirectory() as tmp:
        saved = nl._CACHE_DIR
        try:
            nl._CACHE_DIR = tmp
            nl._save_cache(edgar, "edgar", "TST")
            sent = fl._load_sentiment("TST", daily)
        finally:
            nl._CACHE_DIR = saved
    score = sent.loc["2020-01-06", "sent_score"]
    assert score < -0.3, f"EDGAR sentiment {score} — VADER was run on the '8-K: accession' headline, not the text"


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"PASS {name}")
            except Exception as e:
                failed += 1; print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failed else 0)
