"""pilot_scoring_agreement.py -- capped scoring-agreement pilot (2026-09-20). NOT a Finding.

Questions
  (1) Does scoring the FULL filing body (vs the 8,000-char window Finding 09's Claude scorer saw)
      change the bearish-prediction rate, on the filings where that window cut the most body?
  (2) Does an independent model family (via OpenRouter) reproduce Claude's scores or diverge?

Scope: ~25 in-sample filings (GE + AAPL, mixed periods): 20 with the largest cut fraction
(body text beyond the 8,000-char window) + 5 uncut controls. Three scorings of the SAME prompt
(copied verbatim from modules/strategies/long_term/module_01c_edgar_ml._score_claude):
  (a) F09 cache      data/news/edgar/{T}_01c_claude.parquet   (raw full_text[:8000], claude-sonnet-4-6)
  (b) full body      claude-sonnet-4-6, filing_body(text) with no cap   [Anthropic direct]
  (c) other families OpenRouter: openai/gpt-4o, google/gemini-2.5-pro     [needs OPENROUTER_API_KEY]
No backtest, no hold-out (all filings < 2024-01-01), no training code touched.

Usage (repo root):
    python experiments/pilots/pilot_scoring_agreement.py --estimate      # sample + cost table, NO API calls
    python experiments/pilots/pilot_scoring_agreement.py --run           # (b) + (c) if key present; hard cap $10
    python experiments/pilots/pilot_scoring_agreement.py --report
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from modules.edgar_text import filing_body  # noqa: E402
from modules.news_loader import _load_cache  # noqa: E402

OUT = Path(__file__).resolve().parent / "results"
SAMPLE = OUT / "pilot_sample.parquet"
SCORES = OUT / "pilot_scores.json"
HARD_CAP_USD = 10.0
WINDOW = 8000                      # what the F09 scorer saw: raw full_text[:8000]
CLAUDE_MODEL = "claude-sonnet-4-6"  # same model as F09 so (a) vs (b) isolates the text change
OPENROUTER_MODELS = ["openai/gpt-4o", "google/gemini-2.5-pro"]
# $/M tokens (input, output). Anthropic list price; OpenRouter from /api/v1/models on 2026-09-20.
PRICE = {"anthropic:" + CLAUDE_MODEL: (3.00, 15.00),
         "openrouter:openai/gpt-4o": (2.50, 10.00),
         "openrouter:google/gemini-2.5-pro": (1.25, 10.00)}
OUT_TOKENS = 80                    # observed F09 replies: brief reasoning + JSON (max_tokens=200)
THRESH = 0.1                       # strategy exit rule: composite < -0.1 -> bearish

SYSTEM = (   # verbatim copy of module_01c._score_claude's system text
    "You are a sell-side equity analyst. You read the text of a single "
    "SEC Form 8-K filing and estimate how the stock will move over the "
    "next ~30 trading days based ONLY on the filing's content (events, "
    "tone, risk language). Reason briefly, then output a JSON object "
    "exactly like {\"score\": <float -1..1>, \"reason\": \"<8 words>\"} "
    "where score = +1 strongly bullish, 0 neutral, -1 strongly bearish. "
    "Do not use any knowledge of what actually happened after the filing."
)
_ITEM = re.compile(r"\bItem\s+\d+(\.\d+)?\b", re.I)


def user_msg(text):
    return f"8-K filing text:\n\"\"\"\n{text}\n\"\"\""


def parse_score(raw):
    s = float(json.loads(raw[raw.find("{"):raw.rfind("}") + 1])["score"])
    return max(-1.0, min(1.0, s))


def est_tokens(text):
    return int(len(text) / 3.5) + 60          # conservative chars/token for legal English + prompt overhead


# ---------------------------------------------------------------- sample ----
def build_sample(seed=42):
    rows = []
    for t in ("GE", "AAPL"):
        f = _load_cache("edgar", t).copy()
        f["published_at"] = pd.to_datetime(f["published_at"])
        f = f.sort_values("published_at").reset_index(drop=True)          # same order _get_scores used
        a = pd.read_parquet(ROOT / "data/news/edgar" / f"{t}_01c_claude.parquet")
        assert len(a) == len(f) and (pd.to_datetime(a["published_at"]).values == f["published_at"].values).all()
        f["score_a"] = a["score"].values
        f = f[f["published_at"] < "2024-01-01"]
        raw = f["full_text"].fillna("")
        body = raw.apply(filing_body)
        off = raw.apply(lambda s: (m.start() if (m := _ITEM.search(s)) else 0))
        f["body_chars"] = body.str.len()
        f["window_body_chars"] = (WINDOW - off).clip(lower=0).where(f["body_chars"] > 0, 0)
        f["window_body_chars"] = np.minimum(f["window_body_chars"], f["body_chars"])
        f["cut_fraction"] = 1 - f["window_body_chars"] / f["body_chars"].replace(0, np.nan)
        f["cut_fraction"] = f["cut_fraction"].fillna(0.0)
        f["period"] = pd.cut(f["published_at"].dt.year, [0, 2009, 2016, 2023], labels=["<=2009", "2010-16", "2017-23"])
        rows.append(f)
    allf = pd.concat(rows, ignore_index=True)
    cut = allf[allf["cut_fraction"] > 0].copy()
    # stratified: per ticker x period, take the most-cut filings round-robin until 20
    picks = []
    for t in ("GE", "AAPL"):
        for per in ["<=2009", "2010-16", "2017-23"]:
            g = cut[(cut["ticker"] == t) & (cut["period"] == per)].sort_values("cut_fraction", ascending=False)
            picks.append(g.head(4))
    chosen = pd.concat(picks).sort_values("cut_fraction", ascending=False).head(20)
    if len(chosen) < 20:   # a ticker/period cell can be empty (AAPL: 91% of docs fit the window) -> top up by cut fraction
        rest = cut.drop(chosen.index).sort_values("cut_fraction", ascending=False)
        chosen = pd.concat([chosen, rest.head(20 - len(chosen))])
    chosen["stratum"] = "cut"
    pool = allf[(allf["cut_fraction"] == 0) & (allf["body_chars"] > 500)]
    ctrl = pd.concat([pool[pool.ticker == "GE"].sample(3, random_state=seed),
                      pool[pool.ticker == "AAPL"].sample(2, random_state=seed)]).copy()
    ctrl["stratum"] = "control"
    sample = pd.concat([chosen, ctrl]).sort_values(["stratum", "ticker", "published_at"]).reset_index(drop=True)
    sample["body"] = sample["full_text"].fillna("").apply(filing_body)
    sample["est_tokens_full"] = sample["body"].apply(lambda b: est_tokens(user_msg(b)) + est_tokens(SYSTEM))
    OUT.mkdir(exist_ok=True)
    sample.drop(columns=["full_text"]).to_parquet(SAMPLE, index=False)
    return sample


def cost_table(sample):
    tok_in = int(sample["est_tokens_full"].sum())
    tok_out = OUT_TOKENS * len(sample)
    lines, total = [], 0.0
    for key, (pi, po) in PRICE.items():
        c = tok_in * pi / 1e6 + tok_out * po / 1e6
        total += c
        lines.append((key, tok_in, tok_out, c))
    return lines, total


def print_estimate(sample):
    print(f"sample: {len(sample)} filings  | cut stratum {int((sample.stratum=='cut').sum())}, controls "
          f"{int((sample.stratum=='control').sum())} | GE {int((sample.ticker=='GE').sum())} / AAPL {int((sample.ticker=='AAPL').sum())}")
    print(sample.groupby(["stratum", "ticker", "period"], observed=True).size().to_string())
    print(f"cut fraction (cut stratum): min {sample.loc[sample.stratum=='cut','cut_fraction'].min():.2f} "
          f"median {sample.loc[sample.stratum=='cut','cut_fraction'].median():.2f} max {sample['cut_fraction'].max():.2f}; "
          f"body chars median {int(sample.body_chars.median())}, max {int(sample.body_chars.max())}")
    lines, total = cost_table(sample)
    print("\nCOST ESTIMATE (before any API call; input tokens ~ chars/3.5, output 80/reply):")
    print(f"  {'provider:model':40s} {'in tok':>8s} {'out tok':>8s} {'USD':>7s}")
    for key, ti, to, c in lines:
        print(f"  {key:40s} {ti:8d} {to:8d} {c:7.3f}")
    print(f"  {'TOTAL (all three)':40s} {'':8s} {'':8s} {total:7.3f}   hard cap {HARD_CAP_USD:.2f}")
    return total


# ------------------------------------------------------------------ run ----
def load_scores():
    return json.loads(SCORES.read_text()) if SCORES.exists() else {"spend_usd": {}, "rows": {}}


def save_scores(d):
    SCORES.write_text(json.dumps(d, indent=1))


def run(sample):
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    est_total = print_estimate(sample)
    assert est_total < HARD_CAP_USD, "estimate exceeds the hard cap -- stop and ask"
    d = load_scores()
    spent = lambda: sum(d["spend_usd"].values())

    # (b) full body via Anthropic direct, same model/prompt as F09
    import anthropic
    client = anthropic.Anthropic()
    pi, po = PRICE["anthropic:" + CLAUDE_MODEL]
    for i, r in sample.iterrows():
        key = f"{r.ticker}|{r.published_at.date()}|{r.url}"
        row = d["rows"].setdefault(key, {"ticker": r.ticker, "date": str(r.published_at.date()), "stratum": r.stratum,
                                          "cut_fraction": float(r.cut_fraction), "body_chars": int(r.body_chars),
                                          "score_a": float(r.score_a)})
        if "score_b" in row:
            continue
        if spent() > HARD_CAP_USD:
            raise SystemExit(f"spend {spent():.2f} > cap; stopping")
        try:
            msg = client.messages.create(
                model=CLAUDE_MODEL, max_tokens=200,
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": user_msg(r.body)}])
            raw = msg.content[0].text
            row["score_b"] = parse_score(raw); row["reason_b"] = raw[raw.find("{"):raw.rfind("}") + 1][:160]
            u = msg.usage
            cost = (u.input_tokens + getattr(u, "cache_creation_input_tokens", 0) * 1.25
                    + getattr(u, "cache_read_input_tokens", 0) * 0.1) * pi / 1e6 + u.output_tokens * po / 1e6
            row["tokens_b"] = [u.input_tokens, u.output_tokens]
        except Exception as e:
            row["score_b"] = None; row["error_b"] = f"{type(e).__name__}: {str(e)[:120]}"; cost = 0.0
        d["spend_usd"]["anthropic"] = d["spend_usd"].get("anthropic", 0.0) + cost
        save_scores(d)
        print(f"[b] {r.ticker} {r.published_at.date()} cut={r.cut_fraction:.2f} a={r.score_a:+.2f} b={row.get('score_b')}  spend ${spent():.3f}")

    # (c) OpenRouter, same prompt, other model families
    orkey = os.environ.get("OPENROUTER_API_KEY")
    if not orkey:
        print("\n[c] BLOCKED: OPENROUTER_API_KEY not in .env / environment. Add it and re-run --run "
              "(only the missing (c) calls are made; (b) is cached).")
        return d
    import requests
    for model in OPENROUTER_MODELS:
        pi, po = PRICE["openrouter:" + model]
        tag = "score_c_" + model.replace("/", "_").replace(".", "_").replace("-", "_")
        for i, r in sample.iterrows():
            key = f"{r.ticker}|{r.published_at.date()}|{r.url}"
            row = d["rows"][key]
            if tag in row:
                continue
            if spent() > HARD_CAP_USD:
                raise SystemExit(f"spend {spent():.2f} > cap; stopping")
            try:
                resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                                     headers={"Authorization": f"Bearer {orkey}"},
                                     json={"model": model, "max_tokens": 200,
                                           "messages": [{"role": "system", "content": SYSTEM},
                                                        {"role": "user", "content": user_msg(r.body)}]},
                                     timeout=120)
                j = resp.json()
                raw = j["choices"][0]["message"]["content"]
                row[tag] = parse_score(raw)
                u = j.get("usage", {})
                cost = u.get("prompt_tokens", 0) * pi / 1e6 + u.get("completion_tokens", 0) * po / 1e6
                row[tag + "_tokens"] = [u.get("prompt_tokens"), u.get("completion_tokens")]
            except Exception as e:
                row[tag] = None; row[tag + "_error"] = f"{type(e).__name__}: {str(e)[:120]}"; cost = 0.0
            d["spend_usd"][model] = d["spend_usd"].get(model, 0.0) + cost
            save_scores(d)
            print(f"[c:{model}] {r.ticker} {r.published_at.date()} -> {row.get(tag)}  spend ${spent():.3f}")
            time.sleep(0.5)
    return d


# --------------------------------------------------------------- report ----
def cls(s):
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return None
    return "bear" if s < -THRESH else "bull" if s > THRESH else "neutral"


def forward_labels():
    """3-class forward-30-bar labels per (ticker, date) from create_training_data.build_labels (read-only)."""
    from create_training_data import build_labels
    out = {}
    for t in ("GE", "AAPL"):
        try:
            lab = build_labels(t)
            for _, r in lab.iterrows():
                out[(t, str(pd.Timestamp(r.published_at).date()))] = {1: "bull", 0: "neutral", -1: "bear"}[int(r.label)]
        except Exception as e:
            print(f"labels {t}: {e}")
    return out


def report():
    from scipy.stats import spearmanr
    from sklearn.metrics import f1_score
    d = load_scores()
    df = pd.DataFrame(d["rows"].values())
    scorers = ["score_a", "score_b"] + [c for c in df.columns if c.startswith("score_c_") and not c.endswith(("_tokens", "_error"))]
    labs = forward_labels()
    df["label"] = [labs.get((t, dt)) for t, dt in zip(df.ticker, df.date)]
    print(f"\nPILOT REPORT -- {len(df)} filings; spend so far: " +
          ", ".join(f"{k} ${v:.3f}" for k, v in d["spend_usd"].items()) + f"  (cap ${HARD_CAP_USD:.0f})")
    print("\nbearish-prediction rate (score < -0.1) and class mix, by scorer:")
    print(f"  {'scorer':38s} {'n':>3s} {'bear':>6s} {'neut':>6s} {'bull':>6s} {'mean':>6s} | cut-stratum bear | control bear")
    for s in scorers:
        v = df[s].astype(float)
        c = v.apply(cls)
        cut_b = (df.loc[df.stratum == "cut", s].astype(float) < -THRESH).mean()
        ctl_b = (df.loc[df.stratum == "control", s].astype(float) < -THRESH).mean()
        print(f"  {s:38s} {v.notna().sum():3d} {(c=='bear').mean():6.2f} {(c=='neutral').mean():6.2f} {(c=='bull').mean():6.2f} {v.mean():+6.2f} | {cut_b:16.2f} | {ctl_b:12.2f}")
    print("\npairwise agreement (3-class at +/-0.1) and Spearman rho:")
    for i, s1 in enumerate(scorers):
        for s2 in scorers[i + 1:]:
            m = df[[s1, s2]].astype(float).dropna()
            if len(m) < 3:
                continue
            agree = (m[s1].apply(cls) == m[s2].apply(cls)).mean()
            rho, p = spearmanr(m[s1], m[s2])
            flips = ((m[s1] < -THRESH) != (m[s2] < -THRESH)).sum()
            print(f"  {s1:24s} vs {s2:32s} n={len(m):2d} class-agree={agree:.2f} rho={rho:+.2f} (p={p:.2f}) bearish-flag flips={flips}")
    print("\n(a) vs (b) on the cut stratum only (does the missing text matter?):")
    m = df[df.stratum == "cut"][["score_a", "score_b", "cut_fraction"]].astype(float).dropna()
    if len(m):
        print(f"  n={len(m)} mean|a-b|={ (m.score_a-m.score_b).abs().mean():.2f}  class-agree={(m.score_a.apply(cls)==m.score_b.apply(cls)).mean():.2f}  "
              f"rho(cut_fraction, |a-b|)={spearmanr(m.cut_fraction, (m.score_a-m.score_b).abs())[0]:+.2f}")
    lab = df.dropna(subset=["label"])
    if len(lab):
        print(f"\nmacro-F1 vs forward-30-bar label (n={len(lab)}; tiny sample, indicative only):")
        for s in scorers:
            v = lab[s].astype(float)
            ok = v.notna()
            if ok.sum() < 3:
                continue
            f1 = f1_score(lab.label[ok], v[ok].apply(cls), average="macro", zero_division=0)
            print(f"  {s:38s} macro-F1={f1:.3f}   label mix: {lab.label.value_counts().to_dict()}")
    print("\nper-filing:")
    cols = ["ticker", "date", "stratum", "cut_fraction", "body_chars", "label"] + scorers
    print(df[cols].to_string(index=False, float_format=lambda x: f"{x:+.2f}" if abs(x) <= 1 else f"{x:.0f}"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.estimate or a.run:
        sample = build_sample()
    if a.estimate:
        print_estimate(sample)
    if a.run:
        run(sample)
    if a.report:
        report()
