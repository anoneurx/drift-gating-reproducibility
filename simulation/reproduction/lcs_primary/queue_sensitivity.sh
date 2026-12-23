#!/bin/bash
# Waits for the second confirmatory study, then reruns the older studies with the conformant S3-FIFO. Resumable.
cd "$(dirname "$0")/../.." || exit 1
exec 5> .work/sens.lock; flock -n 5 || { echo "already running"; exit 1; }
exec 6> .work/confirm2.lock; flock 6; flock -u 6
export HAP_S3FIFO=lcs TMPDIR=$HOME/.cache/hap_tmp; mkdir -p "$TMPDIR"
P=reproduction/pathA_study; O=results/lcs_primary/case_study; mkdir -p $O
[ -f results/lcs_primary/planted_v1/planted_summary.json ] || python3 reproduction/lcs_primary/run_case_lcs.py planted || echo "FAILED planted"
[ -f $O/controllers.csv ] || python3 $P/run_study.py --workers 8 --results-dir $O || echo "FAILED study"
[ -f $O/controllers_modern6.csv ] || python3 reproduction/lcs_primary/run_case_lcs.py controllers6m || echo "FAILED c6m"
for p in modern5 modern6; do [ -f $O/state_aware_$p.csv ] || { python3 $P/run_state_aware.py --pools $p --workers 8 --output $O/sa.part && mv $O/sa.part $O/state_aware_$p.csv; } || { echo "FAILED sa $p"; rm -f $O/sa.part; }; done
[ -f $O/state_aware.csv ] || { python3 $P/run_state_aware.py --workers 8 --output $O/sa.part && mv $O/sa.part $O/state_aware.csv; } || { echo "FAILED sa"; rm -f $O/sa.part; }
if [ ! -f results/bytesim_lcs/summary.json ]; then
  rm -f results/bytesim_lcs/rows.csv
  export BYTESIM_BIN="$PWD/.work/bytesim_new" BYTESIM_OUT="$PWD/results/bytesim_lcs"
  { WORKERS=8 python3 reproduction/bytesim/run_bytesim.py && python3 reproduction/bytesim/analyze_bytes.py; } || echo "FAILED bytes"
fi
WORKERS=4 python3 reproduction/bytesim/lcs_sized_conformance.py || echo "FAILED conformance"
echo "SENSITIVITY DONE $(date)"
