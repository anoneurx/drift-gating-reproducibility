# Part 2 — analysis harness
#
# These targets run only deterministic analysis code on data you produce.
# They do NOT run the real-workload experiments (see PROTOCOL.md); those must
# be executed and their CSVs placed under results/.

PY ?= python3
SCRIPTS := scripts

.PHONY: selftest split stats detect reversal run_studies run_ablation run_system full clean

## Run every analyser self-test (CI gate).
selftest:
	$(PY) tests/run_selftests.py

## Split a trace manifest into whole-application train/val/test sets.
split:
	$(PY) $(SCRIPTS)/split_holdout.py \
		--manifest ../reproduction/app_traces/manifest.csv \
		--out splits.csv --seed 42

## App-clustered CIs + Holm + MUG test (input: trace,family,method,miss_ratio).
stats:
	$(PY) $(SCRIPTS)/cluster_stats.py \
		--results results.csv --reference S3-FIFO --mug 0.02 --out stats.csv

## Precision / recall / detection delay / false alarms.
detect:
	$(PY) $(SCRIPTS)/detection_metrics.py --events events.csv --tol 20000

## Reversal and harmful-switch rates.
reversal:
	$(PY) $(SCRIPTS)/reversal_metrics.py --sequence seq.csv --k 2

## Full Part-2 real-workload pipeline: capture -> run -> analyse (needs results/).
run_studies:
	$(PY) run_real_study.py --workers 8
	$(PY) analyze_real_study.py

## Controller-component ablation over the real corpus.
run_ablation:
	$(PY) run_ablation.py --workers 8

## Real-system impact benchmark (userspace mmap policy prototype).
run_system:
	$(PY) run_system_impact.py

## Everything the paper needs for the real-corpus numbers.
full:
	$(PY) capture_real_apps.py --selftest
	$(PY) run_real_study.py --workers 8
	$(PY) analyze_real_study.py
	$(PY) run_ablation.py --workers 8
	$(PY) run_system_impact.py

clean:
	rm -f splits.csv stats.csv results/_tmp results/_det_tmp results/_abl_tmp results/_sysio
	rm -rf results/_tmp results/_det_tmp results/_abl_tmp results/_sysio
