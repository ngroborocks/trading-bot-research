"""
accounting_reviewer.py — an LLM "quantitative analyst / accounting reviewer"
(Week 6) that critically reviews the trading-research paper for rigor.

It loads paper/full_paper.md, RESEARCH_NOTES.md, and a COMPACT digest of the
key results JSON files (phase_c, phase_d, phase_e, module_01c, bear_windows,
edgar_expanded — summarised, not dumped), then runs claude-sonnet-4-6 as a
skeptical reviewer across separate concern groups and writes a structured
review to paper/review_accounting.md.

The static instruction block (skeptical-reviewer system prompt + the full paper
+ notes + digest) is cached with prompt caching so the 3 per-group calls share
one cached prefix. Each call asks only about one concern group, so a long paper
fits comfortably; the three reviews are concatenated into the output file.

Usage:  venv/Scripts/python.exe modules/agents/accounting_reviewer.py
Requires a real ANTHROPIC_API_KEY in .env.
"""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper" / "full_paper.md"
NOTES = ROOT / "RESEARCH_NOTES.md"
RESULTS = ROOT / "results"
OUT = ROOT / "paper" / "review_accounting.md"

MODEL = "claude-sonnet-4-6"  # required model for this task


# --- compact results digest ---------------------------------------------------

def _load(name):
    """Load a results JSON, tolerating NaN/Infinity tokens."""
    return json.loads((RESULTS / name).read_text())


def _m(d, *keys):
    """Pull a small set of headline metrics from a metrics dict."""
    out = {}
    for k in keys:
        if isinstance(d, dict) and k in d:
            v = d[k]
            out[k] = round(v, 4) if isinstance(v, (int, float)) else v
    return out


def build_digest() -> str:
    """Summarise the six required results files into a small text block.

    Deliberately compact: headline metrics only, no full equity curves or
    confusion-matrix dumps beyond what is needed to judge the claims.
    """
    HEAD = ("total_return", "annualised_return", "sharpe_ratio",
            "max_drawdown", "calmar_ratio", "win_rate", "num_trades")
    lines = []

    # phase_c: LLM agents vs algorithmic refs (2015-2023)
    pc = _load("phase_c.json")
    lines.append(f"## phase_c (LLM agents vs algo refs, window {pc.get('window')}, "
                 f"decide_every={pc.get('decide_every')} bars)")
    for name, met in pc.get("agents", {}).items():
        lines.append(f"  {name}: {_m(met, *HEAD)}")
    for name, met in pc.get("refs", {}).items():
        lines.append(f"  ref/{name}: {_m(met, *HEAD)}")

    # phase_d: capital allocation combos
    pd_ = _load("phase_d.json")
    lines.append("\n## phase_d (capital allocation combos; equal/risk_parity/kelly)")
    for combo, body in pd_.items():
        if not isinstance(body, dict):
            continue
        if "blocked" in body:
            lines.append(f"  {combo}: BLOCKED -> {body['blocked']}")
            continue
        for alloc, met in body.items():
            if isinstance(met, dict):
                span = f" [{met.get('start')}..{met.get('end')}, n_days={met.get('n_days')}]" \
                    if "start" in met else ""
                lines.append(f"  {combo}/{alloc}: "
                             f"{_m(met, 'total_return', 'annualised_return', 'sharpe_ratio', 'max_drawdown', 'calmar_ratio')}{span}")

    # phase_e: in-sample vs out-of-sample hold-out
    pe = _load("phase_e.json")
    lines.append("\n## phase_e (in-sample vs out-of-sample hold-out)")
    for name, body in pe.items():
        if not isinstance(body, dict):
            continue
        iss = _m(body.get("in_sample", {}), "total_return", "annualised_return", "sharpe_ratio", "max_drawdown", "calmar_ratio")
        oos = _m(body.get("out_of_sample", {}), "total_return", "annualised_return", "sharpe_ratio", "max_drawdown", "calmar_ratio")
        lines.append(f"  {name}: IS={iss}  OOS={oos}  oos_days={body.get('oos_days')}")

    # module_01c: ML EDGAR variants vs 01a algo and buyhold
    m1c = _load("module_01c.json")
    lines.append("\n## module_01c (EDGAR ML variants 01c-i/ii/iii vs 01a algo and buyhold, per ticker)")
    for tkr, body in m1c.items():
        lines.append(f"  {tkr}:")
        for strat, met in body.items():
            lines.append(f"    {strat}: {_m(met, 'total_return', 'annualised_return', 'sharpe_ratio', 'max_drawdown', 'calmar_ratio', 'win_rate', 'num_trades')}")

    # bear_windows: crisis sub-period drawdown protection
    bw = _load("bear_windows.json")
    lines.append("\n## bear_windows (crisis sub-periods: total_return / max_drawdown / dd_delta vs buyhold)")
    for regime, body in bw.items():
        lines.append(f"  {regime} [{body.get('start')}..{body.get('end')}]:")
        for strat, met in body.get("strategies", {}).items():
            lines.append(f"    {strat}: "
                         f"{_m(met, 'total_return', 'max_drawdown', 'n_days', 'vs_buyhold_dd_delta')}")

    # edgar_expanded: expanded TF-IDF/LogReg multi-ticker classification
    ee = _load("edgar_expanded.json")
    lines.append("\n## edgar_expanded (TF-IDF + LogReg EDGAR classification, expanded labels)")
    lines.append(f"  task: {ee.get('task')}")
    lines.append(f"  label_rule: {ee.get('label_rule')}")
    lines.append(f"  vectorizer: {ee.get('vectorizer')}")
    lines.append(f"  classifier: {ee.get('classifier')}")
    lines.append(f"  tickers_attempted: {ee.get('tickers_attempted')}  skipped: {ee.get('tickers_skipped')}")
    lines.append(f"  expanded_total_labels: {ee.get('expanded_total_labels')}  dist: {ee.get('expanded_label_dist')}")
    base = ee.get("baseline_aapl_only", {})
    lines.append(f"  baseline_aapl_only: n_train={base.get('n_train')} n_eval={base.get('n_eval')} "
                 f"acc={base.get('eval_accuracy')} macro_f1={base.get('eval_macro_f1')}")
    exp = ee.get("expanded_multi_ticker", {})
    lines.append(f"  expanded_multi_ticker: n_train={exp.get('n_train')} n_eval={exp.get('n_eval')} "
                 f"acc={exp.get('eval_accuracy')} macro_f1={exp.get('eval_macro_f1')}")
    lines.append(f"  expanded top_bearish tokens (sample): {exp.get('top_bearish', [])[:8]}")
    lines.append(f"  expanded top_bullish tokens (sample): {exp.get('top_bullish', [])[:8]}")

    return "\n".join(lines)


