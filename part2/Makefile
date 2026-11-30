# Part 2 — analysis harness
#
# These targets run only deterministic analysis code on data you produce.
# They do NOT run the real-workload experiments (see PROTOCOL.md); those must
# be executed and their CSVs placed under results/.

PY ?= python3
SCRIPTS := scripts

.PHONY: selftest split stats detect reversal clean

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

clean:
	rm -f splits.csv stats.csv
