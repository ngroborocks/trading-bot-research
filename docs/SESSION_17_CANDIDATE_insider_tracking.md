# SESSION 17 CANDIDATE — Insider / Political Trade Tracking (PRE-REGISTRATION)

**Status: GATED — candidate, not approved work.** No data, no loaders, no strategy code, no
backtests exist for this until the human explicitly says GO. This document freezes the design
*before any data is looked at*, so that whatever the backtest later shows is a genuine
out-of-sample-of-the-design result and not a story fitted after the fact. It shares the same
human decision gate as BACKLOG T23 (Session 15 close-or-finish).

**Written:** 2026-07-12. **Pre-registration discipline:** per DECISIONS.md D1 — rules first,
data second; frozen `BacktestEngine` defaults; `.shift(1)` on every signal; the 2024+ holdout
is SPENT and untouchable (D1); White's Reality Check on any claimed winner.

---

## 0. Scope (what this candidate is and is NOT)

Track the *disclosed* trades of powerful/informed actors and test whether cloning them, on a
strictly realistic delay, beats a simple buy-and-hold baseline after costs and
multiple-comparison correction.

- **IN scope:** (A) quarterly 13F-HR holdings of a small, named set of flagship value funds;
  (B) US congressional (STOCK Act) purchase disclosures.
- **EXPLICITLY EXCLUDED — executive-branch tracking.** There is **no timely feed**: OGE Form
  278e / periodic transaction reports for executive-branch officials are filed on an **annual**
  cadence (and often with extensions), so any "signal" would be many months stale by
  construction. Excluded on feasibility grounds, not tested and documented as null. Revisit
  only if a timely structured feed appears.
- This is a **long-only, US-equity, daily-bar** study. No shorting, no options, no leverage.

---

## 1. Hypotheses (falsifiable, stated before any data peek)

- **H1 (13F cloning).** Replicating the top holdings of a named set of flagship value funds,
  entered on each fund's 13F-HR **filing** date + 1 trading day, **improves risk-adjusted
  return (Sharpe/Calmar) OR reduces maximum drawdown** versus SPY buy-and-hold, net of frozen
  costs.
- **H2 (congressional purchases).** Following US congressional **purchase** disclosures,
  entered on the public **disclosure** date + 1 trading day, **adds return OR reduces
  drawdown** versus SPY buy-and-hold, net of frozen costs.
- **Null (H0, the expected outcome given the project thesis):** neither leg beats SPY
  buy-and-hold after frozen costs and White's Reality Check. Consistent with the recurring
  result across 15 executed sessions, H0 is the prior; H1/H2 must clear a corrected bar to
  overturn it. A null is a publishable result here, not a failure (D8).

**Directionality note.** "Improves OR reduces drawdown" is deliberately two-sided on
*objective* but the **decision rule is pre-committed** (Section 5): a variant is a confirmatory
winner only if it beats the benchmark on the pre-stated metric set after correction. Improving
one metric while worsening another is reported as a mixed/null result, not a win.

---

## 2. Exact signal definitions (no free parameters left to tune later)

All numeric choices below are **frozen now**. Changing any of them later voids this
pre-registration and requires a new one.

### 2A. 13F leg — flagship-fund cloning

- **Named funds (frozen set of 4):**
  1. **Berkshire Hathaway Inc.** (Warren Buffett)
  2. **Baupost Group LLC** (Seth Klarman)
  3. **Pershing Square Capital Management LP** (Bill Ackman)
  4. **Harris Associates / Oakmark** (value-oriented long-only)
  (Exact SEC CIKs to be resolved at execution from the EDGAR filer index — the *set* is frozen
  here; no swapping funds after seeing results.)
- **N = top 10 holdings** per fund by reported market value on each 13F-HR, **equal-weight**.
  Across funds, pool to a single equal-weight basket over the union of names (a name held by
  two funds still gets one equal-weight slot — no conviction weighting; that would be a free
  parameter).
- **Entry timing (no look-ahead):** positions are established on the **13F-HR FILING date + 1
  trading day** — *never* the quarter-end "as-of" date. 13F holdings are public only at filing,
  which can lag quarter-end by up to **45 days**; using quarter-end would be look-ahead and is
  forbidden.
- **Rebalance:** only on filing dates (i.e., quarterly per fund, as filings arrive). No
  intra-quarter drift trading.
- **Constraints:** long-only, US common equity only; drop non-13F-reportable lines (options,
  ADRs handled as their listed US line if present, else dropped); a name that leaves the top-N
  is exited at the next filing-date rebalance.

### 2B. Congressional leg — STOCK Act purchase disclosures

- **Universe:** all common-stock **purchase** transactions ("P") disclosed by sitting US
  Senators and Representatives (and spouses/dependents, as the filings report them). **Sales
  are ignored** in the confirmatory test (a purchase-only long signal).
- **Entry timing (no look-ahead):** enter on the public **DISCLOSURE** date + 1 trading day —
  *never* the transaction date. (The STOCK Act allows up to ~45 days between trade and
  disclosure; the trade date is not actionable information until disclosed.)
- **Basket construction (frozen):**
  - **K = 45 calendar days** — trailing window: the active basket is every ticker with ≥1
    qualifying purchase disclosure in the trailing K days.
  - **M = 90 calendar days** — maximum hold: any single name is exited M days after its entry
    even if still inside the K window, unless refreshed by a newer disclosure.
  - **Equal-weight** across all active names; **rebalance weekly** (each Monday's close,
    executed the next trading day via `.shift(1)`).
- **Amount handling:** STOCK Act amounts are **ranges** (e.g., \$1,001–\$15,000). We **ignore
  ranges entirely** and equal-weight every name — no dollar-scaling, no range-midpoint
  weighting (both would be free parameters and both are unreliable).

