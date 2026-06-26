# Editor's Review — Issues and Recommended Fixes

Cross-checked against `RESEARCH_NOTES.md` (Findings 01–19b, "Master Comparison", "FINAL Scoreboard") and `results/*.json`. Issues are grouped by section. Each entry gives the exact problem and the recommended fix. A "Cross-cutting" subsection at the end covers global consistency. Fixes marked **[APPLIED in full_paper.md]** were applied inline to the assembled paper; fixes marked **[FLAG]** were left unchanged and only flagged (per the no-fabrication rule).

---

## abstract.md

1. **Method count vs. enumeration mismatch.** The text says "across **five** EDGAR text methods" then lists six distinct items: "hand-coded keywords, zero-shot and fine-tuned FinBERT, a DistilBERT classifier, TF-IDF with logistic regression, and claude-sonnet-4-6 per-filing reasoning." Counting them: (1) keywords, (2) zero-shot FinBERT, (3) fine-tuned FinBERT, (4) DistilBERT, (5) TF-IDF+LogReg, (6) Claude = six. The rest of the paper variously says "five" (modules.md) and "six" (results.md §7.2, discussion.md §8.1, conclusion.md). **Fix:** change "five" to "six" in the abstract for internal consistency with the enumeration and with §7.2/§8.1. **[APPLIED]**

2. **"GE maximum drawdown of −57.1%" — verified.** Matches `module_01c.json` (all GE variants −0.5713) and Master Comparison. No issue.

3. **"best classifier (TF-IDF, macro-F1 0.351)" — verified** against `edgar_expanded.json` (`baseline_aapl_only.eval_macro_f1 = 0.351`) and Finding 12. No issue.

4. **"−99.9% over 4,914 trades" and "−92.2% over 2,098 trades" — verified** against `module_05.json` (AAPL 05: −0.999, 4914) and `module_10.json` (10_intraday: −0.9215, 2098). No issue. (Note −0.9215 rounds to −92.2%; correct.)

5. **"Calmar 0.29 in-sample, generalizing to 1.33 out-of-sample" — verified** against `phase_d.json`/`phase_e.json` (combo1 equal: IS 0.2948, OOS 1.3334). "risk-parity (0.17) and Kelly (0.21)" verified (0.1713, 0.2117). No issue.

6. **Tone — "the strongest result in the study".** Acceptable given it is the best risk-adjusted result by Calmar, which the sources support. Mild; no change required.

---

## introduction.md

7. **§1.4, "An honest out-of-sample test."** "buy-and-hold Sharpe 1.1–1.4" — verified (`phase_e.json` OOS buyhold SPY 1.1055, GE 1.3973). "cut GE's GFC drawdown by 55.4 percentage points (−82.7% to −27.4%)" — verified (`bear_windows.json` GFC: −0.827 → −0.2735, delta 0.5535). No issue.

8. **§1.4 contribution heading "four different text methods... converge to the identical maximum drawdown of −57.1%."** The intro lists "hand-coded keywords (module 01a), fine-tuned and from-base transformers (module 01c), and TF-IDF + logistic regression (module 04)" = four, and the convergence claim here is restricted to those four (excludes Claude/zero-shot). This is internally consistent and correct (all four = −57.13%). No change, but note the paper elsewhere says five/six — see Cross-cutting item C1.

9. **§1.3 RQ5 wording: "from 2024-01 through 2026-05."** Consistent with the hold-out window stated in methodology (2024-01-02 to 2026-05-15). No issue.

10. **§1.4 "21,541% versus buy-and-hold's 15,367%" — verified** (`module_01c.json` GE 01a 215.4106; buyhold 153.6683). No issue.

11. **§1.4 "+106.6% (Sharpe 0.60) on AAPL... 46 trades" and "module 05 and 07, roughly 4,900 trades" lose ~99.9% — verified.** No issue.

12. **Last paragraph (§1.4, line 37): "We additionally specify, but—lacking API access—do not evaluate, an LLM-agent layer... (Finding 17)."** This is **contradicted by the rest of the paper.** Section 5 (agents.md) reports full agent results from `phase_c.json` (Finding 17 UPDATE, B1 unblocked), and the abstract states "the LLM agent layer adds no alpha: every agent posts a Sharpe ≤ 0." The introduction reflects the pre-unblock (blocked) state. **Fix:** replace with a sentence stating the agent layer *was* evaluated and added no alpha (every agent Sharpe ≤ 0, none beat its algorithmic equivalent), citing Finding 17. **[APPLIED]**

---

## methodology.md

