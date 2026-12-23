# R7 results

Plan: `docs/PLAN_R7.md` (tag `plan-r7`).

- `r7a.json`: planned analysis of R7a, written by `python -m experiments.r7_analysis results/r7_replication/20261220T184719Z`.
  Raw runs in `results/r7_replication/20261220T184719Z/runs.jsonl` (1,440 runs, 90 traces, 2 cache sizes, 4 conditions, 2 seeds).
- `r7a.environment.jsonl`: machine load and other busy processes every 30 s during R7a.
- `r7b.json`: R7b, written by `python -m experiments.r7_analysis r7b` with the three directories `results/r7b_*/2*`
  (Redis on ARM Neoverse-V3, Valkey on ARM Neoverse-N2, Valkey on Intel Xeon Platinum 8573C; GitHub-hosted runners).

Independent check: `python -m experiments.verify_r7` recomputes both from the raw files and hashes the 90 traces when present.

## Main numbers (percentage points of miss ratio, 95% t intervals over 90 trace means)

| | Behind the better static | Ledger minus this | Holm p |
|---|---|---|---|
| Ledger, from LFU | 0.27 (0.17 to 0.37) | | |
| Always LFU | 0.87 | -0.60 (-0.88 to -0.33) | < 0.001 |
| Always LRU | 1.54 | -1.27 (-1.77 to -0.76) | < 0.001 |
| Shadow, from LFU | 0.45 | -0.17 (-0.32 to -0.03) | secondary |

Better than both static policies: yes. Non-inferior to the per-cell better static policy (margin 0.25): no (upper end 0.37).
