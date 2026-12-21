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
$P -m experiments.r6_analysis "$(last r6_traces)" "$(last r6_synthetic)" "$(last r6_app)" "$(last r6_app_repeat)" > /dev/null
$P -m experiments.r6_analysis r6e "$(last r6e)" > /dev/null
$P -m experiments.headroom > /dev/null
$P -m experiments.verify_r6
$P -m experiments.r7_analysis "$(last r7_replication)" > /dev/null
$P -m experiments.r7_analysis r7b "$(last r7b_arm_redis)" "$(last r7b_arm_valkey)" "$(last r7b_x86_valkey)" > /dev/null
$P -m experiments.verify_r7
$P -m experiments.r8_analysis "$(last r8_fresh)" > /dev/null
$P -m experiments.r8_analysis r8b "$(last r8b)" > /dev/null
$P -m experiments.verify_r8
$P submission/make_tables.py
$P submission/make_figures.py
$P submission/check_numbers.py
git diff --stat -- results/r5 results/r6 results/r7 results/r8   # empty if the saved analysis files are what the raw data gives