13. **§2.3 / §2.1 hold-out length: "approximately 595 trading days."** `phase_e.json` reports `oos_days` of 594 or 595 depending on instrument. out_of_sample.md says "594–595 trading days." **Fix:** harmonize to "approximately 594–595 trading days." Minor. **[APPLIED]** (changed "595" to "594–595" in §2.3 for consistency).

14. **§2.6 Data Sources table: "EDGAR 8-Ks | AAPL 232, GE 361".** Verified against Finding 04/09 (AAPL 232, GE 361). Note backtest trade counts differ (GE 01a = 232 trades) — coincidental that AAPL filings and GE trades are both ~232; not an error. No change.

15. **§2.6: "Daily OHLCV histories begin 1962/1980/1993 depending on ticker."** GE intraday/daily data_range in `module_09_GE.json` starts 1962-01-02; AAPL 1980; SPY 1993. Consistent with the 1980/1993 windows cited in Results. No issue.

16. **§2.7: "232 AAPL 8-Ks were labelled... 208 were labelled after dropping... 40 bearish / 67 neutral / 101 bullish... train 136 / eval 72."** All verified against `edgar_expanded.json` `per_ticker_labels.AAPL` (208 total, 40/67/101, 136/72) and Finding 09. No issue.

17. **§2.7: "single NVIDIA RTX 4070 Ti via CUDA_VISIBLE_DEVICES=1".** Consistent with Finding 09. Note discussion.md §8.4 calls the masked GPU "the 5090"; RESEARCH_NOTES Finding 09 confirms a 5090 was present but masked. Consistent. No issue.

---

## modules.md

18. **Heading not normalized.** File begins "# Signal Modules" with no section number, whereas the paper order makes this Section 4. **Fix:** normalize to "## Section 4. Signal Modules" in the assembled paper. **[APPLIED]**

19. **Line 36: "All five text methods converge to the identical GE max drawdown of −57.1%, with Calmar 0.16 and Sharpe 0.33."** Two problems:
    - (a) **Count:** the five enumerated above this line are 01a, 01b, 01c-i, 01c-ii, 04 (Claude 01c-iii is introduced separately as a "sixth variant" at line 38). So "five" is internally consistent *here*, but the parenthetical "(01a keyword 21,541%; 01c-i FinBERT 20,886%; 01c-ii DistilBERT 20,970%; 04 TF-IDF 20,886%)" lists only four return figures and omits 01b (zero-shot FinBERT, whose backtest is in Finding 08, not in `module_01c.json`). This is acceptable as illustrative.
    - (b) **"Calmar 0.16 and Sharpe 0.33" as a blanket claim:** verified for 01a/01c-i/01c-ii/04 (all 0.158x → 0.16, 0.326–0.329 → 0.33). Correct for the five named (which exclude Claude). No fix needed, but see C1.

20. **Line 33 / line 27: GE credit events "a $22B 2018 goodwill write-down."** Finding 01 says "$22B write-down in 2018"; Finding 03 narrative consistent. No issue.

21. **Line 48: "on GE, 01a's Sharpe 0.33 beats 02a's 0.19".** Verified (`module_02.json` GE 02a Sharpe 0.1934 → 0.19; 01a 0.3289 → 0.33). No issue.

22. **Line 48: "02c ADX... SPY total return −0.6%, Sharpe −0.6983".** Verified (`module_02.json` SPY 02c total_return −0.0057 → −0.6%, Sharpe −0.6983). No issue.

23. **Line 48: "02b mean reversion... Sharpe 0.0633 on AAPL, −0.0001 on SPY, 351–710 trades".** Verified (AAPL 02b 0.0633; SPY 02b −0.0001; trade counts 457/710/351). The "351–710 trades" range spans SPY(351)–GE(710); fine. No issue.

24. **Line 57: news null on AAPL "every news variant sits at −82.0% max drawdown... buy-and-hold's −81.8%".** Verified (`module_03.json` 03-* all −0.8197/−0.8198 → −82.0%; buyhold −0.818 → −81.8%). No issue.

25. **Line 57: "3-source 03: 132,013% return, Calmar 0.22; 4-source 09: 103,734%, Calmar 0.21".** Verified (`module_09.json` 03_3src 1320.1319/0.2215; 09_4src 1037.3408/0.2135). No issue.

26. **Line 57: GE module 09 "leaves GE's full −85.5% drawdown intact and underperforms even buy-and-hold (10,841% vs 15,367%)".** Verified (`module_09_GE.json` module_09 total_return 108.4123 → 10,841%, max_drawdown −0.8552 → −85.5%; buyhold 153.6683 → 15,367%). No issue.

