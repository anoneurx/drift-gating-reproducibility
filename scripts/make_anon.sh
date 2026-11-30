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
repository-code: "https://example.invalid/blinded-artifact"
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
done
find "$DST/drift_gating_latex_source" -type f \( -name "*.txt" -o -name "*.log" -o -name "*.aux" -o -name "*.out" \) -delete

find "$DST/supplement" -type f -name "*.tex" 2>/dev/null | while read -r f; do
    sed -i 's/{\\large Muhammad Qasim, Hunain Tahir, Hussain Ahmad, and Mohsin Ghaffar Ghouri\\par}/{\\large Anonymous Authors\\par}/' "$f"
done

# Strip absolute home paths
find "$DST" -type f \( -name "*.py" -o -name "*.sh" -o -name "*.md" \) | while read -r f; do
    sed -i 's|/home/[^/]*/[^ "'"'"']*|/workspace/artifact|g' "$f"
done

# Remove large binaries excluded from anon copy
find "$DST" -name "*.bin" -size +5M -delete
find "$DST" -name "bzImage" -delete

# Write anonymised README
cp "$SRC/README.md" "$DST/README.md"
sed -i 's/itskashie@anoneurx\.com/anonymous@review.blind/g' "$DST/README.md"
sed -i 's/anoneurx//g' "$DST/README.md"

echo "Done.  Anonymised artifact is in: $DST"
echo "Verify before upload:"
echo "  grep -rn 'kashie\|anoneurx\|@' $DST --include='*.md' --include='*.py' --include='*.yaml'"
