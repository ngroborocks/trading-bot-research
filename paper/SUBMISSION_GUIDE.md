# Submission Guide

The compiled artifacts live in `paper/latex/` (`arxiv_submission.zip` bundles the
sources + figures). Full venue analysis with verified deadlines: `paper/venue_targets.md`.
Cover letter: `paper/arxiv_cover_letter.md`.

> **Status update (Session 16).** The venue analysis below still holds. Since the manuscript was
> drafted, the project grew to **80 findings (F01–F80)** with stronger rigor — *pre-registration*
> (designs committed before OOS), multiple-comparison correction, and a **live Alpaca paper**
> deployment of the champion stack — all reinforcing the same negative result. These strengthen the
> submission (rigor + a working artifact); they live in `paper/supplements/` and do not change the
> manuscript's conclusions. Submit the manuscript as-is and cite the supplements for the extensions.

## Recommended sequence (from `venue_targets.md`)

1. **SSRN preprint — do this first.** Free, no endorser, no affiliation gate, indifferent
   to negative results, citable immediately. Upload the compiled PDF (+ optionally a data/code link).
2. **arXiv preprint.** *Caveat (verified):* arXiv q-fin requires **endorsement** for
   first-time unaffiliated submitters (institutional email alone no longer qualifies as of
   Jan 2026). Seek an endorser, or rely on SSRN until one is found.
3. **A workshop / competition or open-access journal** (see `venue_targets.md`): e.g. the
   Regeneron Science Talent Search (purpose-built for a solo high-school researcher), or
   PLOS ONE (explicitly publishes rigorous negative results).

## arXiv submission steps

1. **Compile locally first** (the build machine has no LaTeX): install TeX Live or MiKTeX, then
   ```
   cd paper/latex && pdflatex main && bibtex main && pdflatex main && pdflatex main
   ```
   This produces `main.pdf` and, importantly, `main.bbl`.
2. **Add `main.bbl` to the zip** (arXiv's AutoTeX is most reliable when the `.bbl` is included;
   it will otherwise run BibTeX on `bibliography.bib`). Re-zip `main.tex`, `sections/`,
   `figures/`, `bibliography.bib`, and `main.bbl`.
3. Go to arxiv.org → Submit → upload the zip. Verify the auto-build PDF on the preview.
4. **Categories:** primary **q-fin.TR** (Trading and Market Microstructure); cross-list
   **q-fin.PM** (Portfolio Management), **q-fin.ST** (Statistical Finance), and **cs.LG**
   (the ML/LLM components).
5. Edit author/affiliation/ORCID in `main.tex` before submitting (currently a placeholder).

## SSRN submission steps

1. Create an SSRN account (free, no endorsement).
2. New submission → upload the compiled `main.pdf`; paste the abstract (`sections_md/abstract.md`).
3. Classify under JEL/topic: Financial Economics → Investments / Market Efficiency.
4. Add a link to the GitHub repository for code/data reproducibility.

## Package contents (`paper/latex/arxiv_submission.zip`)

`main.tex`, `sections/*.tex` (11 sections), `bibliography.bib`, `figures/*.png` (34 figures),
`README.md`. **Add `main.bbl` after a local compile** (see step 2 above).

## Honest framing for any venue

This is a methods + negative-results paper. Lead with the contribution (fair single-engine
comparison; frequency-not-sentiment; the cost wall; 1/N robustness) and the intellectual
honesty (adversarial review, multiple-comparison correction, pre-registered universe) — not
with a profit claim, which the study explicitly does not make.