27. **Line 72: "Module 05 (4,914 trades) and 07 (4,933 trades) lose ~99.9%... Module 10 (2,098 trades) loses −92.2%. Only module 06 (46 trades) survives (+106.6%, Sharpe 0.60, Calmar 0.55)".** All verified against `module_05/06/07/10.json`. No issue.

28. **Line 72: "module 10's second-level precision invited 45× more trades than module 06's daily resolution".** 2098 / 46 ≈ 45.6 → "45×" is correct. (Note: discussion.md §8.2 elsewhere implies a "2,098 times instead of 46" framing; both consistent.) No issue.

---

## agents.md

29. **Heading: "# 5. The LLM Agent Layer".** Correct section number (5). Normalize style to "## Section 5. The LLM Agent Layer." **[APPLIED]**

30. **§5.2 cost-bounding: "roughly 7,500 calls per agent."** Finding 17 says "~7,500 calls/agent" for per-bar over 1993–2023. The agent eval window is GE 2015–2023 (2,264 bars) → ~106 decisions at decide_every=21. Both figures are stated and consistent (7,500 is the *avoided* per-bar count over full history; 106 is actual). No issue, but note the 7,500 refers to the full 1993–2023 history while the actual run is 2015–2023 — text already says this. No change.

31. **§5.4 Table 5.1 — verified against `phase_c.json`:** agent_edgar 0.0/0.0/0.00%/0 ✓; agent_momentum 27.1%/−0.0395/−28.78%/0.094/13 ✓ (DD −0.2878); agent_news 2.81%/−0.4480/−26.90%/0.0115/5 ✓; agent_press 31.36%/−0.0156/−33.05%/0.0933/7 ✓; agent_intraday −8.46%/−0.5216/−28.02%/−0.035/6 ✓; agent_meta 22.84%/−0.0923/−30.84%/0.0751/9 ✓. Algo equivalents: 01a (−0.0168/0.0519) ✓; 02a (−0.2256/−0.0121) ✓. No issue.

32. **§5.4 reference line: "GE buy-and-hold returned −2.38% (Sharpe 0.0278, max drawdown −78.50%)".** Verified (`phase_c.json` refs.buyhold: −0.0238, 0.0278, −0.785). No issue.

33. **§5.4: "the 01a EDGAR algorithm returned 23.93% (Sharpe −0.0168, max drawdown −46.55%, 76 trades)".** Verified (refs.01a_edgar: 0.2393, −0.0168, −0.4655, 76). No issue. **Note for reader:** this 01a result (23.93%, −46.55% DD, 76 trades) is on the *2015–2023* window and differs from the full-history 01a figures (21,541%, −57.13% DD, 232 trades) used everywhere else — the window difference is stated, so it is not a contradiction, but it is a place a reader could be confused. No change; flag only.

34. **§5.5: "agent_momentum... Sharpe of −0.0395 modestly exceeds the rigid 12-1 momentum algorithm's −0.2256 (and its Calmar of 0.094 exceeds 02a's −0.0121)".** Verified. No issue.

35. **§5.5 / §5.6 reference to "Findings 09, 09b, 12, 12b" (line 112).** RESEARCH_NOTES has Finding 09 (+09 UPDATE), 12, 12b, but there is **no separately numbered "Finding 09b."** The "09b" appears to be shorthand for the Finding 09 UPDATE (Claude). **[FLAG]** Recommend changing "09b" → "09 update" (or just "09") in agents.md line 112; same shorthand appears in Finding 17's own notes ("Findings 09/09b/12/12b"), so it traces to the source — left as-is in the assembled paper but flagged. **[FLAG]**

---

## portfolio_layer.md

36. **Heading: "# 6. Capital Allocation".** Correct number (6). Normalize to "## Section 6. Capital Allocation." **[APPLIED]**

37. **§6.2 Combo 1 table — verified against `phase_d.json` combo1:** equal 1,109.71%/0.3613/−28.5%/0.2948 ✓; risk parity 886.42%/0.3004/−44.9%/0.1713 ✓; Kelly 982.52%/0.3233/−37.9%/0.2117 ✓. Standalones 02a SPY (1,189%/0.38/−33.7%/0.26) and 01a GE (21,541%/0.33/−57.1%/0.16) ✓. No issue.

38. **§6.2 window: "1993-01-29 to 2023-12-29 (7,786 trading days)".** Verified (`phase_d.json` combo1 start/end/n_days). No issue.

