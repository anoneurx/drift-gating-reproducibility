#!/bin/bash
# F1 frozen clean rerun (PLAN_FROZEN_RUN.md). Resumable: rerun after any interruption.
cd "$(dirname "$0")/../.." || exit 1
mkdir -p .work results/frozen
exec 9> .work/frozen.lock; flock -n 9 || { echo "already running"; exit 1; }
export WORKERS="${WORKERS:-8}"
python3 reproduction/frozen/run_frozen.py meta || exit 1
for c in holdout independent independent2; do python3 reproduction/frozen/run_frozen.py $c || exit 1; done
python3 reproduction/frozen/run_frozen.py followups || exit 1
echo "ALL DONE $(date)"
