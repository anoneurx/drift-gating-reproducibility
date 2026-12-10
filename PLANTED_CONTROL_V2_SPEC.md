# Planted control v2 (power curve) - specification

Status: **pre-stated** 2026-12-09, committed and pushed before any v2 trace is generated or run.
v1 (PLANTED_CONTROL_SPEC.md) stays reported unchanged: its primary criterion failed (6/24).
What we already know from v1 and therefore disclose: with the all21 pool and phase types A/B, P1 at
W = 50,000 found gain > 0.02 only with three phase changes, not one.

## Purpose
v1 asked a pass/fail question. v2 measures HAP's detection rate as a function of (i) the number of phase
changes K and (ii) a ground-truth achievable gain that is computed without HAP's search steps.

## Generator (reproduction/pathA_study/planted_control_v2.py)
Phase types (disjoint page-ID spaces per phase instance):
- **A (loop):** cyclic loop over 1.5 C pages (as v1).
- **B (hot set):** prob. 0.8 uniform over 0.5 C hot pages, prob. 0.2 a never-reused cold page (as v1).
- **D (short reuse):** a stream of new pages, each referenced exactly twice; the second reference follows the
  first after 0.5 C references (interleaved). No other reuse.
Pairs of phase types: (A,B), (A,D), (B,D). Phases alternate, starting with the first type; the warm-up
(100,000 references) is the first type.
Evaluated length 1,600,000 references (N = 1,700,000). K in {1, 3, 7, 15} phase changes -> K+1 equal phases
of 800k / 400k / 200k / 100k references; every boundary is a multiple of 50,000 (window-aligned for all W used).
C in {1000, 4000}; 3 seeds; seeds `numpy.random.default_rng([20261211, i])`, i = running index.
Planted traces: 3 pairs x 4 K x 2 C x 3 seeds = 72. Negative controls (single phase type A, B or D;
no change): 3 x 2 C x 3 seeds = 18.

## Ground truth (computed without P1/P2/P6 search)
For each trace and pool: run `--mode winmatrix` (W = 50,000). For each phase type, choose the pool policy with
the fewest independent-replay misses over that type's windows. Build the phase-aligned schedule and execute it
in one state-carrying cache with `--mode schedlive`.
g_true = MR(best static in pool) - MR(schedlive). Also reported: g_true_replay (same schedule, replay misses).

## HAP outputs
- P1: DP oracle gain, beta = 0, W in {10,000, 50,000} (`--mode stateaware`, field independent_*).
- P2: live execution of the P1 schedule (same run, independent_live_*).
- P6: beam B = 4, beta = 0 (same run).
Pools: **modern6 (primary)**, all21 (sensitivity; comparable with v1).

## Pre-stated criteria (modern6, W = 50,000)
- **PV1 (sensitivity, primary):** among planted traces with g_true >= 0.04, P6 reports gain >= 0.02 on at
  least 80%. If no trace has g_true >= 0.04, PV1 is "not evaluable" and is reported as such.
- **PV2 (P2 catches replay overstatement):** among traces with P1 gain >= 0.02 and g_true < 0.02, P2 live
  gain is < 0.02 on at least 80%. "Not evaluable" if the set is empty.
- **PV3 (specificity):** on all 18 negative controls, P6 gain < 0.02 and P1 gain < 0.02.
- **Power curve (descriptive):** detection rates of P1, P2 and P6 (gain >= 0.02) by K and by g_true bin
  ([0, 0.02), [0.02, 0.04), [0.04, 0.1), >= 0.1), both windows, both pools.

## Outputs
`results/planted_control_v2/{planted_v2.csv, summary.json}`; command
`python3 reproduction/pathA_study/planted_control_v2.py`.