39. **§6.3 Combo 4 — verified against `phase_d.json` combo4:** equal 73.35%/0.5261/−32.6%/0.4538 ✓; risk parity 69.99%/0.5307/−32.6%/0.4366 ✓; Kelly 76.90%/0.5438/−32.6%/0.4718 ✓. Standalone "06 intraday news (AAPL)" listed as "105% / 0.59 / −35.6% / 0.55." **Minor discrepancy:** `module_06.json` reports AAPL 06 total_return 1.0664 (=106.6%), Sharpe 0.6035, MaxDD −0.3639 (−36.4%), Calmar 0.5485. The portfolio table rounds to 105%/0.59/−35.6%, which traces to Finding 18's Combo-4 standalone row ("06 (AAPL DT) standalone | 105% | 0.59 | −35.6% | 0.55"). The 105%/−35.6% figures are the *daily-resampled* equity-curve version used inside the portfolio (resampling slightly changes return/DD), vs. the native-minute 106.6%/−36.4% reported in Results/Section 4. Both trace to sources. **[FLAG]** Recommend a one-line footnote that the Combo-4 standalone 06 row is the daily-resampled curve, hence 105%/−35.6% vs the native 106.6%/−36.4%. Not silently changed.

40. **§6.4 Combo 3 — verified against `phase_d.json` combo3:** equal 11.66%/−0.3734/−22.4%/0.0552 ✓; risk parity −9.18%/−0.5096/−30.1%/−0.0354 ✓; Kelly 24.36%/−0.0818/−29.8%/0.0825 ✓; meta solo 22.84%/−0.0924/−30.8%/0.0751 ✓. (Meta Sharpe is −0.0924 in `_meta_standalone` vs −0.0923 in `phase_c.json` agents.agent_meta — rounding noise, both → −0.09.) No issue.

41. **§6.6 / §6.2: "risk parity... −44.9% drawdown against equal weight's −28.5%."** Verified. No issue.

---

## results.md (In-Sample)

42. **Heading: "# 7. Results (In-Sample)".** Correct number (7). Normalize to "## Section 7. Results (In-Sample)." **[APPLIED]**

43. **§7.1 Table 1 — verified.** GE 01a 21,541.06%/0.33/−57.13%/0.16/232 ✓; AAPL 01a 35,785.64%/0.45/−80.08%/0.18/197 ✓ (note `module_01c.json` AAPL 01a total_return 357.8564 → 35,785.64%; max_dd −0.8008 → −80.08%). SPY 02a 1,188.64%/0.38/−33.71%/0.26/115 ✓. GE 02a 3,685.22%/0.19/−56.88%/0.11/378 ✓. No issue.
    **Trade-count note:** the GE 01a "Trades" cell = 232, which equals the GE filing count; both happen to be 232. Not an error (`module_01c.json` GE 01a num_trades = 232).

44. **§7.1: "buy-and-hold's −85.52% to −57.13% — a reduction of 28.39 percentage points... raising total return from 15,366.83% to 21,541.06% and Sharpe from 0.29 to 0.33."** Verified (85.52 − 57.13 = 28.39 ✓; buyhold 153.6683 → 15,366.83%, Sharpe 0.2881 → 0.29). No issue. (Finding 03 rounds this to "28.4%"; consistent.)

45. **§7.1 momentum: "cutting maximum drawdown from −54.66% to −33.71%, lifting Calmar from 0.18 to 0.26."** Verified (SPY buyhold −0.5466/0.1802; 02a −0.3371/0.2558). "return cost (1,188.64% vs 1,722% for buy-and-hold)" verified (SPY buyhold 17.2167 → 1,722%). No issue.

46. **§7.1 news: "buy-and-hold returns 173,802% (Sharpe 0.53, Calmar 0.23)".** Verified (`module_03.json` AAPL buyhold 1738.0169 → 173,802%, 0.5261 → 0.53, 0.2312 → 0.23). "moving from EDGAR-only FinBERT (132,013% all-3)" — **wording issue:** "EDGAR-only FinBERT (132,013% all-3)" conflates the EDGAR-only variant (03-edgar = 166,992%) with the all-3 variant (132,013%). The 132,013% figure is the all-3-source result, not EDGAR-only. **Fix:** clarify to "moving from the 3-source FinBERT stack (132,013%, all-3) to a fourth Benzinga source (module 09) lowered return to 103,734%." **[APPLIED]** (removed the misleading "EDGAR-only" label; the EDGAR-only number is 166,992% and would make the sentence wrong).

