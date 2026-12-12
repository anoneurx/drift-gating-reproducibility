#!/bin/bash
# Make the corrected (count-start 0) case-study, calibration and planted-control files the canonical ones.
# The superseded files are moved to results/count1_superseded/, never deleted.
set -e
cd "$(dirname "$0")/../.."
A=results/count1_superseded; mkdir -p $A/raw $A/reproduced_statistics $A/tables
N=results/count_fix
inst() { [ -s "$1" ] || { echo "MISSING $1"; exit 1; }; [ -e "$3" ] || cp -p "$2" "$3"; cp "$1" "$2"; }
for f in state_aware state_aware_modern5 state_aware_modern6 state_aware_mid state_aware_mid_modern5 state_aware_mid_modern6 live_oracle; do
  inst $N/case_study/$f.csv results/raw/$f.csv $A/raw/$f.csv; done
for f in live_oracle_calibration switch_cost_calibration calibrated_oracle; do
  inst $N/calibration/$f.csv results/raw/$f.csv $A/raw/$f.csv; done
inst $N/calibration/switch_cost_model.json results/reproduced_statistics/switch_cost_model.json $A/reproduced_statistics/switch_cost_model.json
inst $N/calibration/calibrated_oracle_summary.json results/reproduced_statistics/calibrated_oracle_summary.json $A/reproduced_statistics/calibrated_oracle_summary.json
inst $N/calibration/switch_cost_calibrated_results.tex drift_gating_latex_source/switch_cost_calibrated_results.tex $A/tables/switch_cost_calibrated_results.tex
for f in state_aware_summary.json state_aware_summary.csv casestudy_modern5.json ideal_migration_summary.json; do [ -e $A/reproduced_statistics/$f ] || cp -p results/reproduced_statistics/$f $A/reproduced_statistics/; done
for f in state_aware_results.tex ideal_migration_results.tex; do [ -e $A/tables/$f ] || cp -p drift_gating_latex_source/$f $A/tables/; done
for v in "1 planted_control" "2 planted_control_v2" "3 planted_control_v3"; do set -- $v
  [ -e $A/$2 ] || cp -rp results/$2 $A/$2; cp $N/planted_v$1/* results/$2/; done
P=reproduction/pathA_study
python3 $P/analyze_state_aware.py --force > /dev/null
python3 $P/casestudy_modern5.py > /dev/null
rm -f results/reproduced_statistics/ideal_migration_summary.json drift_gating_latex_source/ideal_migration_results.tex  # archived above
python3 $P/analyze_ideal_migration.py > /dev/null
python3 $P/make_planted_v2_table.py > /dev/null
python3 reproduction/make_fig_replay_direction.py
python3 reproduction/material_pairs/count_material_pairs.py --lcs
echo "INSTALLED"
