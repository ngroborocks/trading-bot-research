"""
agents.py — the six specialized agents (Phase C), built on base_agent.Agent.

Each agent pairs a Claude system prompt (its role/expertise) with a `state_fn`
that summarizes ONLY the data it is allowed to see at bar idx (no look-ahead).
The meta-agent sees the other agents' latest decisions and makes the final call.

These are compared against their algorithmic equivalents in Phase C3:
    agent_edgar    vs module_01a       agent_momentum vs module_02a
    agent_news     vs module_09        agent_press    vs module_08
    agent_intraday vs module_05        agent_meta     vs any single strategy

Results are BLOCKED on a real ANTHROPIC_API_KEY; the architecture is ready to run.
"""

import numpy as np
import pandas as pd

from modules.agents.base_agent import Agent
from modules.strategies.long_term.module_01a_edgar_algo import _build_signal_table as _edgar_sig, _keyword_score
from modules.news_loader import _load_cache


# --- state summarizers (look-ahead-free: use only history up to idx) -----------

def state_price(history, idx):
    c = history["Close"]
    r1m = c.iloc[-1] / c.iloc[-21] - 1 if len(c) > 21 else 0.0
    r6m = c.iloc[-1] / c.iloc[-126] - 1 if len(c) > 126 else 0.0
    r12m = c.iloc[-1] / c.iloc[-252] - 1 if len(c) > 252 else 0.0
    ma50 = c.iloc[-50:].mean() if len(c) > 50 else c.mean()
    ma200 = c.iloc[-200:].mean() if len(c) > 200 else c.mean()
    vol = c.pct_change().iloc[-21:].std() if len(c) > 21 else 0.0
    return (f"price={c.iloc[-1]:.2f}; 1m_ret={r1m:+.1%}; 6m_ret={r6m:+.1%}; 12m_ret={r12m:+.1%}; "
            f"px_vs_MA50={'above' if c.iloc[-1] > ma50 else 'below'}; "
            f"MA50_vs_MA200={'golden' if ma50 > ma200 else 'death'}; 21d_vol={vol:.2%}")


def make_edgar_state(ticker):
    filings = _load_cache("edgar", ticker).copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])

    def state_fn(history, idx):
        date = history.index[-1]
        recent = filings[(filings["published_at"] < date) &
                         (filings["published_at"] >= date - pd.Timedelta(days=90))]
        kw = np.mean([_keyword_score(t) for t in recent["full_text"].fillna("")]) if len(recent) else 0.0
        return f"{state_price(history, idx)}; 90d_EDGAR_filings={len(recent)}; keyword_sentiment={kw:+.2f}"
    return state_fn


def make_news_state(ticker):
    import os
    from pathlib import Path
    frames = []
    for src in ("gdelt", "nyt", "benzinga"):
        p = Path(f"data/news/{src}/{ticker}_finbert03.parquet")
        if p.exists():
            frames.append(pd.read_parquet(p))
    news = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["published_at", "score"])
    if len(news):
        news["published_at"] = pd.to_datetime(news["published_at"], utc=True).dt.tz_localize(None)

    def state_fn(history, idx):
        date = history.index[-1]
        recent = news[(news["published_at"] < date) &
                      (news["published_at"] >= date - pd.Timedelta(days=30))] if len(news) else news
        s = float(recent["score"].mean()) if len(recent) else 0.0
        return f"{state_price(history, idx)}; 30d_news_items={len(recent)}; news_sentiment={s:+.2f}"
    return state_fn


# --- agent factory -------------------------------------------------------------

def build_agents(ticker="GE", mock=False):
    return {
        "agent_edgar": (Agent("agent_edgar", mock=mock, system_prompt=(
            "You are a credit-event analyst. Given a stock's recent EDGAR 8-K filing "
            "activity, keyword sentiment, and price trend, decide whether to stay long "
            "or exit to cash to avoid downside. You only protect against credit events; "
            "default to holding the stock unless filings signal distress.")),
            make_edgar_state(ticker)),
        "agent_momentum": (Agent("agent_momentum", mock=mock, system_prompt=(
            "You are a trend-following PM. Given a stock's multi-horizon returns and "
            "moving-average posture, go long in confirmed uptrends and move to cash in "
            "downtrends. Favor the 12-1 momentum signal.")),
            state_price),
        "agent_news": (Agent("agent_news", mock=mock, system_prompt=(
            "You are a news-sentiment trader. Given recent multi-source news sentiment "
            "and price, exit to cash on clearly negative news regimes, else stay long.")),
            make_news_state(ticker)),
        "agent_press": (Agent("agent_press", mock=mock, system_prompt=(
            "You are a corporate-communications analyst reading company press releases. "
            "(Data source currently blocked — see module_08.) Default to holding.")),
            state_price),
        "agent_intraday": (Agent("agent_intraday", mock=mock, system_prompt=(
            "You are an intraday technical trader (VWAP/RSI/MACD). Trade sparingly — "
            "transaction costs dominate at high frequency.")),
            state_price),
    }


def build_meta_agent(mock=False):
    return Agent("agent_meta", mock=mock, system_prompt=(
        "You are the portfolio chief. You receive the latest action and confidence "
        "from specialist agents (edgar, momentum, news, press, intraday). Weigh them "
        "by confidence and decide the final position. Prefer caution when they disagree."))


def meta_state(sub_decisions: dict):
    """Render other agents' latest decisions into the meta-agent's market_state."""
    return "; ".join(f"{n}:{d.action}({d.confidence:.1f})" for n, d in sub_decisions.items())
