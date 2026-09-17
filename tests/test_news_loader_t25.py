"""T25 regression tests for news_loader (audit H7 / H8). No network: requests.get and time.sleep are faked.

Run: venv\Scripts\python.exe tests\test_news_loader_t25.py   (no pytest needed)
  1. a fetch interrupted after a partial save must NOT be served as a complete cache on the next call
  2. an NYT HTTP 429 must retry the same page, not skip it
"""
import sys
import tempfile
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import modules.news_loader as nl  # noqa: E402


class _Resp:
    def __init__(self, status=200, json=None, text=""):
        self.status_code, self._json, self.text, self.ok = status, json, text, status == 200
    def json(self):
        return self._json
    def raise_for_status(self):
        pass


def _patched(cache_dir, fake_get):
    saved = (nl._CACHE_DIR, nl.requests.get, nl.time.sleep)
    nl._CACHE_DIR, nl.requests.get, nl.time.sleep = cache_dir, fake_get, lambda *_: None
    return saved


def _restore(saved):
    nl._CACHE_DIR, nl.requests.get, nl.time.sleep = saved


def test_partial_edgar_cache_is_not_served_as_complete():
    n_filings, kill_at = 60, 55                       # partial save happens at 50; "kill" at 55
    blob = {"filings": {"recent": {
        "form": ["8-K"] * n_filings,
        "filingDate": [f"2020-01-{(i % 28) + 1:02d}" for i in range(n_filings)],
        "accessionNumber": [f"0000000000-20-{i:06d}" for i in range(n_filings)],
        "primaryDocument": [f"doc{i}.htm" for i in range(n_filings)],
    }, "files": []}}
    calls = {"text": 0, "cik": 0, "killed": False}

    def fake_get(url, **kw):
        if url.endswith("company_tickers.json"):
            calls["cik"] += 1
            return _Resp(json={"0": {"ticker": "TST", "cik_str": 1}})
        if "/submissions/" in url:
            return _Resp(json=blob)
        calls["text"] += 1
        if calls["text"] == kill_at and not calls["killed"]:
            calls["killed"] = True
            raise KeyboardInterrupt                   # simulates the ~3-minute background kill (once)
        return _Resp(text="<p>filing text</p>")

    with tempfile.TemporaryDirectory() as tmp:
        saved = _patched(tmp, fake_get)
        try:
            try:
                nl.fetch_edgar("TST")
            except KeyboardInterrupt:
                pass
            assert calls["text"] == kill_at
            calls["text"] = 0
            df = nl.fetch_edgar("TST")                # second call: must re-fetch, not return the partial
        finally:
            _restore(saved)
    assert calls["cik"] == 2, "second fetch_edgar() early-returned a partial cache as complete"
    assert len(df) == n_filings, f"got {len(df)} filings, expected {n_filings}"


def test_nyt_429_retries_same_page():
    pages = []
    state = {"first": True}

    def fake_get(url, params=None, **kw):
        page = params["page"]
        pages.append(page)
        if page == 0 and state["first"]:
            state["first"] = False
            return _Resp(status=429)
        docs = [{"pub_date": "2020-03-01T00:00:00+0000", "headline": {"main": "h"},
                 "web_url": "u", "lead_paragraph": "lp", "abstract": "ab"}] if page == 0 else []
        return _Resp(json={"response": {"docs": docs}})

    with tempfile.TemporaryDirectory() as tmp:
        saved = _patched(tmp, fake_get)
        try:
            df = nl.fetch_nyt("Test Co", "2020-01-01", "2020-12-31", ticker="TST", api_key="x")
        finally:
            _restore(saved)
    assert pages[:2] == [0, 0], f"page sequence {pages}: 429 page was not retried"
    assert len(df) == 1, f"expected the retried page's 1 article, got {len(df)}"


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print(f"PASS {name}")
            except Exception as e:
                failed += 1; print(f"FAIL {name}: {e!r}")
    sys.exit(1 if failed else 0)
