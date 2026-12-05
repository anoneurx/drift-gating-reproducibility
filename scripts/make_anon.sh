#!/usr/bin/env bash
# =============================================================================
# scripts/make_anon.sh
# Create an anonymised copy of the artifact for blind review.
# Output: artifact_anonymous/   (safe to upload as supplementary material)
# =============================================================================
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
DST="$SRC/artifact_anonymous"

echo "Creating anonymised copy in $DST ..."
rm -rf "$DST"
mkdir -p "$DST"

# Directories to copy (no large binary traces)
DIRS=(src tracer configs scripts traces results figures tests supplement drift_gating_latex_source reproduction/pathA_study)
for d in "${DIRS[@]}"; do
    if [[ -d "$SRC/$d" ]]; then
        mkdir -p "$DST/$(dirname "$d")"
        cp -r "$SRC/$d" "$DST/$d"
    fi
done

# Top-level files
for f in Makefile LICENSE requirements.txt environment.md README.md REPRODUCIBILITY.md CITATION.cff; do
    [[ -f "$SRC/$f" ]] && cp "$SRC/$f" "$DST/$f"
done

# CITATION.cff — replace author metadata for blind review
cat > "$DST/CITATION.cff" <<'EOF'
cff-version: 1.2.0
message: "If you use this artifact, please cite the anonymised manuscript below."
title: "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study"
type: software
authors:
  - name: "Anonymous Authors"
license: MIT
EOF

# Drop local backups; they are not part of the artifact.
find "$DST" -type f \( -name "*.bak" -o -name "*.bak-*" \) -delete

# Strip email addresses from all copied text files (including LaTeX sources).
find "$DST" -type f \( -name "*.py" -o -name "*.sh" -o -name "*.md" -o -name "*.txt" -o -name "*.yaml" -o -name "*.yml" -o -name "*.cff" -o -name "*.tex" -o -name "*.bib" -o -name "*.json" -o -name "*.csv" \) | while read -r f; do
    sed -i 's/[a-zA-Z0-9._%+-]*@[a-zA-Z0-9.-]*\.[a-zA-Z]\{2,\}/anonymous@review.blind/g' "$f"
done

# Strip author and affiliation metadata from manuscript sources
find "$DST/drift_gating_latex_source" -type f -name "*.tex" 2>/dev/null | while read -r f; do
    sed -i 's/pdfauthor={[^}]*}/pdfauthor={Anonymous Authors}/' "$f"
    sed -i 's/{\\large Muhammad Qasim, Hunain Tahir, Hussain Ahmad, and Mohsin Ghaffar Ghouri\\par}/{\\large Anonymous Authors\\par}/' "$f"
    sed -i '/\\footnotesize University of Management and Technology/d' "$f"
    sed -i '/M\\.\\ Qasim is also with the Anoneurx Research Lab/d' "$f"
    sed -i '/Corresponding author:/d' "$f"
    sed -i 's|\\url{https://github.com/anoneurx/drift-gating-reproducibility}|\\textit{anonymized supplementary material}|g' "$f"
done
find "$DST/drift_gating_latex_source" -type f \( -name "*.txt" -o -name "*.log" -o -name "*.aux" -o -name "*.out" -o -name "P2_hits.md" \) -delete

find "$DST/supplement" -type f -name "*.tex" 2>/dev/null | while read -r f; do
    sed -i 's/pdfauthor={[^}]*}/pdfauthor={Anonymous Authors}/' "$f"
    sed -i 's/{\\large Muhammad Qasim, Hunain Tahir, Hussain Ahmad, and Mohsin Ghaffar Ghouri\\par}/{\\large Anonymous Authors\\par}/' "$f"
    sed -i 's|\\url{https://github.com/anoneurx/drift-gating-reproducibility}|\\textit{anonymized supplementary material}|g' "$f"
    sed -i 's/in the project git repository in \\path{PATH_A_STUDY_PROTOCOL.md} (commit \\path{ab5841c})/in the supplementary protocol record/' "$f"
