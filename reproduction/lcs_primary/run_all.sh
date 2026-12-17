#!/bin/bash
# Resumable: rerun after any interruption; finished pairs are skipped.
cd "$(dirname "$0")/../.." || exit 1
exec 9> .work/run_all.lock; flock -n 9 || { echo "already running"; exit 1; }
export WORKERS="${WORKERS:-8}"
for c in independent independent2 holdout; do python3 reproduction/lcs_primary/run_corpus_lcs.py $c || exit 1; done
python3 reproduction/lcs_primary/run_followups_lcs.py || exit 1
echo "ALL DONE $(date)"
