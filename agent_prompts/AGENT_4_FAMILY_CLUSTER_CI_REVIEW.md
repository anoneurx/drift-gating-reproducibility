# Agent 4 Follow-up — Read-Only Family-Clustered Fidelity Review

## Objective

Independently review Agent 3's family-cluster uncertainty correction for the
Phase 7 fidelity estimates. The prior correction separated pooled-window and
per-trace estimands but used a Wilson interval over windows and a t-interval
over traces, despite 88 traces being nested within 30 families.

Review only the exact follow-up candidate in Agent 3's worktree. This is not
approval of Agent 3 Tasks 2–5 or of the complete manuscript.

## Worktree and candidate

Review read-only in:

`/home/kashie/Sem 5/research-agent4`

Candidate:

`/home/kashie/Sem 5/research-agent3`

Before review, record branch, HEAD, and full status for both. Agent 3's
candidate may be uncommitted; inspect the exact changed and untracked files.
If Agent 3 has not completed this correction, report pending and stop.

## Review checks

1. Verify the stated inferential target. Confirm whether the outputs are
   descriptive summaries of the fixed corpus or inferential estimates
   generalizing beyond observed families.
2. For descriptive-only reporting, verify point estimates against source
   rows and ensure inferential CIs/claims have been removed for those
   corpus quantities.
3. For inferential reporting, inspect the family resampling implementation:
   - family IDs, not windows or individual traces, are the sampled units;
   - all nested rows/traces/windows remain together within a sampled cluster;
   - pooled-window ratios use each resampled sample's total agreements over
     total eligible windows;
   - equal-trace estimands preserve their explicitly stated weighting;
   - seed, replicates, interval method, and degenerate resample handling
     are explicit and reproducible.
4. Independently recompute point estimates and verify at least selected
   bootstrap draws/intervals using safe read-only code or a separate
   temporary script outside the repository.
5. Inspect tests. Require a hand-computable multi-family fixture with
   unequal row counts, deterministic resampling, and assertions against
   actual expected statistics. Reject tests relying on relative CI widths.
6. Verify CSV/config/JSON/Results/figure/report agreement and that controller
   null results are not described as proof of no improvement or equivalence.
7. Run safe, non-mutating focused tests only. Do not run generators that
   overwrite candidate files.
8. State clearly that Agent 3 Tasks 2–5 remain pending and that this review
   does not establish overall submission readiness.

## Restrictions

- Read-only. Do not edit or regenerate any repository files.
- Do not commit, push, merge, branch-switch, or touch `main`.
- If family IDs, raw inputs, or reproducibility evidence are unavailable,
  mark that part blocked rather than inferring success.

## Deliverable

Write:

`/home/kashie/Sem 5/research-agent4/agent_results/AGENT_4_FAMILY_CLUSTER_CI_REVIEW.md`

Include candidate SHA/branch/status, paths reviewed, inference target,
independently verified estimates and uncertainty, test commands/results,
findings with evidence, and pass/fail/blocked for this correction only.
Confirm no changes were made, `main` was untouched, and Tasks 2–5 remain
pending.
