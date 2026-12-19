#!/usr/bin/env bash
# Rebuild the JSA submission package from the results: figures, PDF, source zip.
# Output: submission/package/
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python submission/make_figures.py
cd submission/manuscript
rm -f main.aux main.bbl main.blg main.log main.out main.spl
pdflatex -interaction=nonstopmode main.tex >/dev/null
bibtex main >/dev/null
pdflatex -interaction=nonstopmode main.tex >/dev/null
pdflatex -interaction=nonstopmode main.tex >/dev/null
if grep -qE "^!|undefined" main.log; then grep -E "^!|undefined" main.log; exit 1; fi
cd ..
rm -rf package && mkdir -p package/figures
cp manuscript/main.pdf package/manuscript.pdf
cp manuscript/figures/*.pdf package/figures/
cp highlights.txt package/highlights.txt
cp cover_letter.md package/cover_letter.md
(cd manuscript && zip -q -r ../package/manuscript_source.zip main.tex body.tex abstract.tex \
    credit.tex ai_declaration.tex data_availability.tex references.bib main.bbl \
    elsarticle.cls elsarticle-num.bst figures/*.pdf)
python3 cover_letter_docx.py cover_letter.md package/cover_letter.docx
(cd package && sha256sum manuscript.pdf manuscript_source.zip > SHA256SUMS)
echo "package:"; ls -la package package/figures
