#!/bin/bash
# Incremental driver: convert arrivals, run pairs, then PA runs and analysis. File-based waits only.
cd "$(dirname "$0")/../.."
export HOLDOUT_TMP="$HOME/.cache/ind2_tmp" WORKERS=6
LOG=results/independent2/driver.log
while true; do
  python3 -I reproduction/independent2/convert_ind2.py >> $LOG 2>&1 || echo "CONVERT_ERROR" >> $LOG
  python3 reproduction/independent2/run_ind2.py >> $LOG 2>&1 || echo "RUN_ERROR" >> $LOG
  final=$(python3 -c "import json;print(json.load(open('traces_independent2/selection_status.json'))['all_final'])")
  if grep -q DOWNLOAD_DONE traces_independent2/download_resumable.log 2>/dev/null; then dl_done=1; else dl_done=0; fi
  if [ "$final" = "True" ]; then
    python3 -I reproduction/independent2/convert_ind2.py >> $LOG 2>&1
    python3 reproduction/independent2/run_ind2.py >> $LOG 2>&1 || echo "RUN_ERROR" >> $LOG
    break
  fi
  if [ "$dl_done" -ge 1 ]; then
    python3 -I reproduction/independent2/convert_ind2.py >> $LOG 2>&1
    python3 reproduction/independent2/run_ind2.py >> $LOG 2>&1 || echo "RUN_ERROR" >> $LOG
    final=$(python3 -c "import json;print(json.load(open('traces_independent2/selection_status.json'))['all_final'])")
    [ "$final" = "True" ] || echo "DOWNLOAD_DONE_BUT_NOT_FINAL" >> $LOG
    break
  fi
  sleep 60
done
python3 reproduction/independent2/run_pa2.py >> $LOG 2>&1 || echo "PA_ERROR" >> $LOG
python3 reproduction/independent2/analyze_ind2.py >> $LOG 2>&1 || echo "ANALYZE_ERROR" >> $LOG
echo DRIVER_DONE >> $LOG
