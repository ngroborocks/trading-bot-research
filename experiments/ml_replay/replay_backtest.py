"""
replay_backtest.py -- event-driven ("replay") backtest of the FinBERT EDGAR strategy at a
chosen replay speed, plus a compute-vs-model diagnosis.

How it differs from the existing backtests (modules/strategies/long_term/*)
  * Signals are computed ONLINE while the bar loop advances: a filing is scored the first
    time the strategy sees a bar after its publication date (event-driven), and the model's
    latency for every decision is logged.
  * The model's compute per filing is set by `speed` (see paced_finbert.py):
    speed=1.0 = one 512-token window (what module_01b does), speed=0.05 = 20 windows.
  * Everything else -- fills, costs, fixed-share position sizing, the filing-frequency
    spike detector and the "exit when composite < -0.1" rule -- is IDENTICAL to
    module_01a/01b.  This is checked by pushing module_01a's keyword scorer through the
    online path and asserting the metrics equal module_01a's exactly.

Diagnosis
  * compute: per-filing latency (GPU and CPU) vs the real budget of one trading day.
  * model:   Spearman correlation between each per-filing score and the forward 30-bar
             return, compared with the keyword score; plus how many exit days each signal
             component (sentiment vs frequency spike) is responsible for.

Run from the project root with a venv that has torch + transformers:
    python experiments/ml_replay/replay_backtest.py --tickers GE AAPL --speeds 1.0 0.05
"""

import argparse
import json
import os
import sys
import time
from bisect import bisect_left
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "1")  # RTX 4070 Ti only -- the 5090 is reserved
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.news_loader import _load_cache
from modules.strategies.long_term.module_01a_edgar_algo import (_build_signal_table, _keyword_score,
                                                                make_strategy)

RESULTS = Path(__file__).resolve().parent / "results"
DAY_NS = 86_400 * 10**9


def make_online_strategy(filings, data, score_fn, log, lookback_days=30, spike_threshold=1.5,
                         initial_capital=100_000.0, capital_fraction=0.95):
    """Strategy closure for BacktestEngine that scores filings lazily as bars arrive.

    Reproduces module_01a._build_signal_table bar by bar: trailing-window filing count and
    mean score over filings with window_start <= published_at < date, a frequency z-score
    against the expanding mean/std (ddof=1) of PREVIOUS days' counts, and the exit rule.
    """
    filings = filings.sort_values("published_at", kind="stable").reset_index(drop=True)
    pub_ns = filings["published_at"].to_numpy(dtype="datetime64[ns]").astype("int64")
    texts = filings["full_text"].fillna("").tolist()
    scores = []                                   # scores[i] for filings already public
    n_prev, sum_prev, sumsq_prev = 0, 0.0, 0.0    # baseline of previous days' counts
    bars_done = 0
    days = []                                     # (sentiment, freq) per strategy call
    neutral_position = max(1, int(initial_capital * capital_fraction / float(data["Close"].iloc[0])))

    def step(date_ns):
        nonlocal n_prev, sum_prev, sumsq_prev
        while len(scores) < len(pub_ns) and pub_ns[len(scores)] < date_ns:   # new event
            i = len(scores)
            r = score_fn(texts[i])
            scores.append(r["score"])
            log.append({"filing_idx": i, "published_at": str(filings["published_at"].iloc[i].date()),
                        "decision_bar": str(pd.Timestamp(date_ns).date()), **r})
        lo = bisect_left(pub_ns, date_ns - lookback_days * DAY_NS, 0, len(scores))
        count = len(scores) - lo
        sent = float(np.mean(scores[lo:])) if count else 0.0
        if n_prev == 0:
            mean, std = 0.0, 1.0
        else:
            mean = sum_prev / n_prev
            var = (sumsq_prev - n_prev * mean * mean) / (n_prev - 1) if n_prev > 1 else float("nan")
            std = 1.0 if (np.isnan(var) or var <= 0) else float(np.sqrt(var))
        freq = -1.0 if (count - mean) / std > spike_threshold else 0.0
        n_prev, sum_prev, sumsq_prev = n_prev + 1, sum_prev + count, sumsq_prev + count * count
        return sent, freq

    def strategy(history, idx):
        nonlocal bars_done
        sent, freq = 0.0, 0.0
        # fold in any bars the engine skipped (warm-up) so the baseline matches the table version
        for d in history.index[bars_done:]:
            sent, freq = step(d.value)
        bars_done = len(history)
        days.append((sent, freq))
        return 0 if sent + freq < -0.1 else neutral_position

    strategy.days = days
    return strategy


def run(data, strategy, warmup=30):
    eng = BacktestEngine()
    t0 = time.perf_counter()
    eng.run(data, strategy, warmup_periods=warmup)
    m = eng.calculate_metrics()
    m = {k: (None if isinstance(v, float) and np.isnan(v) else float(v)) for k, v in m.items()}
    m["wall_s"] = round(time.perf_counter() - t0, 1)
    return m


