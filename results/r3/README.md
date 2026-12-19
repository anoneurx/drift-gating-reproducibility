# R3 results: static, oracle and online switching on stock and patched Redis

Written 2026-12-19 from `results/r3/20261218T224220Z/` (`analysis.json`, `runs.csv`,
`windows.jsonl`, `oracle.json`, `switches.jsonl`). All numbers come from those files.

Conditions (5 seeds each): static LRU, static LFU (stock build), oracle schedule and online
controller, each on the stock build and on the patched build with `lru-translate eager`.
Workloads: `popularity_shift` and `scan_bursts` (synthetic, 5,000 requests/s, 5 s windows,
40 windows, first 5 excluded) and 10 HAP application traces (20,000 requests/s, 10,000-request
windows, cache of 10% of the trace's distinct pages, HAP warm-up rule). Selection and parameters in
`experiments/redis/configs/r3.yaml` and the plan's Deviations.

Run conditions: R2 ran on the same machine until about 00:44. Synthetic workloads kept at least
95% of the target rate in all 2,400 windows. Trace workloads did not: 277 of 8,700 trace windows
(3.2%) ran below 95% of 20,000 requests/s (lowest window 14,564/s); 25 of these are short tail
windows. A slower window spans more wall time, which matters to the 1-second LRU clock and
1-minute LFU clock, so the trace results carry this caveat.

Values below are miss-ratio differences in percentage points against the better static policy for
that workload ("best static"), mean over 5 seeds, paired bootstrap 95% CI.

## Per workload

| Workload | Static LRU | Static LFU | Online, patched | Online, stock | Oracle, patched | Oracle, stock |
|---|---|---|---|---|---|---|
| popularity_shift | 21.40% | 23.22% | −0.66 (−0.69 to −0.64) | +0.17 | −0.17 (−0.24 to −0.10) | +1.33 |
| scan_bursts | 36.73% | 30.55% | +6.41 (+6.19 to +6.57) | +6.40 | +0.63 (+0.24 to +1.03) | +1.80 |
| awk | 99.97% | 99.43% | +0.54 | +0.54 | +0.19 | +0.14 |
| bzip2 | 55.02% | 55.04% | +0.00 | +0.00 | +0.04 | +0.04 |
| grep | 99.98% | 99.49% | +0.49 | +0.49 | +0.16 | +0.10 |
| gzip | 100.00% | 99.65% | +0.35 | +0.35 | +0.06 | +0.10 |
| openssl | 100.00% | 99.52% | +0.48 | +0.48 | +0.22 | +0.22 |
| perl | 90.60% | 90.49% | +0.13 | +0.11 | +0.17 | +0.21 |
| php | 99.05% | 96.40% | +2.64 | +2.60 | +0.37 | +0.69 |
| ruby | 99.01% | 96.56% | +2.42 | +2.42 | +0.16 | +0.83 |
| tar | 83.33% | 81.07% | +2.26 | +2.26 | +0.32 | +0.34 |
| zstd | 100.00% | 99.53% | +0.47 | +0.47 | +0.16 | +0.19 |

Patched minus stock, same controller:

| Workload | Online | Oracle |
|---|---|---|
| popularity_shift | −0.83 (−0.85 to −0.81) | −1.49 (−1.53 to −1.46) |
| scan_bursts | +0.01 (+0.00 to +0.03) | −1.17 (−1.21 to −1.12) |
| php | +0.04 (−0.05 to +0.08) | −0.33 (−0.54 to −0.11) |
| ruby | −0.00 (−0.05 to +0.07) | −0.67 (−0.78 to −0.53) |
| other traces | between −0.01 and +0.02 | between −0.04 and +0.06 |

Switch counts: the online controller switched once per run on popularity_shift, twice on
scan_bursts, and never on any trace. On the traces it therefore behaved as static LRU, its starting policy.
Oracle schedules switched 1 to 15 times (`oracle.json`).

## Pooled (12 workloads × 5 seeds = 60 pairs)

| | Difference from best static |
|---|---|
| online, patched | +1.29 (+0.86 to +1.77) |
| online, stock | +1.36 (+0.94 to +1.82) |
| oracle, patched | +0.19 (+0.13 to +0.27) |
| oracle, stock | +0.50 (+0.37 to +0.65) |

Pairs are treated as independent in the resampling; the best static policy is chosen per workload
from the same runs, which favours it slightly.

## What this shows

- Decision (plan): the online controller on the patched server is not better than the best static
  policy (pooled +1.29 points, CI excludes zero in the wrong direction). Per workload it is better
  only on popularity_shift (−0.66, CI −0.69 to −0.64).
- Translation matters when switches happen. On popularity_shift it turned online switching from
  worse than static (+0.17 on stock) to better (−0.66). The patched oracle beat the stock oracle on
  popularity_shift, scan_bursts, php and ruby (CIs exclude zero; all four schedules include
  LRU→LFU switches with a warm cache), was within ±0.06 points elsewhere, and was slightly worse on
  grep (+0.06, CI +0.03 to +0.11). Pooled, translation cut the oracle's gap to the best static
  policy from 0.50 to 0.19 points.
- Even the oracle, which knows each window's better policy from the static runs, did not beat the
  best static policy except on popularity_shift (patched, −0.17). The window-level oracle switches
  on small per-window differences, and each switch has a cost the static runs do not show.
- The online controller made a costly choice on scan_bursts: it switched from LRU to LFU in window
  11 (the first burst starts in window 10), back to LRU in window 14, and stayed in LRU, while static
  LFU was better throughout; it lost 6.4 points.
- The application traces at 10% capacity give miss ratios of 83% to 100% under both policies
  (an exact LRU simulation of the php trace at this size misses every request). They leave little
  room for any policy choice and mostly show that the controller did not act.

## Idle-machine repeat of the trace replays (2026-12-19)

`results/r3/20261219T024121Z/`: the ten traces, same config, no other experiment running. The oracle
schedules were derived again from this run's own static runs. Points against best static, pooled over 10 traces × 5 seeds:

| | First run, traces only | Repeat |
|---|---|---|
| online, patched | +0.98 (+0.71 to +1.25) | +0.97 (+0.71 to +1.24) |
| online, stock | +0.97 (+0.71 to +1.25) | +0.97 (+0.71 to +1.25) |
| oracle, patched | +0.19 (+0.13 to +0.24) | +0.20 (+0.14 to +0.26) |
| oracle, stock | +0.29 (+0.21 to +0.37) | +0.28 (+0.22 to +0.34) |

The results agree. The pacing shortfall did not go away: 295 of 8,700 windows (3.4%) ran below 95%
of the target (minimum 13,618/s), against 277 (3.2%) in the first run. The overlap with R2 was
therefore not its cause; the replay client does not always sustain 20,000 requests/s.

## Stricter pooled intervals

Seeds of one workload are not independent. Resampling whole workloads instead
(`python -m experiments.verify_results`, added after the runs) gives, for the first run: online
patched +1.29 (+0.40 to +2.45), online stock +1.36 (+0.51 to +2.49), oracle patched +0.19 (+0.09 to
+0.30), oracle stock +0.50 (+0.23 to +0.83). The decisions do not change.
