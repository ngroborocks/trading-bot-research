"""
build_summary.py — consolidate every module's results into one master comparison.

Reads results/module_01c.json, module_02.json, module_03.json, module_04.json,
flattens to (category, module, ticker, metrics), writes results/master_comparison.json,
and prints a Markdown table (grouped by ticker, sorted by Calmar) plus the best
performer per category. Pure aggregation of already-saved results — re-runnable.
"""

import json
from pathlib import Path

CATEGORY = {  # module label -> (category, human description)
    "buyhold": ("reference", "buy & hold"),
    "01a":     ("edgar", "keyword EDGAR"),
    "01c-i":   ("edgar", "FinBERT fine-tuned"),
    "01c-ii":  ("edgar", "DistilBERT"),
    "01c-iii": ("edgar", "Claude (blocked)"),
    "04":      ("edgar", "TF-IDF+LogReg"),
    "02a":     ("technical", "12-1 momentum"),
    "02b":     ("technical", "z-score mean-rev"),
    "02c":     ("technical", "ADX trend"),
    "03-edgar": ("news", "FinBERT EDGAR"),
    "03-news":  ("news", "FinBERT GDELT+NYT"),
    "03-all":   ("news", "FinBERT all-3"),
}

FILES = ["module_01c", "module_02", "module_03", "module_04"]


def load_all():
    rows = []
    for f in FILES:
        p = Path(f"results/{f}.json")
        if not p.exists():
            continue
        data = json.loads(p.read_text())
        for ticker, variants in data.items():
            for name, m in variants.items():
                if not isinstance(m, dict) or "error" in m:
                    continue
                cat, desc = CATEGORY.get(name, ("other", name))
                rows.append({
                    "category": cat, "module": name, "desc": desc, "ticker": ticker,
                    "total_return": m.get("total_return"), "sharpe": m.get("sharpe_ratio"),
                    "max_dd": m.get("max_drawdown"), "calmar": m.get("calmar_ratio"),
                    "win_rate": m.get("win_rate"), "trades": m.get("num_trades"),
                })
    # de-dup (buyhold/01a appear in multiple files for the same ticker) — keep first
    seen, uniq = set(), []
    for r in rows:
        key = (r["module"], r["ticker"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    return uniq


def fmt(rows):
    by_ticker = {}
    for r in rows:
        by_ticker.setdefault(r["ticker"], []).append(r)

    lines = []
    for ticker in ["AAPL", "GE", "SPY"]:
        if ticker not in by_ticker:
            continue
        rs = sorted(by_ticker[ticker], key=lambda x: (x["calmar"] if x["calmar"] == x["calmar"] else -9))
        rs = rs[::-1]
        lines.append(f"\n### {ticker}\n")
        lines.append("| module | strategy | return | Sharpe | MaxDD | Calmar | trades |")
        lines.append("|---|---|---|---|---|---|---|")
        for r in rs:
            ret = f"{r['total_return']*100:,.0f}%" if r["total_return"] is not None else "—"
            win = ""
            lines.append(f"| {r['module']} | {r['desc']} | {ret} | {r['sharpe']:.2f} | "
                         f"{r['max_dd']*100:.1f}% | {r['calmar']:.2f} | {r['trades']} |")
    return "\n".join(lines)


def best_per_category(rows):
    out = {}
    for r in rows:
        if r["module"] == "buyhold":
            continue
        key = (r["category"], r["ticker"])
        if key not in out or (r["calmar"] or -9) > (out[key]["calmar"] or -9):
            out[key] = r
    return out


def main():
    rows = load_all()
    Path("results").mkdir(exist_ok=True)
    Path("results/master_comparison.json").write_text(json.dumps(rows, indent=2, default=str))
    print(fmt(rows))
    print("\n\n### Best (by Calmar) per category × ticker\n")
    for (cat, ticker), r in sorted(best_per_category(rows).items()):
        print(f"- {cat:10s} {ticker:4s}: {r['module']} ({r['desc']}) "
              f"Calmar {r['calmar']:.2f}, Sharpe {r['sharpe']:.2f}, MaxDD {r['max_dd']*100:.1f}%")


if __name__ == "__main__":
    main()