def exit_breakdown(days):
    """How many post-warm-up days were exits, and which component caused them."""
    d = np.array(days) if days else np.zeros((0, 2))
    if not len(d):
        return {"days": 0}
    exits = (d[:, 0] + d[:, 1]) < -0.1
    return {
        "days": int(len(d)),
        "exit_days": int(exits.sum()),
        "exit_days_freq_spike": int((exits & (d[:, 1] < 0)).sum()),
        "exit_days_sentiment_only": int((exits & (d[:, 1] == 0)).sum()),
        "sentiment_mean": round(float(d[:, 0].mean()), 4),
    }


def forward_returns(filings, data, horizon=30):
    """Forward return from the first bar AFTER publication (the bar the strategy acts on)."""
    closes = data["Close"].to_numpy(dtype=float)
    idx_ns = data.index.to_numpy(dtype="datetime64[ns]").astype("int64")
    out = []
    for ts in filings["published_at"]:
        i = int(np.searchsorted(idx_ns, ts.value, side="right"))
        out.append(closes[i + horizon] / closes[i] - 1 if i + horizon < len(closes) else np.nan)
    return np.array(out)


def signal_quality(per_filing, fwd):
    """Spearman rho of each score column vs forward return (filings that have both)."""
    res = {}
    for col in [c for c in per_filing.columns if c.startswith("score_")]:
        s = per_filing[col].to_numpy(dtype=float)
        ok = ~np.isnan(s) & ~np.isnan(fwd)
        n = int(ok.sum())
        if n < 10 or np.std(s[ok]) == 0:
            res[col] = {"n": n, "rho": None, "p": None,
                        "note": "too few" if n < 10 else "constant score"}
            continue
        rho, p = spearmanr(s[ok], fwd[ok])
        neg = s[ok] < 0
        res[col] = {"n": n, "rho": round(float(rho), 4), "p": round(float(p), 4),
                    "n_negative": int(neg.sum()),
                    "mean_fwd_when_negative": round(float(fwd[ok][neg].mean()), 4) if neg.any() else None,
                    "mean_fwd_when_nonneg": round(float(fwd[ok][~neg].mean()), 4) if (~neg).any() else None}
    return res


