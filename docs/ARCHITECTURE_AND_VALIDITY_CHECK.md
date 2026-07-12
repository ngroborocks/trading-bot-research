# ARCHITECTURE_AND_VALIDITY_CHECK.md

Read-only diagnostic, 2026-07-12. No code was changed, no backtests re-run, no holdout touched.
Every claim cites a file:line, a `results/*.json`, a Finding, or a commit. "Not determinable from
repo" is used where the repo genuinely doesn't answer.

## One-line answers

- **Q1 (backtest validity):** The null is a **REAL result, not a pessimism bug** — all five
  validity checks PASS (one benign note on an extra, disclosed rebalancing cost that only the
  champion pays).
- **Q2 (architecture vs plan):** The confidence-weighted meta-allocator **WAS built** (v1
  confidence×accuracy×diversity + 7 pre-registered variants + the v9 champion stack) and **beaten
  out-of-sample by naive 1/N** (F52, F70) — it was **not** "never built with 1/N adopted first."
- **Q3 (training provenance):** FinBERT and DistilBERT were **fine-tuned locally on cuda:1 (RTX
  4070 Ti)**, masking the 5090 via `CUDA_VISIBLE_DEVICES=1`; the Session-6 **NGC key appears
  nowhere in code** — it was configured as a cloud-GPU fallback and, on the repo evidence, never
  used for a training run or container pull.
- **Q4 (day-trading leg):** It was **built and tested** (intraday modules 05–07/10/19–23/36–42 +
  an `agent_intraday`) and **dies to the transaction-cost wall** (F13b) — a documented null.

---

## Q1 — Backtest validity audit

**Verdict: the null is real.** The engine and signals are conservative toward *strategies*, not
lenient; nothing found would unfairly suppress strategy returns.

**(a) Double `.shift()` / excessive lag — PASS.**
`module_02a_momentum.py:23,29` computes momentum from `close.shift(21)/close.shift(252)` then
`target.shift(1)` ("no look-ahead"). `module_01a_edgar_algo.py:118` uses only filings with
`published_at < date` (strict) and `:126` shifts the expanding baseline by 1. The engine
(`backtest_engine.py:56`) calls `strategy(data.iloc[:i+1], i)` and executes at `Close.iloc[i]`
(`:50`) with **no further shift** — so the decision uses data ≤ i−1 and trades at bar i's close:
exactly one bar of lag. No double-shift, no excessive lag.

**(b) Commission / slippage vs frozen defaults — PASS (one disclosed note).**
Engine defaults are the frozen `commission=0.001`, `slippage=0.0005` (`backtest_engine.py:14-15`),
charged per side (buy `:68` `*(1+commission)`, sell `:79` `*(1-commission)`; slippage `:28-29`
`price*(1±slippage)`). `scripts/smoke_test.py` reproduces the stored numbers with these exact
values. **Note (not a bug):** the champion stack applies an *additional* 15 bps turnover cost
`COST = 0.0015` (`capital_manager_champions.py:17`, used `:45-46` as `- COST*turn`) on top of
sleeve-level engine costs, to price weight-rebalancing. It is realistic for a round-trip
rebalance, it is disclosed in code, and **only the champion pays it** — the 1/N baseline has
constant weights (≈0 turnover), so this makes the champion *more* conservative, not the baseline
weaker. It cannot manufacture a false null in 1/N's favor beyond the champion's own book.

**(c) Benchmark (buy-and-hold) specification — PASS.**
Buy-and-hold runs through the **same engine, same window, same costs**: `run_module_02.py:33-35`
(`_buyhold`, one purchase, `num_trades=1`); `results/ablation_01a_GE.json` shows `"buy&hold": 1`
trade. In the champion stack the market core is `buyhold_SPY = spy["Close"].pct_change()`
(`capital_manager_champions.py:29`) — a cost-free hold. Both representations give B&H a *small
advantage* (≈95% invested via the 0.95 capital fraction, or zero ongoing cost), i.e. a slightly
**tougher** benchmark. So the null is conservative; the benchmark is not handicapped to make
strategies look good. Champion selection itself requires beating B&H OOS Calmar *and* surviving
multiple-comparison correction (`results/champions.json` `selection_rule`).

