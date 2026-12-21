# Claims and their sources

Written by `submission/check_numbers.py`. Each number is computed from the result files and searched for in the
text. The analyses themselves are recomputed from the raw runs by `experiments.verify_results` (R1-R4, K1-K3) and
`experiments.verify_r5` (R5) and `experiments.verify_r6` (R6) and `experiments.verify_r7` (R7). Tables and figures are generated and need no entry here. "Matches" means checked by
program. The authors still have to read and confirm each claim (column "Author").

| Where | Text | Source | How | Program check | Author |
|---|---|---|---|---|---|
| abstract | missed 2.46 and 2.40 percentage points | `results/r5/r5ab.json` | unmodified minus static LFU, mean of 10 windows, 20 seeds | matches | |
| conclusion | missed 2.46 and 2.40 points | `results/r5/r5ab.json` | as above | matches | |
| highlights, body | 2.4 to 2.5 points | `results/r5/r5ab.json` | the same two values, rounded | matches | |
| abstract, conclusion | removed 63% to 66% of the | `results/r5/r5ab.json` | eager and lazy, both servers: saved / penalty | matches | |
| conclusion | 67% to 68% with a cache eight times | `results/r5/r5c.json` | the same for R5c | matches | |
| abstract | under 10 ms at four million keys, the eager one 1.59 s | `results/r2/ (repeat on the idle machine)` | handler time at 4 million keys; slowest lazy mean 7.9 ms | matches | |
| conclusion | pause below 10 ms at four million keys and no per-object memory; the eager variant pauses the server for 1.59 s | `results/r2/` | as above | matches | |
| abstract | by 0.23 points, | `results/r5/r5d.json` | schedule, lazy minus unmodified, 14 trace means | matches | |
| conclusion | ratio of a switching schedule by 0.23 points | `results/r5/r5d.json` | as above | matches | |
| conclusion | by 0.42 to 2.23 points. For controllers | `results/r5/r5d.json` | five controllers minus better static; lazy schedule 0.49 lies between | matches | |
| conclusion | into a gain of 0.66 points | `results/r5/starting_effect.json` | window controller on popularity_shift, R3 | matches | |
| abstract | raised p99 latency by a factor of 3 to 26. | `results/r5/r5f.json` | p99 ratios of Table 7 | matches | |
| conclusion | by a factor of 3 to 26, | `results/r5/r5f.json` | p99 ratios of Table 7 | matches | |
| highlights | p99 latency 3 to 26 times | `results/r5/r5f.json` | p99 ratios of Table 7 | matches | |
| abstract, conclusion | out-of-memory kill in 20 of 20 guests | `results/r5/r5g.json` | fixed kernel: 0 of 20 | matches | |
| conclusion | at 10 to 12 ms per GiB | `results/k2/` | (4 GiB - 0.25 GiB) / 3.75, both directions | matches | |
| body | after 3 to 38 flips | `results/r5/r5g.json` | toggles before the kill | matches | |
| body | over 77 to 87 flips each | `results/r5/r5g.json` | toggles, all survived | matches | |
| body | MGLRU took 6.34 s longer than classic | `results/r5/r5e.json` | total run time | matches | |
| body | (p = 0.02, the first p = 0.06) | `results/r5/r5e.json` | Holm | matches | |
| body | took 1.00 s longer than static classic in the file loop, and ended level with it (+0.09 s, CI -1.53 to 1.71) | `results/r5/r5e.json` | schedule minus static classic | matches | |
| body | by 2.61 s on average (CI 1.39 to 3.83, Holm-adjusted p = 0.004) | `results/r5/r5e.json` | online minus static classic | matches | |
| body | raised the p99 latency from 1.02 to 26.17 ms and the slowest request from 1.52 to 33.27 ms | `results/r5/r5f.json` | geometric means, 2 GiB | matches | |
| body | took 58.3 ms (classic to MGLRU) and 45.7 ms (MGLRU to classic) at 2 GiB, and 13.7 and 11.6 ms at 512 MiB | `results/r5/r5f.json` | mean write time | matches | |
| body | about 17 times as much data | `results/r5f/` | file reader, control guests | matches | |
| abstract | four other machines, two ARM, gave 2.39 to 2.49 | `results/r6/r6e.json, results/r7/r7b.json` | R6e and R7b, 8 seeds each | matches | |
| cover letter | gave 2.39 to 2.49 points | `results/r7/r7b.json` | as above | matches | |
| body | cost 2.49 points for Redis on the Neoverse-V3, 2.39 for Valkey on the Neoverse-N2 and 2.40 for Valkey on the Xeon, and lazy translation saved 1.56 to 1.59 points | `results/r7/r7b.json` | 8 seeds each | matches | |
| body | All 144 runs kept their rate | `results/r7/r7b.json` | 48 runs x 3 jobs | matches | |
| abstract | In planned tests on 140 unseen traces, a controller built from these results beat always-LFU and always-LRU (Holm-adjusted p < 0.001); with a lower switching price it came within 0.13 points | `results/r7/r7a.json, results/r8/r8a.json` | R7a and R8a: all primary tests against static LFU and LRU p_Holm < 0.001; R8a price 0.05 behind best | matches | |
| abstract | penalty, 81% with a larger counter limit | `results/r8/r8b.json` | R8b, share of the stale penalty removed, limit 15 | matches | |
| conclusion | seeds, removed 81% | `results/r8/r8b.json` | as above | matches | |
| conclusion | On 50 further traces, with a lower switching price chosen by simulation, it missed 1.07 points less than always LFU and 0.63 less than always LRU, and came within 0.13 points of the better static policy, inside the margin of 0.25 | `results/r8/r8a.json` | R8a, 50 trace means, three primary tests; margin fixed in PLAN_R6 | matches | |
| cover letter | On 50 more traces, with a lower switching price fixed in advance, it again beat both and came within 0.13 points | `results/r8/r8a.json` | as above | matches | |
| body | removed 63%, 76%, 81%, 77% and 47% of the penalty | `docs/PLAN_R8.md, results/r8_design/` | design run, 3 seeds; values as recorded in the plan | matches | |
| body | the stale state cost 2.57 points (CI 2.49 to 2.64); lazy translation with limit 5 saved 1.62 of them (63%) and with limit 15 2.08 (81%) | `results/r8/r8b.json` | R8b, 10 seeds | matches | |
| body | is 0.46 points (CI 0.40 to 0.51, p < 0.001), in favour of 15 on all ten seeds | `results/r8/r8b.json` | primary test | matches | |
| body | All 40 runs kept their rate. The limit | `results/r8/r8b.json` | count | matches | |
| body | All 800 runs kept their rate, and LRU was the better static policy in 50 of the 100 cells | `results/r8/r8a.json` | count | matches | |
| body | missed 0.08 points less than with price 0.10 (CI 0.04 to 0.13, Holm-adjusted p < 0.001, ahead on 35 of 50 traces), 1.07 less than always LFU (CI 0.65 to 1.50, p < 0.001, ahead on 40) and 0.63 less than always LRU (CI 0.27 to 1.00, p < 0.001, ahead on 30) | `results/r8/r8a.json` | primary tests | matches | |
| body | the Wilcoxon test agrees (p \le 0.01) | `results/r8/r8a.json` | largest Wilcoxon p 0.0097 | matches | |
| body | It was 0.13 points behind the better static policy of each cell (CI 0.07 to 0.20), and its worst cell 1.14 points, against 10.23 for LFU and 6.61 for LRU | `results/r8/r8a.json` | distance to better static | matches | |
| body | the upper end of the interval, 0.20, is below the margin of 0.25 | `results/r8/r8a.json` | margin met | matches | |
| body | It closed 89% of the distance between always LFU and the better static policy, and 83% of that of always LRU | `results/r8/r8a.json` | gap closed | matches | |
| body | (by 0.99 and 0.55 points, unadjusted p < 0.01), but its interval, 0.13 to 0.31, does not clear | `results/r8/r8a.json` | old price | matches | |
| body | level with the better static policy (0.03 points, CI -0.06 to 0.11) | `results/r8/r8a.json` | Alibaba, 25 traces | matches | |
| body | LRU was better in 30 of 50 cells, it was again level with always LRU (-0.18 points, CI -0.52 to 0.15) and 0.24 points behind the better static policy (CI 0.15 to 0.34) | `results/r8/r8a.json` | Tencent, 25 traces | matches | |
| cover letter | missed 0.60 points less than always using LFU and 1.27 less than always using LRU | `results/r7/r7a.json` | as above | matches | |
| conclusion | missed 0.60 points less than always LFU and 1.27 less than always LRU | `results/r7/r7a.json` | as above | matches | |
| conclusion | stayed 0.27 points behind the better static policy | `results/r7/r7a.json` | as above | matches | |
| body | All 1,440 runs kept their rate. LRU was the better static policy in 86 of the 180 cells | `results/r7/r7a.json` | count | matches | |
| body | missed 0.60 points less than always using LFU (CI 0.33 to 0.88, Holm-adjusted p < 0.001) and was ahead on 70 of the 90 traces | `results/r7/r7a.json` | primary test | matches | |
| body | it missed 1.27 points less than always using LRU (CI 0.76 to 1.77, p < 0.001) and was ahead on 53 | `results/r7/r7a.json` | primary test | matches | |
| body | better static policy of each cell (CI 0.17 to 0.37), and its worst cell 4.29 points, against 8.58 for LFU and 15.36 for LRU | `results/r7/r7a.json` | worst cell | matches | |
| body | the upper end of 0.37 is above 0.25 | `results/r7/r7a.json` | margin missed | matches | |
| body | it was 0.17 points ahead of the shadow controller started in LFU (CI 0.03 to 0.32, unadjusted p = 0.019) | `results/r7/r7a.json` | secondary | matches | |
| body | it was level with always LFU (-0.03 points, CI -0.40 to 0.35) | `results/r7/r7a.json` | CloudPhysics, 30 traces | matches | |
| body | it was level with always LRU (-0.14 points, CI -0.48 to 0.21) | `results/r7/r7a.json` | Tencent, 30 traces | matches | |
| body | where LFU was better in 39 of 60 cells | `results/r7/r7a.json` | count | matches | |
| body | where LRU was better in 37 of 60 cells | `results/r7/r7a.json` | count | matches | |
| body | cost 2.45 points there (CI 2.35 to 2.55), and lazy translation saved 1.54 (CI 1.48 to 1.60) | `results/r6/r6e.json` | 8 seeds | matches | |
| body | by 0.22 points (CI 0.18 to 0.25), and lazy translation was 0.47 points worse than none (CI 0.38 to 0.57) | `results/r6/r6e.json` | 8 seeds | matches | |
| conclusion | came within 0.14 points of the better static policy, which no operator knows in advance. It was closer than always using LFU (0.31) or always using LRU (2.25) | `results/r6/r6.json` | distance to the better static policy, 25 trace means; no primary test significant | matches | |
| cover letter | came within 0.14 points | `results/r6/r6.json` | as above | matches | |
| body | 0.14 points behind on average (CI 0.02 to 0.27). Always using LFU was 0.31 points behind and always using LRU 2.25. | `results/r6/r6.json` | as above | matches | |
| body | 1.60 points behind, against 4.16 for LFU and 41.70 for LRU | `results/r6/r6.json` | worst cell | matches | |
| body | LFU was the better static policy in 30 of the 50 cells and LRU in 20 | `results/r6/r6.json` | count | matches | |
| body | with an upper end of 0.27 against 0.25 | `results/r6/r6.json` | margin missed | matches | |
| body | was 0.16 points behind, and the ledger controller's lead over it, 0.01 points, is indistinguishable from zero (p = 0.71) | `results/r6/r6.json` | primary test | matches | |
| body | only 0.15 points on average over the 28 cells, and less than 0.05 points in 18 of them | `results/r6/headroom.json` | per-window best of the static servers | matches | |
| body | 0.19 points on average, and less than 0.05 in 36 of 50 cells | `results/r6/headroom.json` | the same for R6a | matches | |
| body | static LFU was -0.23 points (CI -0.49 to 0.03) | `results/r6/r6.json` | R6b, 10 seeds | matches | |
| body | ended 0.74 points behind static LRU (CI 0.57 to 0.92 | `results/r6/r6.json` | R6b, 10 seeds | matches | |
| body | again gained there, 0.67 points (CI 0.65 to 0.70), and again lost on \emph{scan\_bursts}, 6.10 points | `results/r6/r6.json` | R6b | matches | |
| body | static LRU was 0.92 points behind the better policy on average, and the controllers that started in LRU remained 0.55 to 0.92 points behind | `results/r6/r6.json` | R6c, 20 traces | matches | |
| body | to 54.5 ms (MGLRU to classic) and 57.3 ms (classic to MGLRU) at 4 GiB, or 13 to 14 ms per GiB | `results/k2_fix/` | repeat, fixed kernel | matches | |
| body | again the fastest, at 32.84 s. The schedule took 2.53 s longer (CI -0.16 to 4.96) and the online switcher 3.65 s longer (CI 1.23 to 6.52) | `results/k3_fix/` | repeat, fixed kernel | matches | |
| cover letter | 20 of 20 guests | `results/r5/r5g.json` | unmodified kernel | matches | |

Numbers in the abstract and the conclusion that are not results: 8.0.6 (Redis version); 9.2.2 (Valkey version); 6.6.165 (kernel version); 6.6 (kernel series); 100 (ten 10 s windows after the switch); 14 (number of traces in R5d); 25 (number of traces in R6a); 90 (number of traces in R7a); 50 (number of traces in R8a); 0.25 (margin fixed in PLAN_R6); 5 (counter limit of the paper's patch); 15 (counter limit fixed in PLAN_R8); 0.10 (R6 price); 0.001 (p-value threshold); 95 (confidence level); 99 (percentile).