done
find "$DST/drift_gating_latex_source" -type f -name "supplement.tex" -exec sed -i 's/in the project git repository in \\path{PATH_A_STUDY_PROTOCOL.md} (commit \\path{ab5841c})/in the supplementary protocol record/' {} +

if [[ -f "$DST/drift_gating_latex_source/main_template.tex" ]]; then
    python3 - "$DST/drift_gating_latex_source/main_template.tex" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8").splitlines()
for index, line in enumerate(lines):
    if line.startswith(r"\textbf{Reproducibility and data availability.}"):
        lines[index] = (
            r"\textbf{Reproducibility and data availability.} An anonymized artifact "
            "containing source code, analysis scripts, data manifests, and supplementary "
            "material accompanies this submission. Repository identifiers are withheld "
            "for double-blind review."
        )
text = "\n".join(lines) + "\n"
start = text.find(r"\section*{Author contributions}")
end = text.find("%%BIBLIOGRAPHY%%", start)
if start != -1 and end != -1:
    replacement = (
        r"\section*{Author contributions}" "\n"
        "Author contributions are withheld for double-blind review.\n\n"
        r"\section*{Data availability}" "\n"
        "An anonymized artifact accompanies this submission.\n\n"
    )
    path.write_text(text[:start] + replacement + text[end:], encoding="utf-8")
PY
fi

# Strip absolute repository/home paths from all text artifacts.
find "$DST" -type f \( -name "*.py" -o -name "*.sh" -o -name "*.md" -o -name "*.json" -o -name "*.csv" -o -name "*.yaml" -o -name "*.yml" -o -name "*.txt" -o -name "*.tex" \) | while read -r f; do
    sed -i "s|$SRC|/workspace/artifact|g" "$f"
    sed -i 's|/home/[^/]*/[^ "'"'"']*|/workspace/artifact|g' "$f"
done

# Drop bytecode caches copied from the working tree.
find "$DST" -type d -name "__pycache__" -prune -exec rm -rf {} +
find "$DST" -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

# Remove large binaries excluded from anon copy
find "$DST" -name "*.bin" -size +5M -delete
find "$DST" -name "bzImage" -delete

# Rebuild the manuscript and its Word copy from the anonymized source.
(
    cd "$DST/drift_gating_latex_source"
    rm -f main_template.pdf supplement.pdf supplement.tex
    python3 build.py
)
python3 "$SRC/reproduction/make_docx_from_pdf.py" \
    "$DST/drift_gating_latex_source/main.pdf" \
    "$DST/drift_gating_latex_source/main.docx"

# Drop build artifacts and bytecode created by the anonymous rebuild.
find "$DST" -type f \( -name "*.aux" -o -name "*.log" -o -name "*.out" -o -name "*.toc" -o -name "*.lof" -o -name "*.lot" -o -name "*.fls" -o -name "*.fdb_latexmk" -o -name "*.synctex.gz" \) -delete
find "$DST" -type d -name "__pycache__" -prune -exec rm -rf {} +
find "$DST" -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

# Write anonymised README
cp "$SRC/README.md" "$DST/README.md"
sed -i 's/itskashie@anoneurx\.com/anonymous@review.blind/g' "$DST/README.md"
sed -i '/git clone https:\/\/github.com\/anoneurx\/drift-gating-reproducibility/d' "$DST/README.md"
sed -i 's|cd drift-gating-reproducibility|# Run commands from the extracted artifact root.|' "$DST/README.md"
sed -i 's|https://github.com/anoneurx/drift-gating-reproducibility|repository link withheld for double-blind review|g' "$DST/README.md"
sed -i '/note    = {Manuscript under review\./c\  note    = {Manuscript under double-blind review; artifact link withheld.}' "$DST/README.md"
sed -i 's|https://github.com/anoneurx/drift-gating-reproducibility|repository link withheld for double-blind review|' "$DST/REPRODUCIBILITY.md"

