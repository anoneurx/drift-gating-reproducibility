#!/usr/bin/env bash
# Regenerate every number, table and figure of the paper from the raw results, then check the text.
#   submission/regenerate.sh          analyses, verification, tables, figures, number check
# submission/build.sh does the same for the PDF and the submission package.
set -euo pipefail
cd "$(dirname "$0")/.."
P=.venv/bin/python
last() { for d in $(ls -d results/"$1"/2* | sort -r); do [ -f "$d/DONE" ] && { echo "$d"; return; }; done; return 1; }
$P -m experiments.redis.r5_analysis "$(last r5a)" "$(last r5b)" > /dev/null
for b in r5c r5d r5e r5f r5g; do $P -m experiments.r5_analysis2 $b "$(last $b)" > /dev/null; done
$P -m experiments.redis.starting_effect > /dev/null
$P -m experiments.verify_results > /dev/null || { echo "verify_results found mismatches"; exit 1; }
$P -m experiments.verify_r5
$P submission/make_tables.py
$P submission/make_figures.py
$P submission/check_numbers.py
git diff --stat -- results/r5   # empty if the saved analysis files are what the raw data gives
