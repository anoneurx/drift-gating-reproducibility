# Agent 3 Follow-up — Family-Clustered Fidelity Uncertainty

## Objective

Resolve the remaining uncertainty issue in the Phase 7 fidelity summaries.
The current implementation reports:

- pooled-window fidelity, with a Wilson interval treating 9,564 windows as
  independent; and
- an equal-trace mean with a t-interval treating 88 traces as independent.

The traces are nested in 30 families. Unless the analysis is explicitly
limited to descriptive summaries of this fixed corpus, neither interval may
claim sampling uncertainty while ignoring the family structure. This is a
methods correction, not an invitation to select the interval that looks best.

## Worktree and branch

Work only in:

`/home/kashie/Sem 5/research-agent3`

Expected branch: `agent3/statistics-manuscript`.

Before work, record branch, HEAD, and status. Preserve all existing changes.
Do not edit other worktrees or the original checkout.

## Required sequence

1. Inspect the fidelity inputs, family mapping, current calculation/config,
   focused tests, summary, Results fragment/figure, and Agent 3 report.
2. Decide and state the inferential target before calculating new intervals:
   - If the claim is only about the observed fixed corpus, report the exact
     pooled-window and/or equal-trace values as descriptive census summaries
     and remove inferential CIs for those corpus quantities; or
   - If generalizing beyond these observed families, use a family-clustered
     procedure for each inferential estimand.
3. If using a family-cluster bootstrap:
   - Resample the 30 family IDs as clusters, with replacement.
   - Keep all traces, ranking rows, and windows within each sampled family
     together; duplicate all members when a family is drawn more than once.
   - Define the pooled-window statistic as total agreements divided by total
     eligible windows within each bootstrap sample.
   - Define the equal-trace statistic by calculating each trace's fidelity
     and averaging traces according to the explicitly stated weighting in
     each resampled family sample. Do not call an equal-trace mean a
     family-weighted mean.
   - Freeze and document the deterministic seed, number of replicates,
     percentile/BCa interval method, family count, and any handling of
     degenerate resamples. Do not choose these based on which interval is
     favorable.
   - Report the point estimate and interval for the same statistic and
     weighting. Preserve the observed-corpus point estimates.
4. Add focused tests using a small hand-computable fixture with multiple
   families and unequal rows per family. Assert the exact point estimands,
   family-level resampling behavior/determinism, and output-to-config
   consistency. Remove the test that asserts one interval must be wider than
   another; relative CI widths do not prove estimand consistency.
5. Regenerate all affected outputs from the analysis script. Ensure CSV,
   config, JSON, Results fragment, figure, and report agree. State the
   inferential population and limitations adjacent to the results.
6. Rerun the focused test suite and the narrowest applicable analysis
   command. If any engineering or integrity check fails, fix the root cause
   and repeat. Do not proceed while a fixable failure remains.
7. Do not begin Agent 3 Tasks 2–5 as part of this follow-up.

## Scientific integrity constraints

- Keep all observed data, trace selection, outcome definitions, and the two
  fidelity point estimands unchanged.
- Do not choose descriptive-only reporting or a cluster-bootstrap variant
  based on which gives a desired conclusion. Explain the target and
  limitations.
- Do not call 88 traces independent when they share 30 families.
- Do not interpret non-significance as equivalence or proof that no
  controller can improve.
- Preserve null, adverse, and imprecise results.
- If family identifiers or data are inadequate for a defensible inferential
  interval, report the estimates descriptively and mark generalization as
  unresolved; do not fabricate precision.

## Allowed edits

Edit only these files as needed:

- `agent_results/AGENT_3_RESULTS.md`
- `configs/shadow_regret.json`
- `reproduction/pathA_study/analyze_shadow_regret.py`
- `tests/test_shadow_regret.py`
- `results/reproduced_statistics/shadow_regret.csv`
- `results/reproduced_statistics/shadow_regret_summary.json`
- `drift_gating_latex_source/phase7_results.tex`
- `drift_gating_latex_source/figs/fig_shadow_regret.pdf`

If a needed change is outside this list, stop and request authorization.
Do not edit Agent 1/2 files or other manuscript sources.

## Report and acceptance criteria

Append a dated section to `agent_results/AGENT_3_RESULTS.md` containing:

- the target population and each estimand's unit/weighting;
- whether the estimates are descriptive or inferential;
- interval method and family-cluster treatment, if applicable;
- bootstrap seed/replicates and exact command, if applicable;
- test cases, commands, results, retries, and skips;
- changed paths, output consistency checks, and final status;
- interpretation and limitations;
- explicit confirmation that `main` was not touched and nothing was pushed.

Pass only if no inferential interval treats nested windows/traces as
independent, each estimate and interval refer to the same estimand, the test
checks actual calculations rather than interval widths, and generated outputs
agree. This follow-up does not complete Tasks 2–5.

Do not commit, push, merge, or modify `main`. Ask the owner before making a
commit.
