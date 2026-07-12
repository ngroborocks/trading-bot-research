"""
build_system_overview_zip.py — bundle the LaTeX sources + rendered diagrams into
paper/system_overview_pdf/system_overview.zip (Overleaf-ready).

Run from the repo root or this folder:
    python paper/system_overview_pdf/build_system_overview_zip.py

Sibling of build_arxiv_zip.py. The zip is a committed deliverable (not gitignored).
"""

import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    out = HERE / "system_overview.zip"
    files = [HERE / "main.tex", HERE / "README.md"]
    files += sorted((HERE / "figures").glob("*.pdf"))
    files += sorted((HERE / "figures").glob("*.svg"))
    files += sorted((HERE / "diagrams").glob("*.mmd"))
    files += sorted((HERE / "diagrams").glob("*.json"))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, arcname=str(f.relative_to(HERE)))
    print(f"{out}: {len(files)} files, {out.stat().st_size // 1024} KB")
    for f in files:
        print("  ", f.relative_to(HERE))


if __name__ == "__main__":
    main()