**(d) A champion silently trading ~0 times / ~100% cash — PASS.**
Champion sleeves all trade or stay invested: `02a_SPY` = 115 trades (`results/module_02.json`),
`01a_GE` = 232 trades (`results/ablation_01a_GE.json`, "full (kw+freq)"), `01a_AAPL` = a comparable
risk-off sleeve, `buyhold_SPY` = 100% invested (1 trade). The **one** 0-trade/all-cash artifact is
`agent_edgar` in the *agent* layer, explicitly flagged in Finding 17 ("agent_edgar's all-cash
sleeve … an artifact, not skill") — and `agent_edgar` is **not** part of the champion stack.

**(e) Inverted signals — PASS.**
`module_01a` goes **risk-off (0 shares)** on a filing-frequency spike (`:131` `freq_signal=-1` when
`z>threshold`; `:184` `composite < -0.1 → 0`). If this were inverted (long on spikes) drawdown
would *grow*; the observed effect is drawdown *reduction* (−85.5% → −57.1% on GE, F03/F09/F21),
confirming the correct sign. `module_02a` goes long when 12-1 momentum `> 0` (`:28`) — standard
direction.

---

## Q2 — Architecture vs the original plan

**The plan** (multiple agents → confidence-rated signals → a capital-allocator that weights them)
**was built, and the learned/confidence-weighted allocator lost OOS to 1/N.**

**Agent modules present** (`modules/agents/`): `base_agent.py`, `agents.py` (six specialists +
meta: `agent_edgar, agent_momentum, agent_news, agent_press, agent_intraday, agent_meta` —
`agents.py:8-13`), `accounting_reviewer.py`, and the allocator lineage below.

**Capital-manager lineage (v1 → v9):**
- **v1 — `capital_manager.py`** (S12/W6): "unified meta-allocator … **confidence × recent-accuracy
  × diversity** weighting" (`:1-17`; `mechanical_weights` `:37-52`), plus a `claude` mode that has
  Claude emit weights from the trailing-stats table (`:9,55`). **F51** in-sample Sharpe 0.62 > equal
  0.58; **F52** (`RESEARCH_NOTES.md:770`) OOS 0.92 **< equal 0.99 < Combo1 1.05** → overfit, fails
  OOS.
- **v2–v8 — `capital_manager_variants.py`**: 7 *pre-registered* variants (diverse-assets,
  consensus, regime, drawdown-overlay, vol-target, min-variance, narrative-aware). In-sample
  F62–F68, single OOS pass F69, **F70 White's Reality Check p ≈ 0.924 → no variant beats 1/N OOS**
  (`RESEARCH_NOTES.md:729`; `results/capital_manager_variants_*.json`, `results/s13_reality_check.json`).
- **v9 — `capital_manager_champions.py`**: champion stack = equal-weight validated champions +
  15% DD overlay + 15% vol target (`:21`, `_stack_weights_series` `:38-49`, all `.shift(1)`).
  **F71/F72:** OOS Sharpe 0.76 < 1/N 0.99, but **lowest OOS max drawdown −18.3%**
  (`results/champion_stack_oos.json`, `results/s14_reality_check.json`).

**How signals actually flow to allocation** (`portfolio_engine.py`): each strategy sleeve is run
through the **same** `BacktestEngine` to a daily return stream (`sleeve_returns` `:33-41`); the
allocator / capital-manager computes weights from **trailing** stats only (`.rolling().shift(1)`,
`:54-68`); `run_portfolio` `:101-121` applies weights to returns for the portfolio stream. The six
**LLM agents are a parallel experiment** (do agents beat their rule-based twins?), found to add no
alpha (**F17**, `RESEARCH_NOTES.md:516,532`; Combo 3 all-agents is negative-Sharpe under every
allocator, `:589`) — so the agents do **not** feed the production allocation; the rule-based
sleeves do.

**Plain statement:** the confidence-weighted meta-allocator was **fully built and then beaten OOS
by naive 1/N** after pre-registration and White's Reality Check (F52, F70). D3 adopts 1/N as a
*consequence of that test*, not because the allocator was never built. (Doc caveat: `agents.py:13`
still says "BLOCKED on a real ANTHROPIC_API_KEY" — stale; the key was added and agents were run in
Session 9, F17 UPDATE.)

---

## Q3 — Training provenance

**Models & method** (`train_module_01c.py`): fine-tunes two HuggingFace encoders for 3-class 8-K
classification —
- **01c-i FinBERT:** `ProsusAI/finbert` → `models/finbert_01c` (`:5,159`).
- **01c-ii DistilBERT:** `distilbert-base-uncased` → `models/distilbert_01c` (`:6`). "From scratch"
  is **explicitly defined in `RESEARCH_NOTES.md:206`** as "general-domain base, no financial
  pretraining; literal random-init is infeasible at n=136" — so it is a fine-tune of a pretrained
  encoder, and code and notes agree (no discrepancy).
- Temporal split train `< 2016` / eval `2016–2023`, ~136 train / ~72 eval on AAPL 8-Ks
  (`:47,68-70`), 5 epochs, lr 2e-5, batch 8 (`:99-116`). Result F09: transformers don't beat
  keywords; DistilBERT collapses to ~constant predictions (`RESEARCH_NOTES.md:216-218`).
- **01c-iii** is not a trained model — it's Claude reasoning (F09 UPDATE, Session 9).

**GPU:** **cuda:1 / RTX 4070 Ti**, enforced by `os.environ["CUDA_VISIBLE_DEVICES"] = "1"` set
**before** importing torch (`train_module_01c.py:29`), masking the 5090 (`:17-20`) — the process
physically cannot see cuda:0. Consistent with the project hard rule.

**NGC key (Session-6 history):** `grep -rniE "ngc|nvapi"` over all `*.py` returns **no code
references** — the key exists only in `HANDOFF.md` Session-6 setup notes (configured in
`~/.ngc/config.ini`, "ready for training," "will test free tier on first job submission"). There
is **no code that pulls an NGC container or submits an NGC job**, and the actual trainer runs
locally on the 4070 Ti. Conclusion: **the NGC key was set up as a cloud-GPU fallback and, on the
repo evidence, was used only for configuration — not for a training run or container pull**; local
training superseded it. (That key is the leaked credential tracked in `docs/SECRETS_AUDIT.md`.)
Whether it was ever exercised outside the repo is **not determinable from repo**.

---

## Q4 — Day-trading / intraday leg

**Exists, built, and tested — result is a documented null (transaction-cost wall).**

- **Modules** (`modules/strategies/intraday/`): `module_05_intraday_tech`, `06_intraday_news`,
  `07_intraday_combined`, `10_intraday_news`, `19_orb`, `20_vwap_reclaim`, `21_flag`, `22_gap`,
  `23_failed_breakout`, `36_cup_handle` … `42_round_number`. Plus `agent_intraday` in the agent
  layer (`agents.py:11`, compared vs `module_05`).
- **Tested:** `results/module_05.json`, `results/module_19.json`, `results/module_36.json`
  (and 20–23, 37–42) all exist on disk. Findings F13/**F13b** (`RESEARCH_NOTES.md:400,421`), F16,
  F34–F38, F53–F59.
- **Finding:** the **transaction-cost frequency wall** kills intraday — a 1-minute technical
  returned **−99.9% over 4,914 trades**; better-timestamped news made it *worse* (F16,
  `RESEARCH_NOTES.md:510`); only a 46-trade overlay survived. Because intraday carries no usable
  net-of-cost signal, `capital_manager.py:12-16` **excludes** the intraday modules as allocator
  inputs. So the day-trading leg was implemented and honestly tested, and the result is that
  high-frequency signals die to costs.

---

*Method: static reading of `modules/`, `scripts/`, `run_*.py`, `results/*.json`, `RESEARCH_NOTES.md`,
and `git` history. No execution beyond reading files.*
