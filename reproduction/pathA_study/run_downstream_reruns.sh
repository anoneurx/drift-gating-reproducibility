#!/usr/bin/env bash
# Regenerate every S3-FIFO-referencing results/raw/*.csv in place using the
# fixed simulator, then rebuild the calibrated-cost chain in dependency order.
#
# Canonical raw outputs are overwritten. Nothing is committed or pushed.
#
# Usage:
#   PATH_A_TMP=/home/kashie/agent2_scratch reproduction/pathA_study/run_downstream_reruns.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

SCRATCH="${PATH_A_TMP:-/home/kashie/agent2_scratch}"
export TMPDIR="$SCRATCH"
mkdir -p "$SCRATCH"

RAW="$ROOT/results/raw"
P="reproduction/pathA_study"
WORKERS="${WORKERS:-8}"
WINDOWS="${WINDOWS:-5000,10000,25000,50000,100000}"

echo "[$(date -Is)] build fixed simulator"
g++ -O2 -std=c++17 -o "$ROOT/src/pathA_sim" "$ROOT/src/pathA_sim.cpp"

echo "[$(date -Is)] oracle study (W=50k + W=100k)"
python3 "$P/run_study.py" --mode oracle --results-dir "$RAW" --workers "$WORKERS"

echo "[$(date -Is)] policy pool comparison"
rm -f "$RAW/policy_pool_static.csv" "$RAW/policy_pool_oracle.csv"
python3 "$P/run_pool_comparison.py" --workers "$WORKERS" \
  --static-output "$RAW/policy_pool_static.csv" \
  --oracle-output "$RAW/policy_pool_oracle.csv"

echo "[$(date -Is)] switch-cost sensitivity + controller diagnostics"
python3 "$P/run_sensitivity.py" --results-dir "$RAW" --workers "$WORKERS"

echo "[$(date -Is)] reviewer fixes (finesweep + shadow + pool21)"
python3 "$P/run_reviewer_fixes.py" --results-dir "$RAW" --workers "$WORKERS"

echo "[$(date -Is)] controllers"
python3 "$P/run_study.py" --mode controllers --results-dir "$RAW" --workers "$WORKERS"

echo "[$(date -Is)] live oracle (W=50k)"
python3 "$P/run_live_oracle.py" --results-dir "$RAW" --workers "$WORKERS" \
  --window 50000 --output "$RAW/live_oracle.csv" --force

echo "[$(date -Is)] live oracle calibration sweep ($WINDOWS)"
python3 "$P/run_live_oracle.py" --results-dir "$RAW" --workers "$WORKERS" \
  --windows "$WINDOWS" --output "$RAW/live_oracle_calibration.csv" --force

echo "[$(date -Is)] switch-cost calibration"
python3 "$P/analyze_switch_costs.py" \
  --input "$RAW/live_oracle_calibration.csv" \
  --switchto-input "$RAW/switchto_bench.csv" \
  --output "$RAW/switch_cost_calibration.csv" \
  --model-output "$ROOT/results/reproduced_statistics/switch_cost_model.json"

echo "[$(date -Is)] calibrated oracle"
rm -f "$RAW/calibrated_oracle.csv"
python3 "$P/run_calibrated_oracle.py" --workers "$WORKERS" \
  --input "$RAW/switch_cost_calibration.csv" \
  --output "$RAW/calibrated_oracle.csv"

echo "[$(date -Is)] all downstream reruns done"
