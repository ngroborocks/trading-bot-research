# Compiling the paper

The manuscript is LaTeX under `paper/latex/` (`main.tex` + 11 `\input` sections + `bibliography.bib`
+ `figures/`). **No PDF is committed** — `pdflatex` is not installed on the build machine, so the
PDF must be produced on Overleaf or a machine with a TeX distribution. The sources are verified
compile-ready (all 11 sections present, all 9 `\includegraphics` figures present, all `\cite` keys
resolve in the bib, no environment imbalances).

## Option A — Overleaf (no local install)

1. Regenerate the bundle (optional; one is already built):
   `python build_arxiv_zip.py`  → `paper/latex/arxiv_submission.zip` (48 files, ~2.6 MB).
2. Overleaf → **New Project → Upload Project** → select `paper/latex/arxiv_submission.zip`.
3. Set the main document to `main.tex`; compiler **pdfLaTeX**. Click **Recompile**.
4. Overleaf runs BibTeX automatically; if citations show as `[?]`, recompile once more.

## Option B — Local (TeX Live / MiKTeX)

```
cd paper/latex
pdflatex main
bibtex   main
pdflatex main
pdflatex main      # second pass resolves refs/citations
```
Produces `main.pdf`. (`latexmk -pdf main.tex` does all four passes in one command.)

## Option C — arXiv submission

Use the same `arxiv_submission.zip`. See `paper/SUBMISSION_GUIDE.md` for category + endorsement
notes. arXiv runs its own AutoTeX; prefer including `main.bbl` (produced by the BibTeX step above)
in the upload so references resolve without a live BibTeX run.

## Notes

- `arxiv_submission.zip` and local build artifacts (`*.pdf/*.aux/*.bbl/*.log`) are gitignored
  (derived); rebuild with `build_arxiv_zip.py` + the commands above.
- The manuscript covers Findings through Session 11 (F01–F25 era); Sessions 12–16 results live in
  `paper/supplements/` and are intentionally **not** merged into the main manuscript (consolidation,
  not rewriting). `paper/latex/README.md` has the same build notes at the source level.