# --- reviewer prompt ----------------------------------------------------------

SYSTEM = """You are a skeptical, senior quantitative analyst and accounting/methodology \
reviewer. A research team has handed you a quantitative-trading paper, its working research \
notes, and a digest of the raw result numbers. Your job is to find what is wrong, weak, \
overstated, or unsupported — NOT to praise it. Assume the authors are competent but biased \
toward their own conclusions; your value is catching the things they cannot see.

Review with the rigor of a referee at a top finance/ML venue plus the suspicion of a forensic \
accountant. Think step by step privately, then report only findings that are defensible from \
the material provided.

For EVERY issue you raise, use exactly this format:

### [SEVERITY] Short title
- **Section:** <the paper section/subsection or result file the issue lives in>
- **Concern:** <what is wrong or unsupported, and why it matters; cite the specific number or claim>
- **Suggested fix:** <a concrete, actionable correction the authors can make>

SEVERITY is one of CRITICAL, IMPORTANT, or MINOR:
- CRITICAL — invalidates a headline claim, breaks the fair-test/no-look-ahead premise, or is a \
real calculation/definition error that changes conclusions.
- IMPORTANT — materially weakens a claim, a missing control/baseline, a statistical-significance \
or sample-size problem, or an overstated generalisation.
- MINOR — presentation, clarity, a caveat that should be stated, or a small inconsistency.

Be specific and quantitative. Quote the actual metric values from the digest when you challenge \
a claim. If a claim is actually well-supported, do not invent a problem with it. Do not flatter. \
Do not summarise the paper back. Output ONLY the findings in the format above, ordered \
CRITICAL first, then IMPORTANT, then MINOR, within your assigned concern group."""

