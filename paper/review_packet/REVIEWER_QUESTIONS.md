# REVIEWER_QUESTIONS.md — five things to attack

Specific, load-bearing claims. For each: the claim, where it lives, and the failure mode we most
want a qualified outside reader to probe. Please try to *break* these, not confirm them.

### Q1 — Is the champion stack's "lowest OOS max drawdown −18.3%" (F72) a real edge or a de-risking artifact?
The live book (champion stack v9) wins OOS on **drawdown only**, not return/Sharpe
(`results/champion_stack_oos.json`, `results/s14_reality_check.json` RC p=0.973). Its drawdown
advantage comes largely from a 15% vol-target that **cuts exposure below 1.0** in a bull OOS
window (`modules/agents/capital_manager_champions.py:48`). **Attack:** is −18.3% a genuine
risk-management edge, or just "hold less in a rising market"? Would any constant sub-100% exposure
reproduce it? What's the honest way to state this so it isn't mistaken for skill?

### Q2 — Does the EDGAR −57.1% GE drawdown reduction (F03/F21) generalize, or is GE cherry-picked?
The headline defensive result is on **GE**; a pre-registered universe test (F24) found it holds on
7/8 names, **but energy/retail were unsampled**. **Attack:** is the single-name framing
overweighting a lucky ticker? Does the filing-frequency mechanism have a plausible reason to
generalize, or should the claim be narrowed to "GE + 6 others, sectors X"? See
`results/ablation_01a_GE.json` (freq_only ≈ full).

### Q3 — Is White's Reality Check applied over the right config universe (F23/F70), or one chosen to guarantee non-significance?
The null ("nothing beats B&H / 1/N after correction") depends on which configs enter the
correction (`results/s13_reality_check.json`, `results/s14_reality_check.json`,
`results/multiple_comparison.json`). **Attack:** are the ~24 configs the *right* family, or does
adding/removing configs flip the adjusted p-values? Is the pre-registration (`preregistration_s13/
s14.md`) tight enough that the config set wasn't chosen after seeing results?

### Q4 — Is the backtest fair to strategies, or does the cost model manufacture the null?
Engine costs are frozen at 0.1% commission / 0.05% slippage (`modules/backtest_engine.py:14-15`);
the champion stack pays an **additional** 15bps turnover cost that the 1/N baseline does not
(`capital_manager_champions.py:17`), and buy-and-hold is ~95% invested / near-zero cost. Our own
audit (`docs/ARCHITECTURE_AND_VALIDITY_CHECK.md` Q1) argues these are conservative and don't
suppress strategy returns. **Attack:** independently — is any cost asymmetry unfair? Are the
frozen costs realistic for the instruments/frequencies tested (esp. daily vs the intraday
−99.9%/4,914-trade result, F13b)?

### Q5 — Is the live forward test actually falsifiable and peek-proof?
The 2024+ holdout is spent; the live paper account is the only remaining fresh OOS, with a
pre-registered first evaluation of **2026-10-01** and a no-early-peeking clause
(`docs/FORWARD_TEST_PROTOCOL.md`). **Attack:** daily logs are readable *now* — what actually
enforces no-peeking, and what pre-committed metric + stopping rule would make a "the preservation
edge failed forward" outcome unambiguous rather than rationalizable after the fact?

---
*Not in scope for these questions: typos, formatting, or the (paper-trading-only) live plumbing.
We want the science attacked. If you conclude the null is sound, saying **why** it's hard to break
is itself the most useful review.*
