## Section 4. The LLM Agent Layer

### 4.1 Motivation

Sections 3 established that, on filings, neither learned sentiment nor
trained classifiers improve on a hand-coded keyword baseline (Findings 08, 09,
12), and that the EDGAR drawdown-protection edge is owned entirely by a
filing-frequency-spike detector rather than by any text model. A natural next
question is whether the limitation is the *model class* rather than the *task*: a
fixed rule applies the same logic in every regime, whereas a large language model
can, in principle, read the same inputs and reason adaptively. This section
specifies and evaluates an agent layer in which each rule-based signal is
replaced by a Claude agent that sees the same look-ahead-free state and decides
whether to hold the position. The question is deliberately narrow: *does LLM
reasoning beat the rule-based signal it replaces, on the identical engine?*

### 4.2 Agent architecture

The layer is built on a single `Agent` abstraction (`modules/agents/base_agent.py`).
An agent pairs a static system prompt (its role and mandate) with a per-decision
user message containing the market state it may see. It calls `claude-sonnet-4-6`
with chain-of-thought prompting, requesting step-by-step deliberation followed by
a single JSON object
`{"action": "buy|sell|hold", "confidence": 0..1, "reasoning": "..."}`. Because the
system prompt is identical across all decisions for a given agent, it is sent with
`cache_control: ephemeral`, so the static role is served from prompt cache and
only the per-bar market state is billed at the full input rate. Every decision is
logged as a `Decision(date, action, confidence, reasoning)` record, giving a
complete, auditable trail of what each agent saw and why it acted.

Agents are connected to the backtester through the `agent_strategy()` adapter,
which wraps an agent as a `BacktestEngine` strategy function. This preserves the
fair-backtest principle of Section 2: agents run on exactly the same engine
instance, capital ($100k), commission (0.1%) and slippage (0.05%) as every
algorithmic strategy in the study.

**Cost-bounding.** A Claude call on every daily bar over a multi-decade history
would require roughly 7,500 calls per agent, which is prohibitive in both cost
and latency. Instead each agent *decides* only every `decide_every = 21` bars
(approximately monthly on daily data) and holds its last action between
decisions. Over the GE 2015–2023 evaluation window this yields about 106
decisions per agent — roughly 635 Claude calls across the six agents — rather
than the ~7,500 per agent that per-bar decisions would demand. The cadence is a
cost/responsiveness trade-off and is held fixed across all agents for fairness.

**Look-ahead-free state functions.** Each agent has a `state_fn(history, idx)`
that summarizes only data through bar `idx`, mirroring the no-look-ahead
discipline of Section 2. The price-state summarizer reports multi-horizon returns
(1m/6m/12m), moving-average posture (price vs. MA50, MA50 vs. MA200) and trailing
volatility; the EDGAR state adds 90-day filing counts and keyword sentiment from
filings strictly before the decision date; the news state adds trailing 30-day
multi-source FinBERT sentiment.

**The six specialists** (`modules/agents/agents.py`) each receive a tailored
system prompt and state function: `agent_edgar` (credit-event analyst over filing
activity and keyword sentiment), `agent_momentum` (trend-follower over
multi-horizon returns and MA posture), `agent_news` (multi-source sentiment
trader), `agent_press` (corporate-communications analyst; data source blocked, so
it falls back to price state), `agent_intraday` (technical trader on a daily
proxy) and `agent_meta`, the portfolio chief, which sees the latest action and
confidence of the five specialists and issues the final position.

### 4.3 Experimental design

Each agent is compared against its algorithmic equivalent on the identical
window and engine: `agent_edgar` vs. module 01a, `agent_momentum` vs. module
02a, `agent_news` vs. module 09, `agent_press` vs. module 08, and
`agent_intraday` vs. module 05, with the meta-agent compared against any single
strategy. The evaluation runs on **GE over 2015-01-02 to 2023-12-29** (2,264
bars), a deliberately hard regime spanning GE's 2015–2019 collapse, the COVID
shock and the subsequent recovery — the same single-name credit-event setting in
which the EDGAR signal showed its strongest in-sample edge (Finding 03).

One convention is imposed uniformly: every agent *starts flat* and must actively
emit "buy" to take a position; "sell" returns to cash and "hold" retains the
prior position. This flat-start "must-buy" rule makes all agents comparable, but,
as discussed in Section 4.5, it is mismatched to signals that are natively
default-invested risk-off rules. All figures below are taken directly from
`results/phase_c.json`.

### 4.4 Results (Finding 17 UPDATE)

Table 4.1 reports each agent's performance over the GE 2015–2023 window, with
the algorithmic equivalent's Sharpe and Calmar shown for the two agents that
have a directly runnable counterpart on this window. (The 01a and 02a reference
figures here are for the 2015–2023 sub-window and therefore differ from the
full-history figures reported in Section 6.)

**Table 4.1 — Agent performance, GE 2015-01-02 to 2023-12-29 (Finding 17 UPDATE).**