GROUPS = [
    ("Methodology",
     "Concern group A — METHODOLOGY. Scrutinise for: look-ahead / lookback bias (do strategies "
     "ever see future data, e.g. in feature construction, labelling, train/test split, or the "
     "agent state functions?), survivorship bias (ticker selection — AAPL/GE/F/AAL/CCL/DAL were "
     "chosen with hindsight as 'credit-history' names), data-snooping / multiple-comparison "
     "bias (how many strategies/combos/allocators/effort settings were tried before reporting "
     "winners?), regime dependence (a bull-only out-of-sample window), and whether the "
     "'single-engine fair-test' and 'no-look-ahead' claims actually hold everywhere. Also check "
     "commission/slippage realism and whether the hold-out was truly untouched."),
    ("Statistics",
     "Concern group B — STATISTICS & OVERFITTING. Scrutinise for: sample size (how many "
     "independent tickers/trades/years actually back each headline number? OOS is ~594 days = "
     "ONE bull window), absence of significance tests or confidence intervals on Sharpe/return "
     "differences, multiple-testing inflation, overfitting in the TF-IDF/LogReg classifier "
     "(macro_f1 ~0.31 vs 0.33 chance on 3 classes; leaked tokens like dates, names, CIK numbers, "
     "'160 160', 'nbsp' in the top features), train/eval class imbalance, and whether the ML "
     "EDGAR variants (01c) are distinguishable from the algo baseline (01a) at all given how "
     "close the numbers are. Are any reported 'wins' within noise?"),
    ("Claims, Calculations & Controls",
     "Do any metric verification arithmetic silently in your head — do NOT print a scratchpad, "
     "running notes, or a 'let me check the numbers' preamble. Output ONLY the structured "
     "findings in the required format, CRITICAL first. "
     "Concern group C — UNSUPPORTED CLAIMS, METRIC/CALCULATION ERRORS, and MISSING CONTROLS. "
     "Scrutinise for: (1) overstated or unsupported claims in the abstract/conclusion vs what "
     "the numbers actually show; (2) metric-definition and calculation errors — check Sharpe "
     "(is it annualised correctly? what risk-free rate? note several reported Sharpes are "
     "NEGATIVE while total returns are POSITIVE — is the Sharpe computation/annualisation "
     "correct?), Calmar (= annualised return / |max drawdown| — verify against the digest "
     "numbers), max-drawdown and annualisation conventions, and any NaN/0.0 metrics "
     "(agent_edgar is all zeros / 0 trades — is that a silent failure being reported as a "
     "result?); (3) missing baselines/controls — is buy-and-hold always shown on the SAME "
     "window? is there a random/coin-flip control for the agents? Verify a few Calmar values "
     "yourself from the digest and flag mismatches.")
]


def review_group(client, label, instruction, static_block):
    """Run one concern-group review with the static block cached."""
    with client.messages.stream(
        model=MODEL,
        # generous budget for the visible structured review. Thinking is disabled
        # so the full budget produces findings text rather than (omitted) thinking
        # blocks — the reviewer reasons directly in the report prose.
        max_tokens=8000,
        thinking={"type": "disabled"},
        system=[
            {"type": "text", "text": SYSTEM},
            {"type": "text", "text": static_block,
             "cache_control": {"type": "ephemeral"}},  # cache the big static prefix
        ],
        messages=[{"role": "user", "content": instruction}],
    ) as stream:
        msg = stream.get_final_message()
    text = "".join(b.text for b in msg.content if b.type == "text")
    usage = msg.usage
    print(f"  [{label}] cache_read={getattr(usage, 'cache_read_input_tokens', 0)} "
          f"cache_write={getattr(usage, 'cache_creation_input_tokens', 0)} "
          f"in={usage.input_tokens} out={usage.output_tokens} stop={msg.stop_reason}")
    return text


def main():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    import anthropic

    paper = PAPER.read_text(encoding="utf-8")
    notes = NOTES.read_text(encoding="utf-8")
    digest = build_digest()

    static_block = (
        "=== PAPER (paper/full_paper.md) ===\n" + paper +
        "\n\n=== RESEARCH NOTES (RESEARCH_NOTES.md) ===\n" + notes +
        "\n\n=== RESULTS DIGEST (compact, from results/*.json) ===\n" + digest
    )

    client = anthropic.Anthropic()
    print(f"Reviewing with {MODEL}. static_block chars={len(static_block)}")

    sections = []
    for label, instruction in GROUPS:
        print(f"Running concern group: {label}")
        body = review_group(client, label, instruction, static_block)
        sections.append(f"## {label}\n\n{body.strip()}\n")

    header = (
        "# Accounting / Quantitative-Rigor Review\n\n"
        f"_Skeptical review of `paper/full_paper.md` by an LLM quantitative-analyst "
        f"reviewer ({MODEL}). Findings are organised by concern group; each carries a "
        f"severity (CRITICAL / IMPORTANT / MINOR), the location in the paper, the concern, "
        f"and a suggested fix._\n\n"
    )
    OUT.write_text(header + "\n".join(sections), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
