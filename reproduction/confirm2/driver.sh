#!/bin/bash
# Resumable: downloads, then planted v4, then the confirm2 runs and analysis. Finished pieces are skipped.
cd "$(dirname "$0")/../.." || exit 1
exec 6> .work/confirm2.lock; flock -n 6 || { echo "already running"; exit 1; }
L=results/confirm2
( grep -q "SELECTION DONE" $L/fetch.log 2>/dev/null || python3 -u reproduction/confirm2/fetch2.py >> $L/fetch.log 2>&1 ) &
F=$!
[ -f results/planted_control_v4/summary.json ] || WORKERS=7 python3 -u reproduction/planted_v4/planted_control_v4.py >> results/planted_control_v4/run.log 2>&1 || echo "FAILED v4"
wait $F; grep -q "SELECTION DONE" $L/fetch.log || { echo "FAILED fetch"; exit 1; }
python3 -u reproduction/confirm2/run_confirm2.py >> $L/run.log 2>&1 || { echo "FAILED runs"; exit 1; }
python3 -u reproduction/confirm2/analyze_confirm2.py > $L/analysis.log 2>&1 || { echo "FAILED analysis"; exit 1; }
echo "CONFIRM2 ALL DONE $(date)"
