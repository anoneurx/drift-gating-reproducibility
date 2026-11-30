# Part 2: Strengthen the Research — Execution Program

This directory contains the **plan + runnable analysis harness** for turning the
current headroom study into a Q1-grade submission. It contains **no fabricated
results**: every script is deterministic, self-tested, and runs on data you
produce. The experiments that require real workloads / a kernel prototype are
specified in [`PROTOCOL.md`](PROTOCOL.md) and must be executed (they cannot be
invented).

## What maps to your Part‑2 list

| # | Part‑2 request | Where it lives | Status |
|---|---|---|---|
| 1 | Real workloads as main evidence | `PROTOCOL.md` §2; `tracer/capture_app_traces.py`; `configs/part2.yaml` | harness ready, **run required** |
| 2 | Attainable gain (global / per‑trace / best‑case switching, state carried) | reuse `reproduction/pathA_study/run_study.py`, `run_belady.py`, `run_live_oracle.py` | scripts exist, **run on new corpus** |
| 3 | Better controller (gradual drift, fewer false alarms, cost‑aware) | `PROTOCOL.md` §4 | design ready, **implement + run** |
| 4 | Prove drift trigger causes benefit (same # shadow evals) | `PROTOCOL.md` §5 | design ready, **run** |
| 5 | Validated baselines + real Linux MGLRU | `PROTOCOL.md` §6; `tests/external_validation/` | validation harness exists |
| 6 | Fair tuning (train/val/test, whole‑app holdout) | `scripts/split_holdout.py` | **runnable** |
| 7 | Realistic detection (precision/recall/delay/FAR) | `scripts/detection_metrics.py` | **runnable** |
| 8 | System impact (faults, throughput, p99, CPU, RSS) | `PROTOCOL.md` §8 | design + template |
| 9 | Sound statistics (app as unit, CI, Holm, MUG) | `scripts/cluster_stats.py` | **runnable** |
| 10 | Novelty + reproducibility/DOI | `PROTOCOL.md` §1, §10 | design |

## The Q1 bar (from review) → how we test it

- **Attainable gain on real workloads** → DP oracle on the holdout real corpus (§2).
- **Controller captures a meaningful share on unseen apps** → `cluster_stats.py` MUG test on whole-application test split.
- **Better MR at similar cost, or similar MR at lower cost** → Pareto + MUG, per‑app clusters (§9).
- **Trigger itself causes the benefit** → equal‑budget trigger ablation (§5).
- **Real‑system results + repeatable study** → prototype + kernel MGLRU, DOI (§8, §10).
- **Conclusions match evidence** → pre‑registered MUG + Holm‑corrected CIs decide the wording.

## Reversal metric (previously undefined)

Defined and implemented in `scripts/reversal_metrics.py`:
- **Reversal rate**: fraction of switches that return to a policy used within the
  previous *K* windows (a flip‑flop A→B→A). Signals controller instability.
- **Harmful‑switch rate**: fraction of switches whose dwell window increased
  misses vs. staying (`chosen_miss > incumbent_miss`). Signals bad switches.

## Quick start

```bash
cd part2
make selftest          # runs all four analysers on synthetic data (CI gate)
python3 scripts/split_holdout.py --manifest ../reproduction/app_traces/manifest.csv --out splits.csv
python3 scripts/cluster_stats.py --results results.csv --reference S3-FIFO --mug 0.02
python3 scripts/detection_metrics.py --events events.csv --tol 20000
python3 scripts/reversal_metrics.py --sequence seq.csv --k 2
```

## Validation on the current corpus

The harness is deterministic and self-tested (`make selftest` → 4/4). As a
sanity check it also runs unchanged on the **real** `results/raw/controllers.csv`
from the headroom study: viewing `(trace, capacity)` as the pair and `family` as
the cluster, `cluster_stats.py` reports every online controller at **+0.011 to
+0.014 worse** than `S3-FIFO` (positive delta), **no** method clears the 0.02 MUG,
and Holm-corrected `p = 1.000` — i.e. it reproduces the paper's headline
conclusion from raw data, not a claim baked into the script.

**Corpus caveat.** The checked-in manifest currently holds only 3 independent
applications (`git`, `python`, `sqlite`), so `split_holdout.py` yields 1/1/1
families. Part 2 requires **≥ 10** independent applications before the test
split is statistically meaningful; add traces via `tracer/capture_app_traces.py`
(and `configs/part2.yaml: corpus.min_independent_applications`).

## Config

All tunables (capacities, windows, MUG, alpha, bootstrap B, seeds, scenario
jitter) are in [`configs/part2.yaml`](configs/part2.yaml). Training/validation/test
is split **by whole application** — never by window — so no application leaks
across splits.
