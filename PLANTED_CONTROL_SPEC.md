# Planted positive / negative control for HAP — specification

Status: **pre-stated** on 2026-12-09, committed before any planted trace was generated or run.
Label in the paper: *synthetic positive control (known ground truth), not a real-workload result*.

## Purpose
Test whether HAP's independent-replay oracle (P1) finds switching gain where we planted it,
whether that gain shrinks with switch cost beta, and whether it stays quiet where no phase change
exists. Also report the false-positive rate of the existing stationary Zipf controls (Table 4).

## Generator (reproduction/pathA_study/planted_control.py)
Two phase types. Page-ID spaces of the two phases are disjoint.
- **Phase A (scan-heavy loop):** cyclic sequential loop over L = 1.5·C distinct pages.
  LRU/FIFO-family policies get almost no hits; MRU keeps about C-1 of the L pages.
- **Phase B (hot-set reuse):** each reference is, with probability 0.8, uniform over H = 0.5·C hot
  pages; with probability 0.2, a fresh page that is never referenced again.
  LRU-family policies keep the hot set; MRU does not.

Trace length N = 1,100,000. The simulator's warm-up is min(100,000, 0.1·N) = 100,000 references,
so the evaluated part has 1,000,000 references. Capacities C ∈ {1000, 4000} (passed as --C;
--cap-frac is a label only).

Layouts (eval offset = position after the warm-up):
| layout | phases | known boundaries (eval offset) |
|---|---|---|
| AB_aligned | A (warm-up + 500k) then B (500k) | 500,000 |
| BA_aligned | B then A | 500,000 |
| AB_misaligned | A then B | 525,000 (mid-window for W = 50k) |
| ABAB | A, B, A, B (250k each; warm-up is A) | 250k, 500k, 750k |

3 seeds per (layout, C): 4 × 2 × 3 = **24 planted traces**.
Seeds: `numpy.random.default_rng([20261209, i])`, i = running instance index.

**Negative synthetic controls (known ground truth: no phase change):** A-only and B-only,
2 capacities × 3 seeds = **12 traces**, same generator and length.

## HAP steps run
- P1: `src/pathA_sim --mode multifinesweep --windows 5000,10000,50000` (simulator default pool,
  i.e. all implemented policies; beta grid from the simulator: 0, 0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.50, 1.0).
  Gain = `net_gain_vs_best` (vs the per-trace best static policy in the pool).
- P2: `src/pathA_sim --mode live --window 50000` (beta = 0): live state-carrying miss ratio of the
  P1 schedule. Live gain = best_static_miss_ratio − live_miss_ratio.

## Pass criteria (decided before running)
- **PC1 (positive, primary):** at beta = 0, W = 50,000, P1 gain > 0.02 on at least 2/3 of the
  24 planted traces (≥ 16/24). Also reported for W = 5,000 and 10,000.
- **PC2 (shrinks with beta):** for every planted trace and W, gain is non-increasing in beta, and
  mean gain at beta = 1 is below mean gain at beta = 0. Note: non-increase is guaranteed by the DP
  objective; a failure would indicate a bug, so PC2 is a sanity check, not evidence of power.
- **NC1 (negative synthetic):** at beta = 0, W = 50,000, P1 gain ≤ 0.02 on all 12 single-phase
  traces. W = 5,000 also reported.
- **NC2 (existing Zipf controls, no new runs):** false-positive rate = share of stationary Zipf
  observations (iid + support-matched) in `results/raw/noise_floor.csv` with gain ≥ 0.02 at
  beta = 0, for W = 50,000 and W = 5,000.
- **Descriptive only (no pass/fail):** P2 live gain per planted trace; count with live gain > 0.02.

## Known caveat, stated in advance
The pool contains self-adaptive policies (e.g. ARC, LIRS, S3-FIFO). If one of them is good on
both phases, the planted switching gain over the *pool's* best static policy may be small. Then
PC1 can fail even though the oracle works. We will report that outcome as a failed positive
control and name the policy, not redesign the generator until it passes.

## Outputs
- `results/planted_control/planted_oracle.csv`, `planted_live.csv`, `planted_summary.json`
- Command: `python3 reproduction/pathA_study/planted_control.py`
