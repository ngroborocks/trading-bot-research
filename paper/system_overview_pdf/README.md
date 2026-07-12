# system_overview_pdf — LaTeX/PDF build of `paper/SYSTEM_OVERVIEW.md`

A compile-ready LaTeX sibling of the main manuscript (`paper/latex/`), matching its visual family
(11pt article, 1-inch margins, booktabs, hyperref). **Build/docs only** — content is transcribed
from `paper/SYSTEM_OVERVIEW.md` verbatim; no new claims, honest-null framing (D8) preserved.

## Compile (Overleaf — pdflatex is not installed locally)

1. Upload `system_overview.zip` to Overleaf (New Project → Upload Project).
2. Set the main file to `main.tex` if not auto-detected.
3. **Recompile.** One pass is enough (no bibliography/cross-refs).

`main.pdf` is not committed and is not faked — Overleaf produces it. (Same policy as the main
paper: no local pdflatex, so no local PDF.)

## Contents

| Path | What |
|---|---|
| `main.tex` | the document (pure ASCII; Unicode lives in the rendered diagrams) |
| `figures/*.pdf` | the three diagrams as vector PDF — what `\includegraphics` pulls in |
| `figures/*.svg` | the same diagrams as SVG (per request; unused by pdflatex) |
| `diagrams/*.mmd` | Mermaid sources for the three diagrams |
| `diagrams/*-config.json` | mermaid-cli render + puppeteer configs |
| `system_overview.zip` | the Overleaf-ready bundle (regenerate with the script below) |

The three diagrams (Mermaid → vector) are the §2 system flowchart, the §4 daily-16:05 sequence
diagram, and the §5 tiered-LLM routing graph.

## Regenerate the diagrams (needs Node; renders on the machine, not Overleaf)

```bash
cd paper/system_overview_pdf
for d in system_flowchart daily_loop llm_routing; do
  npx -y @mermaid-js/mermaid-cli -i diagrams/$d.mmd -o figures/$d.pdf --pdfFit \
    -c diagrams/mermaid-config.json -p diagrams/puppeteer-config.json -b white
  npx -y @mermaid-js/mermaid-cli -i diagrams/$d.mmd -o figures/$d.svg \
    -c diagrams/mermaid-config.json -p diagrams/puppeteer-config.json -b white
done
python build_system_overview_zip.py
```
