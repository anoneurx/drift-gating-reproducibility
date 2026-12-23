# R8 results

Plan: `docs/PLAN_R8.md` (tag `plan-r8`).

- `r8a.json`: planned analysis of R8a, written by `python -m experiments.r8_analysis results/r8_fresh/20261221T025555Z`.
  Raw runs in `results/r8_fresh/20261221T025555Z/runs.jsonl` (800 runs, 50 traces, 2 cache sizes, 4 conditions, 2 seeds).
- `r8b.json`: R8b, written by `python -m experiments.r8_analysis r8b results/r8b/20261221T022527Z` (40 runs, seeds 2001 to 2010).
- `r8a.environment.jsonl`, `r8b.environment.jsonl`: machine load and busy processes every 30 s during each block.
  The only processes above 10% of a processor besides the servers were the experiment's own pool workers.
- Design runs for the counter limit: `results/r8_design/20261221T015724Z`; controller simulation: `docs/r8_design/controller.md`.

Independent check: `python -m experiments.verify_r8` recomputes both from the raw files and hashes the 50 traces when present.

## R8a (percentage points of miss ratio, 95% t intervals over 50 trace means)

| | Behind the better static | Price 0.05 minus this | Holm p |
|---|---|---|---|
| Ledger, price 0.05 | 0.13 (0.07 to 0.20) | | |
| Ledger, price 0.10 | 0.22 (0.13 to 0.31) | -0.08 (-0.13 to -0.04) | < 0.001 |
| Always LFU | 1.21 | -1.07 (-1.50 to -0.65) | < 0.001 |
| Always LRU | 0.77 | -0.63 (-1.00 to -0.27) | < 0.001 |

All three primary tests pass. Within the margin of 0.25 points of the per-cell better static policy: yes (upper end 0.20).
Share of the distance closed: 89% against always LFU, 83% against always LRU. All 800 runs kept their rate.

## R8b (LRU to LFU, 10 seeds)

Stale minus static LFU 2.57 (2.49 to 2.64). Lazy translation removed 63% of it with counter limit 5 and 81% with limit 15.
Limit 15 minus limit 5: -0.46 (-0.51 to -0.40), p < 0.001, all ten seeds. All 40 runs kept their rate.
