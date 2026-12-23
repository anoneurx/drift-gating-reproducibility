# R4 results: follow-up on translation and controller

Exploratory: designed after R1-R3 were analysed, with methods, parameters, evaluation data and
decision rules written in the plan before any R4 run.

## R4a: LFU→LRU translation v2

Run: `results/r4a/20261219T014943Z/`, seeds 6-10, all 750 windows at or above 95% of the target
rate (minimum 4,988 requests/s). It ran together with R4b, so its latency and handler times are
measured under load and are not used. Miss ratio over 10 windows after the switch, in points:

| | Minus static LRU | Minus stock |
|---|---|---|
| stock | −0.20 (−0.22 to −0.17) | |
| eager v1 | +0.04 (−0.01 to +0.08) | +0.24 (+0.19 to +0.29) |
| eager v2 | +0.00 (−0.04 to +0.05) | +0.20 (+0.16 to +0.27) |
| lazy v2 | +0.04 (+0.01 to +0.08) | +0.24 (+0.20 to +0.30) |

Decision: eager v2 is not better than stock; it is worse. It beat v1 by 0.03 points (CI 0.01 to
0.06).

Design flaw found after the run: the offset `59 − floor(59c/255)` gives counters 5 to 8 the same
value, and LFU counters are mostly small (they start at 5 and grow logarithmically). v2 kept
little of the frequency order, so R4a does not settle whether that order explains the advantage of
the stale state. The integration test used widely spaced counters and did not reveal this.

## R4b: shadow-cache controller

Runs: `results/r4b/20261219T014943Z/` (all workloads, 6 parallel runs next to R4a) and
`results/r4b_traces_repeat/20261219T030459Z/` (traces only, 4 parallel, nothing else running).
Combined by `experiments/redis/r4b_combine.py` into `r4b_combined.json`: synthetic workloads from
the first run, traces from the repeat. That rule was logged before any R4b miss ratio was read.

Pacing, windows below 95% of the target rate: synthetic 0 of 2,400; traces 1,886 of 9,270 (20%) in
the first run, 238 of 9,270 (2.6%) in the repeat.

Points against the best static policy, 12 workloads x 5 seeds, 95% CI:

| | Combined (decision) | First run alone |
|---|---|---|
| shadow, patched | +1.17 (+0.87 to +1.50) | +1.19 (+0.88 to +1.53) |
| shadow, stock | +1.20 (+0.89 to +1.54) | +1.22 (+0.90 to +1.57) |
| window controller, patched | +1.38 (+0.93 to +1.89) | +1.40 (+0.94 to +1.91) |
| oracle, patched | +0.20 (+0.14 to +0.26) | +0.23 (+0.17 to +0.30) |

| Workload | shadow, patched | window, patched | oracle, patched |
|---|---|---|---|
| popularity_shift | -0.01 (-0.03 to +0.01) | -0.68 (-0.70 to -0.65) | -0.17 (-0.21 to -0.12) |
| scan_bursts | +3.37 (+3.04 to +3.70) | +6.54 (+6.27 to +6.75) | +0.73 (+0.53 to +0.93) |

Per-trace values are in `r4b_combined.json`. No controller switched on any trace.

Decision: the shadow controller is not better than the best static policy, pooled or on any
workload. Its pooled value is 0.21 points below the window controller's (CI 0.00 to 0.46), but
only because of scan_bursts; one workload is not enough to call it better. It never switched on popularity_shift. The window controller's gain there repeated on
seeds not used before (-0.68, against -0.66 in R3).

Intervals that resample whole workloads instead of (workload, seed) pairs, from
`python -m experiments.verify_results`: shadow patched +1.17 (+0.51 to +1.92), window patched +1.38
(+0.45 to +2.58), oracle patched +0.20 (+0.09 to +0.32).
