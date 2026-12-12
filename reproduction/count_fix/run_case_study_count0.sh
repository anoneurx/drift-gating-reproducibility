#!/bin/bash
# Case-study P2/P6 and planted v1/v2 after the migration-count correction. Waits for the main chain. Resumable per step.
cd "$(dirname "$0")/../.." || exit 1
exec 8> .work/count_fix.lock; flock -n 8 || { echo "already running"; exit 1; }
exec 9> .work/run_all.lock; flock 9; flock -u 9
O=results/count_fix/case_study; mkdir -p $O; P=reproduction/pathA_study
step() { local out=$1; shift; [ -f "$out" ] && return 0; echo "start $out $(date +%T)"; "$@" --output "$out.part" --workers 8 && mv "$out.part" "$out" && echo "done $out $(date +%T)" || { echo "FAILED $out"; rm -f "$out.part"; }; }
step $O/state_aware_modern5.csv python3 $P/run_state_aware.py --pools modern5
step $O/state_aware_modern6.csv python3 $P/run_state_aware.py --pools modern6
step $O/state_aware.csv python3 $P/run_state_aware.py
step $O/live_oracle.csv python3 $P/run_live_oracle.py
python3 reproduction/count_fix/run_planted_count0.py v2 v1
step $O/state_aware_mid_modern5.csv python3 $P/run_state_aware.py --pools modern5 --cost-fracs 0.05,0.1,0.25
step $O/state_aware_mid_modern6.csv python3 $P/run_state_aware.py --pools modern6 --cost-fracs 0.05,0.1,0.25
step $O/state_aware_mid.csv python3 $P/run_state_aware.py --cost-fracs 0.05,0.1,0.25
echo "COUNT FIX DONE $(date)"
