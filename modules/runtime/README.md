# Runtime / Inference Mode

"Given today, here's what to do." These CLIs read **today's** signal from the
existing backtest module code (as-of the latest cached daily bar) and print
guidance. They are **advisory/research only — not financial advice**, and they do
**not** place trades (use `modules.live.live_runner` for paper trading).

## signal_today

Prints the action (BUY / hold-long vs SELL / stay-flat) + reasoning + a heuristic
confidence + a suggested position size at $100k capital.

```
python -m modules.runtime.signal_today --ticker GE  --strategy 01a
python -m modules.runtime.signal_today --ticker SPY --strategy 02a
python -m modules.runtime.signal_today --portfolio combo1
```

Strategies: `01a` (keyword EDGAR risk-off) · `02a` (12-1 momentum).
`combo1` = equal-weight 02a-SPY + 01a-GE (the study's best strategy).

Example:
```
  SPY [02a]  ->  BUY / HOLD LONG
     confidence   : 69% (heuristic)
     position size: $47,500  (50% of $100k sleeve)
     reasoning    : 12-1 momentum = +20.8% -> LONG
```

## explain

Same signal, but `claude-sonnet-4-6` explains it in plain English (3-4 sentences).
Requires `ANTHROPIC_API_KEY` in `.env`.

```
python -m modules.runtime.explain --ticker GE --strategy 01a
python -m modules.runtime.explain --portfolio combo1
```

## Notes

- **Confidence is heuristic**: for momentum it scales with `|12-1 return| / 30%`;
  for EDGAR it is 0.70 on an active risk-off exit, 0.50 when default-invested.
- **Position size** assumes $100k capital and the strategy's full deployment (95%),
  scaled by the portfolio weight (50% per sleeve for `combo1`).
- Signals are as-of the latest cached bar (`signal_date` in the output). Refresh
  the data caches before running for the freshest signal.