### 2C. Both legs — shared discipline

- Signals `.shift(1)` — the position on bar *t* uses only information available at bar *t−1*.
- Frozen `BacktestEngine` defaults: `capital=100_000`, `commission=0.001`, `slippage=0.0005`.
  Never changed between runs or variants.
- All caches Parquet. Strategy code (when GO'd) lives under `modules/strategies/`; the 13F leg
  extends the existing EDGAR/Form-4 plumbing (`fetch_bulk_filings.py`, `modules/news_loader`).

---

## 3. Data sources (named now)

| Leg | Primary source | Notes / plumbing |
|---|---|---|
| 13F | **SEC EDGAR 13F-HR** (`https://www.sec.gov/cgi-bin/browse-edgar`) | Existing EDGAR fetcher extends; parse the XML information table. Filing date is the actionable timestamp. |
| Congressional | **Senate eFD** (`efdsearch.senate.gov`) + **House Clerk** (`disclosures-clerk.house.gov`) | Authoritative primary disclosures; PDFs/structured filings. Disclosure date is the actionable timestamp. |
| Convenience mirror | **Quiver Quantitative** and/or **Unusual Whales** free tier | Convenience/cross-check only — primary-source dates (eFD/House Clerk) are authoritative if they disagree. |
| Prices | yfinance daily OHLCV → Parquet (existing `data_loader`) | Same engine/costs as every other module. |

**Limitation (frozen):** structured congressional disclosure history is only reliable from
**~2012–2014 onward** (pre-STOCK-Act machine-readable coverage is sparse), so H2's in-sample
window is shorter and thinner than H1's. This is a data limitation to state in the paper, not
a defect to paper over.

---

## 4. Benchmarks (the bar to beat)

1. **SPY buy-and-hold** — the primary null benchmark (the whole project's yardstick).
2. **NANC and KRUZ ETFs** — these already *live-trade the congressional signal* (NANC ≈
   Democratic-member trades, KRUZ ≈ Republican-member trades). They are the real-world,
   fee-paying implementation of H2; **beating SPY but not NANC/KRUZ means the signal is already
   arbitraged into a purchasable product** and we've added nothing. Treated as a second null
   benchmark. (Their own live history is short — used as directional context, not as a long
   backtest.)
3. **Champion stack v9** — the project's current live book (lowest OOS max DD −18.3%, F72). A
   new candidate should at least not be strictly dominated by what we already deploy.

---

## 5. Evaluation protocol

- **In-sample development windows:** 13F leg **2000–2023**; congressional leg **2014–2023**
  (per the Section 3 data limitation). All development, debugging, and metric-inspection happen
  **only** inside these windows.
- **Hold-out:** the **2024+ hold-out is SPENT** (single pre-registered pass already used on the
  main study, D1) and **must not be touched** by this candidate. There is therefore **no
  historical OOS pass available** for S17.
- **True OOS = the live forward window ONLY**, evaluated on the pre-registered dates in
  **`docs/FORWARD_TEST_PROTOCOL.md`** (established under BACKLOG T15; live go-live 2026-06-30,
  first evaluation 2026-10-01, with an explicit no-early-peeking clause). If a reader finds that
  file absent, treat this as **"T15 protocol pending"** and no OOS claim may be made until it
  exists.
- **Metrics (all net of frozen costs):** maximum drawdown vs SPY, Calmar, Sharpe, turnover.
  Turnover is reported because both legs (esp. congressional) may trade often enough that the
  frozen 0.1% + 0.05% costs materially bite — a cost-wall check like intraday (F13/F22).
- **Multiple-comparison correction:** **White's Reality Check** across **every** variant tested.
  **Pre-committed variant count = exactly 3:**
  1. **V1** — 13F clone basket (Section 2A).
  2. **V2** — congressional purchases basket (Section 2B).
  3. **V3** — combined 50/50 blend of V1 and V2.
  No per-fund, per-chamber, or per-party slicing is counted as a confirmatory variant; any such
  cut is **exploratory-only**, reported separately, and never promoted to "winner." Adding a
  4th confirmatory variant requires a new pre-registration.
- **Success criterion:** a variant **beats the benchmark on the metric set after White's
  correction**. Anything else — including a nominal in-sample edge that fails correction, or a
  metric that improves while another worsens — is written up as a **documented null** (D8), not
  quietly dropped or re-tuned.

---

## 6. What would make this worth doing (and what would kill it)

- **Worth GO:** 13F/political cloning is (a) a genuinely *disclosed*, legal, information-edge
  hypothesis distinct from everything tested so far, (b) cheaply testable on existing EDGAR
  plumbing for the 13F leg, and (c) has a clean pre-existing null benchmark (NANC/KRUZ) that
  makes the "is there anything left after the ETF eats it?" question sharp.
- **Kill / defer signals:** if the congressional structured history proves too thin to backtest
  honestly pre-2014, run H1 (13F) only and mark H2 forward-only. If turnover-adjusted returns
  sit at the cost wall in-sample, stop before the forward test — consistent with D8, a
  documented null closes it.

---

## 7. Status & gate

- **GATED.** Candidate only. **Forbidden until human GO:** fetching any 13F / congressional /
  market data; writing any loader or strategy code; running any backtest; touching the 2024+
  holdout; placing trades; changing books/weights/allocations.
- **Decision owner:** human (same gate as T23). On GO, the first packet is data-plumbing +
  in-sample H1 only, pre-registration (this doc) frozen as-is.
- **Tracked as:** BACKLOG **T25** (GATED), deps T03 + human GO.