# Keep the extracted anonymous artifact's document targets self-contained.
cp "$SRC/reproduction/make_docx_from_pdf.py" "$DST/reproduction/make_docx_from_pdf.py"
python3 - "$DST/Makefile" "$DST/README.md" <<'PY'
from pathlib import Path
import sys

makefile_path, readme_path = map(Path, sys.argv[1:])
makefile = makefile_path.read_text(encoding="utf-8")
makefile = makefile.replace("\tbash scripts/make_anon.sh\n", "", 1)
makefile = makefile.replace(
    "\tbash scripts/make_anon.sh\n",
    '\t@echo "This extracted artifact is already anonymized."\n',
    1,
)
makefile_path.write_text(makefile, encoding="utf-8")

readme = readme_path.read_text(encoding="utf-8")
readme = readme.replace(
    "artifact_anonymous/drift_gating_latex_source/main.pdf",
    "drift_gating_latex_source/main.pdf",
)
readme = readme.replace(
    "artifact_anonymous/drift_gating_latex_source/main.docx",
    "drift_gating_latex_source/main.docx",
)
readme = readme.replace(
    "Run `make documents` to rebuild the canonical manuscript and supplement PDFs, the named Word copy, and the blind-review PDF/DOCX package. The anonymous package is generated locally in the ignored `artifact_anonymous/` directory; review it before uploading to a journal portal.",
    "Run `make documents` to rebuild the anonymous manuscript PDF and DOCX, along with the supplementary PDF. This extracted package is already anonymized.",
)
readme_path.write_text(readme, encoding="utf-8")
PY

# The packaging script contains the redaction rules themselves and is not
# required to reproduce the study, so do not include it in the blind artifact.
rm -f "$DST/scripts/make_anon.sh"

# Remove identifying metadata from copied source files, including legacy
# generators and license headers that are not part of the compiled PDFs.
python3 - "$DST" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
replacements = (
    ("Muhammad Qasim, Hunain Tahir, Hussain Ahmad, and Mohsin Ghaffar Ghouri", "Anonymous Authors"),
    ("Muhammad Qasim", "Anonymous Author"),
    ("Hunain Tahir", "Anonymous Author"),
    ("Hussain Ahmad", "Anonymous Author"),
    ("Mohsin Ghaffar Ghouri", "Anonymous Author"),
    ("University of Management and Technology (UMT), Lahore, Pakistan.", "Anonymous Institution"),
    ("University of Management and Technology", "Anonymous Institution"),
    ("Anoneurx Research Lab", "Anonymous Research Lab"),
    ("Anoneurx", "Anonymous"),
    ("anoneurx.com", "review.blind"),
    ("anoneurx", "anonymous"),
    ("https://github.com/anonymous/drift-gating-reproducibility", "repository link withheld for double-blind review"),
)

for path in root.rglob("*"):
    if not path.is_file():
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    sanitized = text
    for source, replacement in replacements:
        sanitized = sanitized.replace(source, replacement)
    if sanitized != text:
        path.write_text(sanitized, encoding="utf-8")

forbidden = (
    "Muhammad Qasim",
    "Hunain Tahir",
    "Hussain Ahmad",
    "Mohsin Ghaffar Ghouri",
    "Anoneurx",
    "anoneurx",
    "itskashie",
    "kashie",
)
leaks = []
for path in root.rglob("*"):
    if not path.is_file():
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    if any(term.lower() in text.lower() for term in forbidden):
        leaks.append(str(path.relative_to(root)))

if leaks:
    print("Identifying text remains in the anonymized artifact:", *leaks, sep="\n  ")
    sys.exit(1)
PY

echo "Done.  Anonymised artifact is in: $DST"
echo "Verify before upload:"
echo "  grep -RniE 'kashie|anoneurx|Muhammad Qasim|Hunain Tahir|Hussain Ahmad|Mohsin Ghaffar Ghouri' $DST --exclude='*.pdf' --exclude='*.docx'"
