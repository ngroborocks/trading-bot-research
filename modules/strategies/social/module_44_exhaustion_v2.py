"""
module_44_exhaustion_v2.py (Finding 61) — Cross-Platform Sentiment Exhaustion v2.

IDEA
----
A stronger contrarian exhaustion trigger than single-platform euphoria: only act
when the narrative core flags euphoria on EVERY available platform at once AND
mention-volume is spiking. The thesis: synchronized euphoria across Reddit +
StockTwits + YouTube (+ Twitter, if available) at peak chatter is the late-stage
crowded blow-off — fade it (contrarian SELL / go flat). Symmetrically, synchronized
capitulation at a volume spike is a contrarian BUY.

This is "v2" of the module_29 crowd-capitulation idea: v1 used raw mention z-scores;
v2 uses Claude's qualitative euphoria_flag per platform PLUS a volume spike, so the
trigger reflects the *tone* of the crowd, not just how loud it is.

FORWARD-ONLY STATUS (cannot be backtested)
------------------------------------------
Same hard constraint as module_43: no free historical social data exists, so there
is no as-of-date cross-platform euphoria+volume series to replay. SCAFFOLD only —
consumes cached real-time narrative reads + a mention-volume cache if present, else
raises a clear blocker. No fabrication.

REQUIRED INPUTS (forward, real-time)
------------------------------------
  - Per-platform narrative reads: data/social/narrative/{ticker}_{date}[_{platform}].json
    (euphoria_flag / capitulation_flag come from the narrative core).
  - Mention-volume cache: data/social/volume/{ticker}.parquet with columns
    [date, mentions] accumulated forward. The spike test z-scores today's mentions
    vs an expanding, one-period-shifted baseline (no look-ahead).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

NARRATIVE_DIR = Path("data/social/narrative")
VOLUME_DIR = Path("data/social/volume")
PLATFORMS = ["reddit", "stocktwits", "youtube", "twitter"]


def _load_cached_narratives(ticker: str, date: str) -> dict:
    """{platform: narrative_dict} from cached reads (see module_43 for the layout)."""
    found: dict[str, dict] = {}
    base = NARRATIVE_DIR / f"{ticker}_{date}.json"
    if base.exists():
        d = json.loads(base.read_text(encoding="utf-8"))
        found[d.get("_platform", "unknown")] = d
    for plat in PLATFORMS:
        p = NARRATIVE_DIR / f"{ticker}_{date}_{plat}.json"
        if p.exists():
            found[plat] = json.loads(p.read_text(encoding="utf-8"))
    return found


def _volume_spike(ticker: str, date: str, spike_z: float) -> tuple[bool, float]:
    """Z-score today's mention volume vs an expanding baseline shifted by one
    period (no look-ahead). Raises if the volume cache is absent."""
    path = VOLUME_DIR / f"{ticker}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"BLOCKED-ON-HISTORY: mention-volume cache {path} is missing. v2 needs a "
            f"forward-accumulated [date, mentions] series to test for a volume spike. "
            f"No free historical mention series exists, so this is forward-only.")
    df = pd.read_parquet(path).copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").set_index("date")
    if pd.Timestamp(date) not in df.index:
        raise KeyError(f"No mention-volume row for {ticker} on {date} in {path}.")
    mentions = df["mentions"].astype(float)
    shifted = mentions.shift(1)
    mean = shifted.expanding().mean()
    std = shifted.expanding().std().replace(0, np.nan)
    z = (mentions - mean) / std
    z_today = float(z.loc[pd.Timestamp(date)]) if not np.isnan(z.loc[pd.Timestamp(date)]) else 0.0
    return z_today >= spike_z, z_today


def decide(ticker: str, date: str, spike_z: float = 1.5) -> dict:
    """Cross-platform exhaustion trigger.

    SELL (fade) when euphoria_flag is True on ALL available platforms AND mention
    volume spikes; BUY when capitulation_flag is True on ALL platforms AND volume
    spikes; otherwise HOLD. SCAFFOLD: requires cached narratives + volume cache."""
    narratives = _load_cached_narratives(ticker, date)
    if not narratives:
        raise FileNotFoundError(
            f"BLOCKED-ON-HISTORY/DATA: no cached narrative reads for {ticker} on {date}. "
            f"v2 is FORWARD-ONLY (no free historical social data). Run collectors first.")

    spiking, z_today = _volume_spike(ticker, date, spike_z)

    all_euphoric = all(bool(n.get("euphoria_flag")) for n in narratives.values())
    all_capitulating = all(bool(n.get("capitulation_flag")) for n in narratives.values())

    if all_euphoric and spiking:
        action, reason = "SELL", (
            f"All {len(narratives)} platforms flag EUPHORIA and mention volume is spiking "
            f"(z={z_today:.2f} >= {spike_z}) -> contrarian fade of a crowded blow-off top.")
    elif all_capitulating and spiking:
        action, reason = "BUY", (
            f"All {len(narratives)} platforms flag CAPITULATION and mention volume is "
            f"spiking (z={z_today:.2f} >= {spike_z}) -> contrarian buy into despair.")
    else:
        action, reason = "HOLD", (
            f"No synchronized extreme + volume spike. all_euphoric={all_euphoric} "
            f"all_capitulating={all_capitulating} volume_spike={spiking} (z={z_today:.2f}).")

    return {
        "action": action, "reasoning": reason,
        "_ticker": ticker, "_date": date,
        "_platforms": list(narratives.keys()),
        "_all_euphoric": all_euphoric, "_all_capitulating": all_capitulating,
        "_volume_spike": spiking, "_volume_z": z_today, "_spike_z": spike_z,
    }


def make_strategy(ticker, data, spike_z=1.5, **kw):
    """BacktestEngine-shaped factory for interface parity ONLY — cannot backtest."""
    def strategy(history, idx):
        raise NotImplementedError(
            "module_44 is FORWARD-ONLY and cannot be backtested: no free historical "
            "cross-platform euphoria/volume series exists. Use decide(ticker, date) live.")
    return strategy


if __name__ == "__main__":
    import sys
    from datetime import datetime, timezone
    tk = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    dt = sys.argv[2] if len(sys.argv) > 2 else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    try:
        print(json.dumps(decide(tk, dt), indent=2))
    except (FileNotFoundError, KeyError, RuntimeError) as e:
        print(f"BLOCKED:\n{e}")