| Agent | Total return | Sharpe | Max DD | Calmar | Trades | Algo equivalent (Sharpe / Calmar) |
|---|---|---|---|---|---|---|
| agent_edgar    | 0.0%   | 0.0000  | 0.00%   | n/a (all-cash) | 0  | 01a (−0.0168 / 0.0519) |
| agent_momentum | 27.1%  | −0.0395 | −28.78% | 0.094  | 13 | 02a (−0.2256 / −0.0121) |
| agent_news     | 2.81%  | −0.4480 | −26.90% | 0.0115 | 5  | — |
| agent_press    | 31.36% | −0.0156 | −33.05% | 0.0933 | 7  | — (no PR data; price fallback) |
| agent_intraday | −8.46% | −0.5216 | −28.02% | −0.035 | 6  | — (daily proxy) |
| agent_meta     | 22.84% | −0.0923 | −30.84% | 0.0751 | 9  | — |

For reference on the same window, GE buy-and-hold returned −2.38% (Sharpe
0.0278, max drawdown −78.50%); the 01a EDGAR algorithm returned 23.93% (Sharpe
−0.0168, max drawdown −46.55%, 76 trades; 2015-2023-window figures, distinct from the full-history 01a results in Section 6); and the 02a momentum algorithm
returned −4.69% (Sharpe −0.2256, max drawdown −44.14%, 37 trades).

### 4.5 Interpretation

**No agent beats its algorithmic equivalent, and every Sharpe is at or below
zero.** Across all six agents and both runnable algorithmic baselines, no
strategy posts a positive Sharpe ratio over this hard GE window. The LLM
reasoning layer unlocked no alpha: replacing a rule with a Claude agent that
reads the same inputs did not produce a positive risk-adjusted return where the
rule could not. This is consistent with, and extends, the project's recurring
result that no ML or LLM construct improves on the simple keyword-plus-frequency
baseline (Findings 09, 12, 12b).

**The one relative bright spot is agent_momentum.** Its Sharpe of −0.0395
modestly exceeds the rigid 12-1 momentum algorithm's −0.2256 (and its Calmar of
0.094 exceeds 02a's −0.0121). The LLM appears to have been more adaptive than a
fixed 252/21-day lookback during GE's regime shifts, flipping risk-off more
opportunely than a hard-coded window allows. This is the only case in which the
agent's flexibility translated into a better number than its rule — and even
here the result remains a negative Sharpe.

**agent_edgar was over-cautious to the point of never investing.** It produced a
0.0% return with zero trades: asked to actively choose "buy", it treated
distressed-GE as uninvestable throughout 2015–2023 and stayed in cash for the
entire window. This avoided GE's decline (the all-cash 0.00% drawdown is an
artifact, not skill) but also forwent the recovery. Its Calmar is undefined
because it never took risk. The behaviour is best read as excessive caution
*induced by the flat-start convention*: the 01a algorithm it is compared against
is natively default-invested and exits only on distress, whereas the agent was
required to affirmatively buy into a stock its own mandate flagged as
credit-impaired.

**The meta-agent did not improve on the best single agent.** agent_meta's Sharpe
(−0.0923) and Calmar (0.0751) sit in the middle of the specialist pack, below
agent_momentum and agent_press. Combining the specialists' confidence-weighted
votes produced no synthesis benefit on this window; aggregating weak, correlated
single-stock signals did not manufacture an edge they individually lacked — a
result reinforced at the portfolio level in Finding 18, where an all-agents
allocation is negative-Sharpe under every weighting scheme.

### 4.6 Limitations

The agent results are the most constrained in the study, and we state their
limits plainly. (1) **Single stock, single regime.** The evaluation is GE over
2015–2023 only; one instrument and one hard period support not a general claim
about LLM trading agents, only the specific claim that they did not beat their
rules here. (2) **Monthly decision cadence.** The `decide_every = 21` cost-bound
means each agent re-decides roughly monthly and is, by construction, slow to
react within a month — adequate for the slow-developing GE collapse but a material
constraint that was held fixed rather than tuned. (3) **The flat-start "must-buy"
convention is mismatched to default-invested agents.** It is uniform and
therefore fair across agents, but it disadvantages a risk-off rule like edgar,
whose natural stance is "invested unless distressed"; agent_edgar's all-cash
outcome is partly an artifact of this convention rather than a pure reasoning
failure. (4) **Two agents run degraded.** agent_press has no press-release data
(Finding 14) and falls back to price state, and agent_intraday runs on a daily
proxy rather than intraday bars; their numbers are scaffold behaviour, not tests
of those data sources. A fuller evaluation would vary the instrument, the
decision cadence and the per-agent default stance, and supply the blocked data.
Net of these caveats, the layer's contribution is a clean negative: on the one
credit-event stock where the underlying signal is strongest, an LLM reasoning
layer added no alpha over the rule it replaced.

---