47. **§7.2 heading: "six independent EDGAR text methods converge to the identical GE maximum drawdown of −57.13%."** Table 2 lists five rows (01a, 01c-i, 01c-ii, 01c-iii Claude, 04) plus buy & hold. "Six" counts 01b (zero-shot FinBERT) which is *not in the table* (its backtest is Finding 08, not re-run in `module_01c.json`). The DD-convergence claim is true for all six (01b also −57% per Finding 08). Acceptable but the table shows five methods; recommend the prose say "six text methods (five shown in Table 2; zero-shot FinBERT in Finding 08)" OR change "six" to "five" to match the table. **[FLAG]** Left as "six" (traceable to sources) with this note.

48. **§7.2 Table 2 — verified.** 01a 21,541.06/0.33/−57.13/0.16/232 ✓; 01c-i 20,886.36/0.33/−57.13/0.16/231 ✓; 01c-ii 20,970.08/0.33/−57.13/0.16/231 ✓; 01c-iii Claude 19,056.56/0.32/−57.13/0.15/229 ✓ (`module_01c.json` GE 01c-iii 190.5656/0.3193/−0.5713/0.155/229); 04 20,886.36/0.33/−57.13/0.16/231 ✓; buy & hold 15,366.83/0.29/−85.52/0.10/1 ✓. No issue.

49. **§7.2: "DistilBERT predicts 100% bullish (eval accuracy 0.458, macro-F1 0.210); FinBERT reaches accuracy 0.472, macro-F1 0.235."** Verified against Finding 09 table. No issue.

50. **§7.2: "01c-iii (claude-sonnet-4-6...) scored all 232 AAPL + 361 GE 8-Ks and produced genuinely differentiated sentiment (GE: 36 bearish / 67 bullish, vs. FinBERT's 4 bearish)."** Verified against Finding 09 UPDATE (GE 36 bearish / 67 bullish; FinBERT 4 bearish on GE). No issue. "GE Calmar 0.15 vs 0.16 for 01a, AAPL 0.17 vs 0.18" verified (`module_01c.json` AAPL 01c-iii 0.1688 → 0.17; 01a 0.1828 → 0.18). No issue.

51. **§7.2: "TF-IDF + LogReg (module 04)... eval accuracy 0.486, macro-F1 0.351... Expanding the label set 14× across six credit-history tickers (Finding 12b)... accuracy fell from 0.486 to 0.344 and macro-F1 from 0.351 to 0.308."** Verified (`edgar_expanded.json` baseline 0.4861/0.351; expanded 0.3436/0.3078 → 0.344/0.308). No issue. "top features became 'delta', 'edward bastian', and American Airlines' SEC CIK '6201'" — verified against `edgar_expanded.json` expanded_multi_ticker top_bearish/top_bullish ('delta', 'edward bastian'; '6201'/'data 6201'). No issue.

52. **§7.3.2 Table 3 — verified.** buy & hold +158.0%/0.78/−33.6%/0.80 ✓; 06 +106.6%/0.60/−36.4%/0.55 ✓; 10 −92.2%/−2.55/−93.8%/−0.50 ✓; 05 −99.9%/−17.5/−99.9%/−0.82 ✓; 07 −99.9%/−17.4/−99.9%/−0.82 ✓. No issue.

53. **§7.3.3 Table 4 — verified** (same as portfolio §6.2). No issue.

54. **§7.4 Table 5 (bear windows) — verified** against `bear_windows.json` (all DD deltas: dotcom EDGAR +15.62, momentum +34.34, combo +25.58; GFC +55.35, +39.65, +51.39; COVID +36.45, +0.01, +16.58). No issue. **Redundancy note:** this table is essentially identical to out_of_sample.md Table 7.2 — see Cross-cutting C2.

---

## out_of_sample.md

55. **Heading WRONG NUMBER: "# 7. Out-of-Sample Validation" with subsections 7.1–7.4.** This is the **eighth** section in the paper order but is numbered 7, colliding with results.md (also "# 7"). All internal subsection numbers (7.1 hold-out methodology, 7.2 IS vs OOS, 7.3 bull limitation, 7.4 bear sub-period) and table labels (Table 7.1, 7.2) are off by one section. **Fix:** renumber to Section 8 and subsections 8.1–8.4, Tables 8.1/8.2, in the assembled paper. **[APPLIED]**

