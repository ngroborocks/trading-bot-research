"""T26 regression tests for the 8-K cover-page truncation (audit C1 / Finding 81).

Run: venv\Scripts\python.exe tests\test_edgar_text_t26.py   (no pytest; no model download)
  1. filing_body() drops the SEC cover page and starts at the first Item heading (HTML unescaped)
  2. module_01b's scorer hands the model the body, not the cover page
  3. on the real GE/AAPL caches an Item heading is found for >90% of in-sample filings
"""
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from modules.edgar_text import filing_body  # noqa: E402

COVER = ("UNITED STATES SECURITIES AND EXCHANGE COMMISSION Washington, D.C. 20549 FORM 8-K "
         "CURRENT REPORT Pursuant to Section 13 or 15(d) " * 20)
BODY = "Item 2.02 Results of Operations. The Company&#8217;s revenue fell 40% and it recorded a goodwill impairment."


def test_filing_body_starts_at_first_item_heading():
    out = filing_body(COVER + BODY)
    assert out.startswith("Item 2.02"), out[:80]
    assert "’s revenue" in out, "HTML entities must be unescaped"
    assert filing_body(COVER) == filing_body(COVER)[:] and filing_body(COVER).startswith("UNITED"), "no heading -> full text"
    assert filing_body("") == "" and filing_body(None) == ""
    assert filing_body("ITEM 5. Other Events. x").startswith("ITEM 5.")   # old-style headings


def test_module_01b_scores_the_body_not_the_cover():
    import modules.strategies.long_term.module_01b_edgar_finbert as m01b
    seen = {}

    def fake_pipe(text, **kw):
        seen["text"] = text
        return [{"label": "negative", "score": 0.9}]

    orig = m01b._finbert
    try:
        m01b._finbert = fake_pipe
        score = m01b._finbert_score(COVER + BODY)
    finally:
        m01b._finbert = orig
    assert score == -0.9
    assert seen["text"].startswith("Item 2.02"), "FinBERT was given the cover page: " + seen["text"][:60]


def test_real_caches_have_item_headings():
    for t in ("GE", "AAPL"):
        d = pd.read_parquet(REPO / "data" / "news" / "edgar" / f"{t}.parquet")
        d = d[pd.to_datetime(d["published_at"]) < "2024-01-01"]
        share = d["full_text"].apply(lambda s: filing_body(s).lower().startswith("item")).mean()
        assert share > 0.9, f"{t}: only {share:.0%} of filings start at an Item heading"


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"PASS {name}")
            except Exception as e:
                failed += 1; print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failed else 0)
