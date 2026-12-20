# Claims and their sources

Written by `submission/check_numbers.py`. Each number is computed from the result files and searched for in the
text. The analyses themselves are recomputed from the raw runs by `experiments.verify_results` (R1-R4, K1-K3) and
`experiments.verify_r5` (R5). Tables and figures are generated and need no entry here. "Matches" means checked by
program. The authors still have to read and confirm each claim (column "Author").

| Where | Text | Source | How | Program check | Author |
|---|---|---|---|---|---|
| abstract | missed 2.46 and 2.40 percentage points | `results/r5/r5ab.json` | unmodified minus static LFU, mean of 10 windows, 20 seeds | matches | |
| conclusion | missed 2.46 and 2.40 points | `results/r5/r5ab.json` | as above | matches | |
| highlights, body | 2.4 to 2.5 points | `results/r5/r5ab.json` | the same two values, rounded | matches | |
| abstract, conclusion | removed 63% to 66% of the | `results/r5/r5ab.json` | eager and lazy, both servers: saved / penalty | matches | |
| conclusion | 67% to 68% with a cache eight times | `results/r5/r5c.json` | the same for R5c | matches | |
| abstract | under 10 ms at four million keys, against 1.59 s | `results/r2/ (repeat on the idle machine)` | handler time at 4 million keys; slowest lazy mean 7.9 ms | matches | |
| conclusion | pause below 10 ms at four million keys and no per-object memory; the eager variant pauses the server for 1.59 s | `results/r2/` | as above | matches | |
| abstract | by 0.23 points (95% CI 0.08 to 0.37) | `results/r5/r5d.json` | schedule, lazy minus unmodified, 14 trace means | matches | |
| conclusion | ratio of a switching schedule by 0.23 points | `results/r5/r5d.json` | as above | matches | |
| conclusion | by 0.42 to 2.23 points. For controllers | `results/r5/r5d.json` | five controllers minus better static; lazy schedule 0.49 lies between | matches | |
| conclusion | into a gain of 0.66 points | `results/r5/starting_effect.json` | window controller on popularity_shift, R3 | matches | |
| abstract | by a factor of 3 to 26. | `results/r5/r5f.json` | p99 ratios of Table 7 | matches | |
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
| cover letter | 20 of 20 guests | `results/r5/r5g.json` | unmodified kernel | matches | |

Numbers in the abstract and the conclusion that are not results: 8.0.6 (Redis version); 9.2.2 (Valkey version); 6.6.165 (kernel version); 6.6 (kernel series); 100 (ten 10 s windows after the switch); 14 (number of traces); 95 (confidence level); 99 (percentile).
