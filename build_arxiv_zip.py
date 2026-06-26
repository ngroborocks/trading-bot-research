"""
build_arxiv_zip.py — bundle the LaTeX sources + figures into paper/latex/arxiv_submission.zip.

The zip is a derived artifact (gitignored) — regenerate it anytime with:
    python build_arxiv_zip.py
After a local `pdflatex; bibtex; pdflatex; pdflatex`, add the generated main.bbl to the
zip (arXiv's AutoTeX prefers the .bbl present) — see paper/SUBMISSION_GUIDE.md.
"""

import zipfile
from pathlib import Path

LX = Path("paper/latex")


def main():
    out = LX / "arxiv_submission.zip"
    files = [LX / "main.tex", LX / "bibliography.bib", LX / "README.md"]
    files += sorted((LX / "sections").glob("*.tex"))
    files += sorted((LX / "figures").rglob("*.png"))
    if (LX / "main.bbl").exists():
        files.append(LX / "main.bbl")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, arcname=str(f.relative_to(LX)))
    print(f"{out}: {len(files)} files, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
