# R5 results

Plan and deviations: `docs/PLAN_R5.md`. The JSON files here are written by `experiments/redis/r5_analysis.py`,
`experiments/r5_analysis2.py` and `experiments/redis/starting_effect.py` from the raw runs and are
recomputed by separate code in `experiments/verify_r5.py`. Differences are percentage points of miss
ratio unless stated otherwise; brackets are 95% t intervals.

| Block | Raw runs | Runs | Main result |
|---|---|---|---|
| R5a Redis, one switch | `results/r5a/20261219T070645Z` | 180 | LRU to LFU: stale state costs 2.46 (2.41 to 2.51); eager saves 1.57, lazy 1.54. LFU to LRU: translation is 0.45 worse than none; the frequency-keeping version matches it. |
| R5b Valkey, one switch | `results/r5b/20261219T090317Z` | 160 | Stale state costs 2.40 (2.34 to 2.47); eager saves 1.59, lazy 1.58. LFU to LRU: translation 0.65 to 0.66 worse. |
| R5c eight times the memory | `results/r5c/20261219T112058Z` | 80 | Stale state costs 2.15 (2.06 to 2.23); eager saves 1.46, lazy 1.44. |
| R5d 14 production traces | `results/r5d/20261219T172639Z` | 1,260 | Lazy translation improves the schedule by 0.23 (0.08 to 0.37). The schedule and all five controllers are worse than the better static policy (0.42 to 2.23). |
| R5e kernel phases with swap | `results/r5e/20261219T225358Z` | 20 + 40 | MGLRU takes 6.34 s longer than classic LRU (5.06 to 7.63). Schedule +0.09 s (-1.53 to 1.71), online +2.61 s (1.39 to 3.83) against static classic. |
| R5f latency during the toggle | `results/r5f/20261219T235028Z` | 160 | p99 within 0.5 s of the toggle is 3.1 to 25.7 times that of the control. |
| R5g repeated toggles | `results/r5g/20261219T224640Z` | 40 | Unmodified kernel: 20 of 20 guests killed. Kernel with the upstream fix: 0 of 20. |

`results/r5e/20261219T205145Z` is the first, incomplete R5e block on the unmodified kernel (21 runs, then a
kill). It is not mixed with the runs above. R5e and R5f use the kernel with the backported fix.

`*.environment.jsonl` lists what else ran on the machine during each block. `trace_selection.json` lists all
22 candidate traces, the selection rule and the checksums.
