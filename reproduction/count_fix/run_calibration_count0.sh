#!/bin/bash
# Supplement calibrated switch costs after the migration-count correction. Waits for run_case_study_count0.sh.
cd "$(dirname "$0")/../.." || exit 1
exec 7> .work/calib_fix.lock; flock -n 7 || { echo "already running"; exit 1; }
exec 8> .work/count_fix.lock; flock 8; flock -u 8
O=results/count_fix/calibration; mkdir -p $O; P=reproduction/pathA_study
[ -f $O/live_oracle_calibration.csv ] || { python3 $P/run_live_oracle.py --windows 5000,10000,25000,50000,100000 --workers 8 --output $O/lo.part && mv $O/lo.part $O/live_oracle_calibration.csv; } || { echo "FAILED live"; exit 1; }
[ -f $O/switch_cost_calibration.csv ] || python3 $P/analyze_switch_costs.py --input "$PWD/$O/live_oracle_calibration.csv" --output "$PWD/$O/switch_cost_calibration.csv" --model-output "$PWD/$O/switch_cost_model.json" || { echo "FAILED costs"; exit 1; }
[ -f $O/calibrated_oracle.csv ] || python3 $P/run_calibrated_oracle.py --input $O/switch_cost_calibration.csv --output $O/calibrated_oracle.csv --workers 8 || { echo "FAILED oracle"; exit 1; }
[ -f $O/calibrated_oracle_summary.json ] || python3 $P/summarize_calibrated_oracle.py --input $O/calibrated_oracle.csv --json-output $O/calibrated_oracle_summary.json --tex-output $O/switch_cost_calibrated_results.tex || { echo "FAILED summary"; exit 1; }
echo "CALIBRATION DONE $(date)"