def pad(values, n):
    return list(values) + [np.nan] * (n - len(values))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", default=["GE", "AAPL"])
    ap.add_argument("--speeds", nargs="+", type=float, default=[1.0, 0.05])
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--cpu-sample", type=int, default=20,
                    help="filings to time on CPU at the slowest speed (0 = skip)")
    ap.add_argument("--filings-dir", default=None,
                    help="P-E1: read {ticker}.parquet (same schema, alternative full_text e.g. EX-99 "
                         "exhibits) from this dir instead of the data/news/edgar cache")
    ap.add_argument("--tag", default="", help="suffix for output files, e.g. 'exhibits'")
    args = ap.parse_args()
    suffix = f"_{args.tag}" if args.tag else ""
    results_path = RESULTS / f"replay_results{suffix}.json"

    import torch
    device = args.device if (args.device == "cpu" or torch.cuda.is_available()) else "cpu"
    from paced_finbert import PacedFinBERT

    RESULTS.mkdir(exist_ok=True)
    out = {"device": device, "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
           "speeds": args.speeds, "filings_dir": args.filings_dir, "tickers": {}}
    if args.tag and results_path.exists():   # per-ticker invocations merge into one tagged file
        out["tickers"] = json.loads(results_path.read_text()).get("tickers", {})
    model = None
    keys = ["total_return", "sharpe_ratio", "max_drawdown", "num_trades", "final_equity"]

    for ticker in args.tickers:
        data = load(ticker)
        if args.filings_dir:
            filings = pd.read_parquet(Path(args.filings_dir) / f"{ticker}.parquet")
        else:
            filings = _load_cache("edgar", ticker).copy()
        filings["published_at"] = pd.to_datetime(filings["published_at"])
        filings["full_text"] = filings["full_text"].fillna("")
        filings = filings.sort_values("published_at").reset_index(drop=True)
        n = len(filings)
        if model is None:
            calib = filings.loc[filings["full_text"].str.len() > 0, "full_text"].iloc[0]
            model = PacedFinBERT(device, calib_text=calib)
            out["window_latency_ms"] = round(model.window_latency_s * 1000, 2)
            print(f"[replay] {device}: one 512-token window = {model.window_latency_s*1000:.1f} ms")
        res = {"bars": len(data), "filings": n, "runs": {}}
        per_filing = filings[["published_at"]].copy()

        # references
        bh = max(1, int(100_000 * 0.95 / float(data["Close"].iloc[0])))
        res["runs"]["buy_hold"] = run(data, lambda h, i: bh, warmup=0)
        res["runs"]["01a_keyword_table"] = run(data, make_strategy(ticker, data))

        # validation: keyword scorer through the online path must equal module_01a exactly
        log = []
        strat = make_online_strategy(filings, data, lambda t: {"score": _keyword_score(t)}, log)
        m = run(data, strat)
        m["exits"] = exit_breakdown(strat.days)
        res["runs"]["01a_keyword_online"] = m
        per_filing["score_keyword"] = pad([r["score"] for r in log], n)
        same = all(abs(m[k] - res["runs"]["01a_keyword_table"][k]) < 1e-9 for k in keys)
        # stronger check: per-bar sentiment and freq signals must equal module_01a's table
        table = _build_signal_table(filings, data.index, 30, 1.5).iloc[30:]
        days = np.array(strat.days)
        same &= bool(np.allclose(days[:, 0], table["kw_signal"].to_numpy(), atol=1e-12)
                     and np.array_equal(days[:, 1], table["freq_signal"].to_numpy()))
        if args.filings_dir:   # different text than module_01a's cache: equality is not expected
            same = "n/a (alternative text)"
        res["online_path_matches_module_01a"] = same
        print(f"[replay] {ticker}: online keyword path == module_01a table path: {same}")
        if same is False:
            print("   table :", {k: res["runs"]["01a_keyword_table"][k] for k in keys})
            print("   online:", {k: m[k] for k in keys})

        # frequency-spike only (sentiment forced to 0) == what module_01b effectively ran
        strat = make_online_strategy(filings, data, lambda t: {"score": 0.0}, [])
        m = run(data, strat)
        m["exits"] = exit_breakdown(strat.days)
        res["runs"]["freq_only_(module_01b_as_cached)"] = m

        # FinBERT at each replay speed
        for speed in args.speeds:
            log = []
            strat = make_online_strategy(filings, data, lambda t, s=speed: model.score(t, s), log)
            m = run(data, strat)
            m["exits"] = exit_breakdown(strat.days)
            lat = np.array([r["latency_s"] for r in log])
            nw = np.array([r["n_windows"] for r in log])
            nt = np.array([r["n_total"] for r in log])
            m["compute"] = {
                "filings_scored": int(len(log)),
                "windows_allowed": max(1, int(round(1 / speed))),
                "mean_windows_scored": round(float(nw.mean()), 2),
                "mean_windows_in_filing": round(float(nt.mean()), 2),
                "share_of_filing_read": round(float((nw / np.maximum(nt, 1)).mean()), 3),
                "filings_fully_read": int((nw >= nt).sum()),
                "latency_per_filing_ms": {"mean": round(float(lat.mean() * 1000), 2),
                                          "max": round(float(lat.max() * 1000), 2)},
                "total_model_time_s": round(float(lat.sum()), 2),
                "decision_budget_s_daily_bars": 6.5 * 3600,
            }
            tag = f"finbert_speed_{speed:g}"
            res["runs"][tag] = m
            per_filing[f"score_{tag}"] = pad([r["score"] for r in log], n)
            per_filing[f"score_legacy_rule_speed_{speed:g}"] = pad([r["legacy_score"] for r in log], n)
            print(f"[replay] {ticker} FinBERT speed={speed:g}: ret={m['total_return']:.2f} "
                  f"dd={m['max_drawdown']:.4f} trades={m['num_trades']} "
                  f"windows/filing={m['compute']['mean_windows_scored']} "
                  f"latency={m['compute']['latency_per_filing_ms']['mean']} ms")

        fwd = forward_returns(filings, data)
        per_filing["fwd_30bar_return"] = fwd
        res["signal_quality_vs_fwd_30bar_return"] = signal_quality(per_filing, fwd)
        if args.filings_dir and "has_exhibit" in filings:
            per_filing["has_exhibit"] = filings["has_exhibit"].to_numpy()
            res["exhibit_coverage"] = round(float(filings["has_exhibit"].mean()), 3)
        per_filing.to_parquet(RESULTS / f"{ticker}_per_filing_scores{suffix}.parquet", index=False)
        out["tickers"][ticker] = res

    if args.cpu_sample and device != "cpu":
        cpu = PacedFinBERT("cpu", calib_text=filings["full_text"].iloc[0])
        slow = min(args.speeds)
        t0 = time.perf_counter()
        lat = [cpu.score(t, slow)["latency_s"] for t in filings["full_text"].iloc[:args.cpu_sample]]
        out["cpu_timing"] = {"filings": len(lat), "speed": slow,
                             "window_latency_ms": round(cpu.window_latency_s * 1000, 1),
                             "latency_per_filing_ms_mean": round(float(np.mean(lat)) * 1000, 1),
                             "wall_s": round(time.perf_counter() - t0, 1)}
        print(f"[replay] CPU timing: {out['cpu_timing']}")

    results_path.write_text(json.dumps(out, indent=2))
    print(f"[replay] wrote {results_path}")


if __name__ == "__main__":
    main()
