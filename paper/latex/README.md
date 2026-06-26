# LaTeX build (arXiv-ready)

The paper is assembled from `main.tex`, which `\input`s the 11 files in `sections/`,
pulls figures from `figures/` (set via `\graphicspath`), and cites `bibliography.bib`.

## Compile

`pdflatex` is **not installed on the build machine** (Windows), so the PDF was not
rendered here. Compile with any TeX distribution (TeX Live / MiKTeX), or upload to
Overleaf / arXiv which compile it directly:

```
cd paper/latex
pdflatex main
bibtex   main
pdflatex main
pdflatex main
```
(or simply `latexmk -pdf main.tex`).

## Static verification (passed; `paper/latex/` self-check)

- All 11 `\input` sections present: abstract, introduction, methodology, modules,
  agents, portfolio_layer, results, out_of_sample, discussion, conclusion, threats_to_validity.
- All 6 `\cite` keys (white2000reality, demiguel2009optimal, moskowitz2012timeseries,
  jegadeesh1993momentum, araci2019finbert, sanh2019distilbert) resolve in `bibliography.bib`.
- All 9 `\includegraphics` figures exist under `figures/`.
- No `\begin`/`\end` environment imbalances.

## Notes

- Sections were converted from the canonical `paper/full_paper.md` (post-review, post-rigor),
  not the older per-section drafts, so all Session-10/11 corrections are included.
- `packages`: amsmath, amssymb, graphicx, booktabs, float, siunitx, natbib, hyperref, geometry.
- Author/date are placeholders in `main.tex` — edit before submission.
- `sections_md/` holds the intermediate markdown split (kept for reproducibility; not compiled).
