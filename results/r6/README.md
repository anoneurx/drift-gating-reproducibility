# R6 results

Plan and deviations: `docs/PLAN_R6.md` (tag `plan-r6`). `r6.json` and `r6e.json` are written by `experiments/r6_analysis.py`,
`headroom.json` by `experiments/headroom.py`; `experiments/verify_r6.py` recomputes the first two with separate code. Differences are
percentage points of miss ratio; brackets are 95% t intervals.

| Block | Raw runs | Runs | Main result |
|---|---|---|---|
| R6a 25 unseen traces | `results/r6_traces/20261220T101119Z` | 900 | Ledger controller 0.14 (0.02 to 0.27) behind the better static policy, always LFU 0.31, always LRU 2.25. None of the four primary tests is significant after Holm's correction, and the non-inferiority margin of 0.25 is missed. |
| R6b synthetic phases, new seeds | `results/r6_synthetic/20261220T155854Z` | 120 | Ledger controller against the better static policy: popularity_shift +0.74 (0.57 to 0.92, worse), scan_bursts -0.23 (-0.49 to 0.03). |
| R6c application traces of R3 and R4b | `results/r6_app/20261220T170011Z`, repeats in `results/r6_app_repeat/20261220T172547Z` | 360 + 22 | LFU better on 17 of 20. Ledger from LFU level with static LFU; controllers from LRU 0.55 to 0.92 behind. |
| R6e second machine | `results/r6e/20261220T095243Z` | 48 | LRU to LFU: stale state costs 2.45 (2.35 to 2.55), lazy translation saves 1.54 (1.48 to 1.60). |

R6d (K2 and K3 on the fixed kernel) is in `results/k2_fix` and `results/k3_fix`. `*.environment.jsonl` lists what else ran on the machine.
