# R15: notes added after the runs

- The plan (`docs/PLAN_R15.md`) asked for an unused desktop. The laptop was in light use during part of the runs (editor, browser,
  short network commands). No run was excluded or repeated; `other_cpu_s` in each row records the load.
- All 360 runs finished in one session, without kills. `r15.json` is the output of `python -m experiments.r15_analysis`.
- The analysis script was written before the runs. Afterwards its Holm correction was changed from statsmodels to the function in
  `experiments/r10_analysis.py`, because statsmodels was not installed; the method is the same.
- `explore.jsonl` comes from `experiments/kernel/r15_explore.py`, which was not planned and was written after the results of R15a were seen.
  A first round (no huge-page cells) was not kept. It gave 83 to 86 ms at 4 GiB for 0, 60 and 120 cgroups.
