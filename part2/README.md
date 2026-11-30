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
| 1 | Real workloads as main evidence | `PROTOCOL.md` §2; `tracer/capture_app_traces.py`; `configs/part2.yaml` | **done** — 38 traces / 17 families (`part2/traces/manifest.csv`) |
| 2 | Attainable gain (global / per‑trace / best‑case switching, state carried) | reuse `reproduction/pathA_study/run_study.py`, `run_belady.py`, `run_live_oracle.py`; `scripts/run_real_study.py` | **done** — see [`RESULTS.md`](RESULTS.md) |
| 3 | Better controller (gradual drift, fewer false alarms, cost‑aware) | `PROTOCOL.md` §4; `src/pathA_sim.cpp` (`ewma_cusum`, v2 controllers) | **done** — see [`RESULTS.md`](RESULTS.md) |
| 4 | Prove drift trigger causes benefit (same # shadow evals) | `PROTOCOL.md` §5; `scripts/run_real_study.py` (trigger budgets) | **done** — see [`RESULTS.md`](RESULTS.md) |
| 5 | Validated baselines + real Linux MGLRU | `PROTOCOL.md` §6; `tests/external_validation/` | harness exists; **MGLRU kernel prototype not built** |
| 6 | Fair tuning (train/val/test, whole‑app holdout) | `scripts/split_holdout.py`; `scripts/detection_study.py` | **done** — whole‑app splits used |
| 7 | Realistic detection (precision/recall/delay/FAR) | `scripts/detection_metrics.py`; `scripts/detection_study.py` | **done** — composite splices |
| 8 | System impact (faults, throughput, p99, CPU, RSS) | `src/mem_policy_bench.cpp`; `scripts/run_system_impact.py` | **done** — see [`RESULTS.md`](RESULTS.md) |
| 9 | Sound statistics (app as unit, CI, Holm, MUG) | `scripts/cluster_stats.py` | **done** |
| 10 | Novelty + reproducibility/DOI | `PROTOCOL.md` §1, §10 | design |

## Status of the Part‑2 execution programme

The full pipeline has now been executed end‑to‑end on the real corpus and the
numbers are in [`RESULTS.md`](RESULTS.md):

```bash
python3 part2/scripts/capture_real_apps.py      # 38 traces / 17 families
python3 part2/scripts/run_real_study.py        # 380 sim runs
python3 part2/scripts/analyze_real_study.py   # headroom / controllers / triggers / detection
python3 part2/scripts/run_ablation.py          # component ablation
python3 part2/scripts/run_system_impact.py    # userspace mmap system bench
```

Or through the Part‑2 Makefile:

```bash
cd part2 && make full      # capture (validated) + run + analyse + ablation + system bench
make selftest              # 4/4 analyser self-tests
```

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

**Corpus caveat.** The checked-in manifest currently holds the **full real
corpus** (38 traces / 17 families; see `part2/traces/manifest.csv`), so
`split_holdout.py` now yields meaningful whole-application train/val/test splits.
The real-corpus numbers — headroom, controller, trigger, detection, reversal and
system impact — are reported in [`RESULTS.md`](RESULTS.md) and summarised in
`part2/results/headroom.md`.

## Config

All tunables (capacities, windows, MUG, alpha, bootstrap B, seeds, scenario
jitter) are in [`configs/part2.yaml`](configs/part2.yaml). Training/validation/test
is split **by whole application** — never by window — so no application leaks
across splits.

## System impact prototype

`src/mem_policy_bench.cpp` (+ `scripts/run_system_impact.py`) is the real-system
implementation of protocol §8: it manages a userspace resident set (MADV_DONTNEED)
over real mmap'd traces and supports LRU / CLOCK plus policy alternation. It
reports minor faults, major faults, throughput, fault latency percentiles, CPU
ns/ref and peak RSS; see `part2/results/system_impact.csv` and
`part2/results/system_impact.json`.