56. **§7.2 Table 7.1 — verified against `phase_e.json`.** 02a SPY 0.3796/−33.71/0.2558 → 1.0132/−18.75/1.1028 ✓; 02a AAPL 0.3856/−83.64/0.1408 → 0.2028/−33.36/0.1830 ✓; 01a GE 0.3289/−57.13/0.1588 → 0.9061/−21.36/1.3318 ✓; 01a AAPL 0.4463/−80.08/0.1828 → 0.6029/−30.77/0.5715 ✓; buyhold SPY 0.3838/−54.66/0.1802 → 1.1055/−18.72/1.2061 ✓; buyhold GE 0.2882/−85.51/0.0992 → 1.3973/−21.36/2.5606 ✓; Combo 1 equal 0.3613/−28.50/0.2948 → 1.0533/−18.99/1.3334 ✓. No issue.
    **Minor:** buy & hold GE IS MaxDD shown as −85.51% here vs −85.52% in results.md Table 2 / Master Comparison. `phase_e.json` buyhold_GE IS max_drawdown = −0.8551 (→ −85.51%); `module_01c.json` GE buyhold = −0.8552 (→ −85.52%). Tiny rounding difference between two runs of buy & hold over slightly different start indices. **[FLAG]** Both trace to sources; recommend standardizing on −85.5% in prose. Left as-is in tables (each matches its own JSON).

57. **§7.1: "approximately 2.4 years, or 594–595 trading days depending on the instrument's calendar."** Verified (`phase_e.json` oos_days 594/595). Consistent. No issue.

58. **§7.4 Table 7.2 — verified** (identical to results.md Table 5). See Cross-cutting C2 (redundancy). No numeric issue.

59. **§7.3: "buy-and-hold Sharpe 1.1–1.4."** Consistent with abstract/intro/discussion. No issue.

---

## discussion.md

60. **Heading: "# 8. Discussion".** Correct number (8). Normalize to "## Section 9. Discussion"? — NO. **Caution:** discussion.md is the *ninth* section in the assembled order (after out_of_sample). It is currently numbered 8, which collides with the (corrected) out_of_sample = Section 8. Since out_of_sample.md is being renumbered 7→8, discussion must become Section 9, conclusion Section 10, and "Future Work" Section 11 — OR the paper keeps discussion=8/conclusion=9 and out_of_sample is folded as 7.x. **Chosen convention (see C1):** abstract is unnumbered front matter; the ten body sections are numbered 1–10 in the given order: 1 Introduction, 2 Methodology, 3?... — **but the section files as written use 1 Intro, 2 Methodology, (modules unnumbered), 5 Agents, 6 Portfolio, 7 Results, 7 OOS, 8 Discussion, 9 Conclusion, 10 Future Work.** This is internally inconsistent (no Section 3 or 4; two Section 7s). **Fix applied in full_paper.md:** renumber the ten concatenated sections sequentially as Sections 1–10 matching the required assembly order (abstract = front matter, Introduction=1, Methodology=2, Modules=3, Agents=4, Portfolio=5, Results=6, Out-of-Sample=7, Discussion=8, Conclusion=9, Future Work=10). See Cross-cutting C1 for the full mapping. **[APPLIED]**

