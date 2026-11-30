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

# Strip email addresses from all copied files
find "$DST" -type f \( -name "*.py" -o -name "*.sh" -o -name "*.md" -o -name "*.txt" -o -name "*.yaml" -o -name "*.cff" \) | while read -r f; do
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
find "$DST/drift_gating_latex_source" -type f \( -name "*.txt" -o -name "*.log" -o -name "*.aux" -o -name "*.out" \) -delete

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

# Strip absolute home paths
find "$DST" -type f \( -name "*.py" -o -name "*.sh" -o -name "*.md" \) | while read -r f; do
    sed -i 's|/home/[^/]*/[^ "'"'"']*|/workspace/artifact|g' "$f"
done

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

# Write anonymised README
cp "$SRC/README.md" "$DST/README.md"
sed -i 's/itskashie@anoneurx\.com/anonymous@review.blind/g' "$DST/README.md"
sed -i '/git clone https:\/\/github.com\/anoneurx\/drift-gating-reproducibility/d' "$DST/README.md"
sed -i 's|cd drift-gating-reproducibility|# Run commands from the extracted artifact root.|' "$DST/README.md"
sed -i 's|https://github.com/anoneurx/drift-gating-reproducibility|repository link withheld for double-blind review|g' "$DST/README.md"
sed -i '/note    = {Manuscript under review\./c\  note    = {Manuscript under double-blind review; artifact link withheld.}' "$DST/README.md"
sed -i 's|https://github.com/anoneurx/drift-gating-reproducibility|repository link withheld for double-blind review|' "$DST/REPRODUCIBILITY.md"

echo "Done.  Anonymised artifact is in: $DST"
echo "Verify before upload:"
echo "  grep -rn 'kashie\|anoneurx\|@' $DST --include='*.md' --include='*.py' --include='*.yaml'"
