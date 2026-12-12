# Planted control v3 (replay overstatement with certified ground truth) - specification

Status: **written 2026-12-12 before any v3 trace was generated or run**. Its SHA-256 and the time it was
recorded are in `results/planted_control_v3/spec_record.txt`, written before the first v3 run. The file was
not committed by the run itself; the authors commit it.
v1 and v2 stay reported unchanged. v2's PV2 ("P2 catches replay overstatement") was not evaluable in the
primary pool because no v2 trace had a replay gain >= 0.02 with a ground truth below 0.02. v3 plants that case.

## Disclosure: pilot
The generator was chosen after two pilot rounds (`reproduction/planted_v3/pilot_v3.py`; base seed 20261299,
seeds 900 and 901; `results/planted_control_v3/pilot_round1.csv`, `pilot_round2.csv`). The pilot explored
three families over a grid of set sizes and C in {1000, 2000, 4000, 6000}. It showed that the hot-set/loop
families below give a replay gain >= 0.02 with an exact optimum near 0 once C >= 4000. The pilot seeds and
base seed are not reused. What is fixed in advance here are the families, parameters, seeds and criteria.

## Model and pool
Pool **modern5** = {LRU, 2Q, S3-FIFO, ARC, SIEVE}, every policy matching libCacheSim (S3-FIFO via
`--s3fifo lcs`). W = 50,000, beta = 0, 8 evaluation windows: each trace has N = 444,444 references (warm-up
N // 10 = 44,444), one phase per window, phases alternating H, X, H, X, ... starting with H in the warm-up.

## Generator (reproduction/planted_v3/planted_control_v3.py)
Seeds `numpy.random.default_rng([20261212, i])`, i = running index. Page sets persist across phases:
- **H (hot set):** uniform over a persistent set of a*C pages.
- **L (loop):** cyclic loop over a persistent set of b*C pages, continuing where the last L phase stopped.
- **LS (loop + scan):** as L for 80% of references; 20% are never-reused pages.

Arms (C in {4000, 6000}, 3 seeds each):
- **Overstatement arm (18 traces):** (H a=0.9, L b=0.5), (H a=0.9, L b=0.8), (H a=0.9, LS b=0.5).
- **Positive arm (6 traces):** (H a=0.7, L b=1.2).
- **Negative controls (12 traces, no phase change):** H only (a=0.9) and L only (b=0.8).

## Ground truth
g* = exact maximum over all 5^8 window-boundary schedules of (best static misses - schedule misses) / eval refs,
under the same migration as P2 and P6 (resident pages ordered by last access, coarse counts):
`pathA_sim --mode exhaustive` (depth-first branch and bound; checked against brute force over all 625
schedules in `tests/test_exhaustive_schedule.py`). Every schedule found is re-executed with `--mode schedlive`
and must reproduce its miss count.

**Stated in advance:** P2 executes one schedule in this space and P6 returns one, so P2 <= g* and P6 <= g*
hold by construction under this mechanism. PV2 and PV3 below therefore cannot fail unless the code is wrong;
they are implementation checks. What v3 tests empirically is PV1 (whether a replay overstatement of at least
delta can be planted with a libCacheSim-equivalent pool), PV4 and PV5, and how tight P6 is (descriptive).
g* is mechanism-relative: a migration that carries more state may achieve more.

## HAP outputs
P1 (replay DP gain), P2 (live gain of the P1 schedule), P6 (beam B = 4 gain): `--mode stateaware
--state-pools modern5 --beam 4 --cost-fracs 0`, delta = 0.02.

## Pre-stated criteria
- **PV1 (planting):** P1 >= 0.02 and g* < 0.02 on at least 80% of the 18 overstatement-arm traces.
- **PV2 (P2 catches the overstatement):** on every trace with P1 >= 0.02 and g* < 0.02, P2 < 0.02 on at least 80%.
- **PV3 (HAP verdict):** on the same set, HAP reports no material headroom (P6 < 0.02) on at least 80%.
- **PV4 (sensitivity):** P6 >= 0.02 on at least 80% of positive-arm traces with g* >= 0.04
  ("not evaluable" if none).
- **PV5 (specificity):** P1, P6 and g* all < 0.02 on all 12 negative controls.
- **Descriptive:** P1 - g*, P2, number of traces where P6 = g*, number of exhaustive nodes.

## Outputs
`results/planted_control_v3/{planted_v3.csv, summary.json}`; command
`python3 reproduction/planted_v3/planted_control_v3.py`.