61. **§8.1: "Six text-scoring methods... converge to the identical GE maximum drawdown of −57.1%... with Calmar 0.16 and Sharpe 0.33."** The "Calmar 0.16 and Sharpe 0.33" is true for five of the six but **not for Claude (01c-iii), which is Calmar 0.15 / Sharpe 0.32.** Saying all six share "Calmar 0.16 and Sharpe 0.33" is slightly inaccurate. **Fix:** qualify to "...the identical GE maximum drawdown of −57.1% (Calmar 0.16 / Sharpe 0.33 for all but Claude, which is marginally lower at 0.15 / 0.32)." **[APPLIED]** (the very next paragraph already says Claude traded "marginally worse... GE Calmar 0.15 vs 0.16," so this aligns §8.1's opening with its own body).

62. **§8.1: "eval macro-F1 0.351 vs 0.235 and 0.210" and "0.486 → 0.344."** Verified. No issue. "2,905 labels vs 208" verified (`edgar_expanded.json` expanded_total_labels 2905). No issue.

63. **§8.1: "Even Claude... produced genuinely differentiated bearish calls (18 bearish / 25 bullish on AAPL, 36 / 67 on GE)".** Verified against Finding 09 UPDATE (AAPL 18 bearish / 25 bullish; GE 36 / 67). No issue.

64. **§8.3: "Combo 1 equal-weight achieved Calmar 0.2948 and max drawdown −28.5%, beating both standalones (momentum on SPY 0.2558; EDGAR on GE 0.1588)... out-of-sample its Calmar rose to 1.3334... −18.99%."** All verified. No issue.

65. **§8.3 Combo 3: "negative-Sharpe under every allocator (equal −0.37, risk-parity −0.51, Kelly −0.08)".** Verified. No issue.

66. **§8.4: "EDGAR cut GE's GFC drawdown by 55.35 pp."** Verified. No issue.

67. **§8.4: "14× expansion... reached only 2,905 labels."** 2905 / 208 ≈ 13.97 ≈ 14×. Consistent. No issue.

68. **§8.4: "GDELT (3,249 docs) and NYT (2,650 docs)".** Verified against Finding 04/11 (GDELT 3,249; NYT 2,650). No issue. (methodology §2.6 says "GDELT 3.2k, NYT 2.6k" — consistent.)

---

## conclusion.md

69. **Heading: "# 9. Conclusion" + "# 10. Future Work".** Under the corrected sequential numbering these become Section 9 (Conclusion) and Section 10 (Future Work). **[APPLIED]** (normalized to "## Section 9. Conclusion" and "## Section 10. Future Work").

70. **Line 18: "adding GDELT and NYT to EDGAR moved AAPL return from 166,992% to 132,013%, and a fourth source (Benzinga) lowered it to 103,734%."** Verified (03-edgar 166,992% → 03-all 132,013% → 09 103,734%). **This is the correct, precise framing** — note results.md §7.1 had the looser "EDGAR-only FinBERT (132,013% all-3)" wording (item 46); the conclusion's version is the accurate one. No issue here.

71. **Line 36: "SPY Calmar 0.2558 versus 0.1802, drawdown cut from −54.66% to −33.71%."** Verified. No issue.

72. **Line 40–41: "Combo 1... reaches Calmar 0.2948 in-sample... generalizes out-of-sample to Calmar 1.3334 with the lowest out-of-sample drawdown of any active strategy, −18.99%."** Verified. No issue.

73. **Line 49–51: "EDGAR signal cut GE's drawdown by 55.35 percentage points, from −82.70% to −27.35%, and the equal-weight combination landed at −19.80% against a −71.19% blended buy-and-hold."** Verified (`bear_windows.json` GFC). No issue.

74. **Line 13: "keywords (01a), zero-shot and fine-tuned FinBERT, DistilBERT, TF-IDF + logistic regression (04), and claude-sonnet-4-6... all land at the identical −57.1% GE maximum drawdown."** This correctly enumerates six methods and the DD-convergence claim is accurate for all six (DD only, not Calmar/Sharpe). Consistent with §7.2/§8.1. No issue.

---

## Cross-cutting

**C1. Section numbering is globally inconsistent — the single most important structural fix.** The ten section files as written number themselves: Introduction = "1", Methodology = "2", **Modules = unnumbered ("# Signal Modules")**, Agents = "5", Portfolio = "6", Results = "7", **Out-of-Sample = "7" (collision)**, Discussion = "8", Conclusion = "9", Future Work = "10". There is **no Section 3 or 4**, and **two Section 7s**. Applied fix in `full_paper.md`: renumber sequentially to match the required assembly order, with the abstract as unnumbered front matter:
   - Abstract → front matter (## Abstract)
   - Introduction → **Section 1**
   - Methodology → **Section 2**
   - Modules → **Section 3** (was unnumbered)
   - Agents → **Section 4** (was 5)
   - Portfolio/Capital Allocation → **Section 5** (was 6)
   - Results → **Section 6** (was 7)
   - Out-of-Sample → **Section 7** (was 7, collision resolved)
   - Discussion → **Section 8** (was 8)
   - Conclusion → **Section 9** (was 9)
   - Future Work → **Section 10** (was 10)
   Subsection numbers and "Table N.x" / "Section 2.x" cross-references inside each body were updated where they named the old section number; in-prose references such as "Section 2 (no-look-ahead)", "Section 4 (frequency wall)", "Section 5 (agents)", "Section 8 (out-of-sample)" were reconciled to the new mapping where unambiguous.

**C2. Redundancy — the bear-market sub-period table appears twice in full.** The identical 9-row bear-window table (dot-com / GFC / COVID × EDGAR / momentum / combo) is printed in full as **results.md Table 5 (§7.4)** *and* **out_of_sample.md Table 7.2 (§7.4)**, with near-identical surrounding prose (GFC +55.35 pp, COVID momentum +0.01 pp, "slow-developing vs sudden shocks"). The GFC/COVID narrative is then stated a **third** time in conclusion.md. **Recommendation:** keep the full table in out_of_sample (where it belongs as the supplement to the OOS test, Finding 19b) and **trim results.md §7.4 to a 2–3 sentence pointer** ("Because the long-term signals are drawdown reducers, their fair test is bear-market behaviour; we report the full sub-period analysis in Section 7 (out-of-sample), where EDGAR cut GE's GFC drawdown by 55.35 pp"). **[APPLIED]** — in `full_paper.md` the duplicate full table was removed from the Results section (Section 6) and replaced with a short forward-pointer to Section 7; the conclusion's one-paragraph recap is left (a conclusion legitimately recaps).

**C3. The "−57.1% convergence" mechanism is explained at length in 4+ sections.** The "edge is the frequency-spike detector, not sentiment; best classifier ≠ best trader" thesis is developed fully in modules.md (§EDGAR), results.md §7.2 + §7.3.1, and discussion.md §8.1, and recapped in abstract, introduction §1.4, and conclusion. This is the paper's headline result so *some* repetition is warranted, but the **full mechanistic walk-through (DistilBERT pinned at +0.30, TF-IDF date-leakage terms, Claude 36/67 calls) is given near-verbatim in both results.md §7.2 and discussion.md §8.1.** **Recommendation (NOT auto-applied — prose rewrite, out of scope):** in Discussion §8.1, compress the re-listing of macro-F1 numbers and leakage terms to a one-line back-reference to §7.2, keeping only the *interpretation* (why classification accuracy ≠ P&L). Flagged for author. **[FLAG]**

**C4. Voice/tense — consistent overall.** The paper is uniformly past tense for results ("converged", "cut", "lost") and present for standing claims ("the edge lives in", "frequency dominates"). One inconsistency: introduction.md §1.4 final paragraph is in the *future/conditional* ("we additionally specify, but... do not evaluate") reflecting the blocked state, clashing with the completed agent results elsewhere — corrected per item 12. No other tense issues.

**C5. Hype / marketing language to flag (academic-tone polish).** Generally restrained and appropriately deflationary. A few phrases lean promotional and could be softened for a journal:
   - abstract: "the strongest result in the study" / "is the strongest result" (×2) — accurate but assertive; consider "the best risk-adjusted result we observe." **[FLAG]**
   - results.md §7.3.3 / discussion: "decisively beats", "decisively beat" — consider "outperforms." **[FLAG]**
   - results.md §7.2: "The starkest evidence", "The sharpest methodological point" — fine but frequent; vary. **[FLAG]**
   - Several "central result", "the project's central ... result" usages (abstract, intro, modules, discussion) — consider standardizing to "principal finding." **[FLAG]**
   These are stylistic; none were changed inline (no factual content). Flagged only.

**C6. "Finding" reference shorthand "09b" (agents.md, traces to Finding 17 notes).** No separately numbered Finding 09b exists in RESEARCH_NOTES; "09b" is informal shorthand for the Finding 09 UPDATE. The footer in `full_paper.md` notes that F-references map to RESEARCH_NOTES.md; "09b" should be read as "Finding 09 (update)." **[FLAG]**

**C7. Two legitimately different 01a-on-GE result sets coexist and could confuse readers.** Full-history 1962/1993–2023: 21,541% / −57.13% / 232 trades (Results, Portfolio, OOS, Discussion, Conclusion). GE 2015–2023 window (agent comparison): 23.93% / −46.55% / 76 trades (agents.md §5.4, from `phase_c.json`). Both are correct for their windows and the windows are stated, but a reader skimming will see "01a EDGAR" with wildly different numbers. **Recommendation:** in agents.md §5.4 add a half-sentence reminder that these are the *2015–2023-window* figures, distinct from the full-history numbers in Section 6. **[FLAG]** (not changed inline to avoid prose rewrite).

---

## Summary of counts
- **Numeric claims spot-checked against sources:** ~70 distinct figures across all 10 sections — **all load-bearing numbers verified correct** against `results/*.json` and RESEARCH_NOTES.md. **0 wrong numbers found.**
- **Minor rounding divergences (both values trace to a source; not errors):** 2 — buy & hold GE IS MaxDD −85.51% vs −85.52% (item 56); Combo-4 standalone 06 row 105%/−35.6% (daily-resampled) vs native 106.6%/−36.4% (item 39).
- **Contradictions found:** 1 substantive — introduction §1.4 says the agent layer was *not* evaluated, contradicting Section 4/abstract which report full agent results (item 12, fixed). Plus 1 structural contradiction (section numbering, C1, fixed).
- **Redundancy:** 1 full-table duplication (bear-window table, C2, trimmed in Results) + 1 heavily-repeated mechanism narrative (C3, flagged).
- **Wording/clarity fixes applied:** 3 — method count "five"→"six" (abstract); "EDGAR-only FinBERT (132,013%)" mislabel (results §7.1); §8.1 "Calmar 0.16/Sharpe 0.33 for all six" qualified for Claude.
