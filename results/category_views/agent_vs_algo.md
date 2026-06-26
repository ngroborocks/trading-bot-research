# Agent vs Algorithmic — GE 2015-2023

**No LLM agent beats its algorithmic equivalent; every agent posts Sharpe ≤ 0 over GE's hard 2015-2023 regime.** The only relative bright spot: `agent_momentum` (Sharpe −0.04) beats the rigid 12-1 algo (−0.23). `agent_edgar` went all-cash (over-cautious). The agent layer adds no alpha.

Window: 2015-01-02..2023-12-29 · Ticker: GE · Decisions taken every 21 trading days.

## LLM agents

| Agent | Total return | Sharpe | Max drawdown | Calmar | Decisions (trades) |
|---|---:|---:|---:|---:|---:|
| agent_edgar | 0.00% | 0.0000 | 0.00% | n/a | 0 |
| agent_momentum | 27.10% | −0.0395 | −28.78% | 0.094 | 13 |
| agent_news | 2.81% | −0.4480 | −26.90% | 0.0115 | 5 |
| agent_press | 31.36% | −0.0156 | −33.05% | 0.0933 | 7 |
| agent_intraday | −8.46% | −0.5216 | −28.02% | −0.035 | 6 |
| agent_meta | 22.84% | −0.0923 | −30.84% | 0.0751 | 9 |

## Agent vs algorithmic equivalent

| Pairing | Total return | Sharpe | Max drawdown | Calmar | Trades |
|---|---:|---:|---:|---:|---:|
| agent_edgar | 0.00% | 0.0000 | 0.00% | n/a | 0 |
| 01a_edgar (algo) | 23.93% | −0.0168 | −46.55% | 0.0519 | 76 |
| agent_momentum | 27.10% | −0.0395 | −28.78% | 0.094 | 13 |
| 02a_momentum (algo) | −4.69% | −0.2256 | −44.14% | −0.0121 | 37 |

Reference buy-and-hold over the same window returned −2.38% (Sharpe 0.0278, max drawdown −78.50%).

On the EDGAR pairing the agent never deployed capital — it stayed all-cash for the full window (0 trades, 0.00% return), so its "flat" zero-Sharpe line is an artifact of inaction rather than skill; the `01a_edgar` algo actually traded (76 trades) and earned 23.93% but at a much deeper −46.55% drawdown. On the momentum pairing the agent is the one genuine relative win: 27.10% vs −4.69% for the rigid 12-1 algo, with a shallower drawdown (−28.78% vs −44.14%) and a better — though still negative — Sharpe (−0.0395 vs −0.2256). Even so, no agent clears a Sharpe of zero, so none of them is risk-adjusted profitable over this regime and the added LLM decision layer contributes no alpha. Caveat: under the flat-start "must-buy" convention, an agent that opens with a forced buy is scored differently from one that can sit in cash, which inflates the apparent contrast between the all-cash `agent_edgar` and the always-invested algos.

![Agent vs algorithmic](../../charts/comparison/agent_vs_algorithmic.png)

Chart: `charts/comparison/agent_vs_algorithmic.png`
