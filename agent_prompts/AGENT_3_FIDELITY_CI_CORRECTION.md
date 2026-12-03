# Agent 3 Follow-up — Fidelity Estimate and Confidence-Interval Consistency

## Objective

Correct the Phase 7 Task 1 fidelity reporting in the existing Agent 3
worktree. The review identified a possible estimand mismatch: the reported
pooled-window estimate is `0.4896486826`, while the reported 95% interval is
`[0.5060967866, 0.6264702495]`, which appears to be based on per-trace
fidelity. Resolve this from the actual data and code; do not assume which
summary is intended.

Also ensure statements about online controllers use inferentially accurate
language. A non-significant result means that the analysis did not detect a
difference; it does not prove that no controller can improve.

## Worktree and branch

Work only in:

`/home/kashie/Sem 5/research-agent3`

Expected branch: `agent3/statistics-manuscript`.

Verify the current directory, branch, HEAD, and `git status --short` before
starting. Preserve all existing changes. Do not copy changes from another
worktree, switch branches, or edit the original checkout.

## Required work

1. Inspect the fidelity inputs, calculation, interval method, configuration,
   summary JSON, generated Phase 7 Results fragment/figure if they report
   fidelity, tests, and `agent_results/AGENT_3_RESULTS.md`.
2. Explicitly define the estimand(s), including the unit and weighting:
   - pooled-window fidelity, if reported; and/or
   - trace-level mean fidelity, if reported.
3. Independently recompute the point estimate and its 95% interval for each
   reported estimand from the source rows. Use a CI method appropriate to
   the stated sampling unit and preserve family clustering where applicable.
   Do not pair a pooled-window estimate with a trace-level interval.
4. Add a focused test that fails if the reported estimate and interval use
   different estimands, and checks the chosen calculation against a small
   hand-computable fixture.
5. Update all affected generated outputs and report text so the estimate,
   interval, method, unit, and wording agree. Regenerate outputs from the
   analysis script; do not hand-edit generated numbers.
6. Replace any absolute claim that controllers cannot improve with wording
   that accurately reflects the tested comparison and uncertainty, such as
   “no statistically significant improvement was detected under this
   analysis,” if supported by the actual test.
7. Run the focused tests and the narrowest applicable reproduction command.
   Check output consistency among CSV, JSON, figure/Results fragment, and
   report. If any fixable check fails, correct it and repeat the checks.
8. Do not start Agent 3 Tasks 2–5 as part of this follow-up. Their original
   dependency gates remain in force.

## Scientific integrity constraints

- Do not change the trace cohort, outcome definition, window selection,
  controller set, or inference method merely to obtain a preferred result.
- Do not tune a CI or switch estimands after looking for a favorable
  conclusion. Clearly distinguish all prespecified/descriptive estimands.
- Preserve a valid null, adverse, or imprecise result.
- If the available data cannot support a defensible interval, report that
  limitation and mark the affected claim unresolved rather than inventing
  an interval.

## Allowed edits

Edit only these files in the assigned worktree, and only if needed for this
correction:

- `agent_results/AGENT_3_RESULTS.md`
- `configs/shadow_regret.json`
- `reproduction/pathA_study/analyze_shadow_regret.py`
- `tests/test_shadow_regret.py`
- `results/reproduced_statistics/shadow_regret.csv`
- `results/reproduced_statistics/shadow_regret_summary.json`
- `drift_gating_latex_source/phase7_results.tex`
- `drift_gating_latex_source/figs/fig_shadow_regret.pdf`

Do not edit other manuscript sources or any Agent 1/2 files. If a necessary
change falls outside this list, stop and request authorization.

## Report and completion criteria

Update only Agent 3's existing report at
`agent_results/AGENT_3_RESULTS.md`. Add a clearly dated follow-up section
that records:

- the exact estimand(s), weighting, interval method, and sampling unit;
- independently recomputed estimates and intervals;
- the source rows/files and exact commands used;
- test/build results, including any retries or skips;
- changed paths and final worktree status;
- whether the scientific interpretation changed;
- an explicit statement that `main` was not touched and nothing was pushed.

Task passes only when each displayed point estimate and interval correspond
to the same defined estimand, the focused test enforces that requirement,
all generated representations agree, and claims match the actual tests.
Passing does not mean the research hypothesis is supported.

Do not commit, push, merge, or modify `main`. Ask the owner before creating a
commit.
