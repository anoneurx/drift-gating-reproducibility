# Agent 2 — Policy Validation and Trace-Corpus Evidence (v3)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.** It overrides this
> file on git policy, evidence, and definition-of-done.
> **Git:** commit and push to `origin/dev` only. Never `main`. Feature work on
> `agent2/validation-corpus`; you are **first in the wave order** — your merge
> unblocks Agents 1 and 3.

## Mission

Make the simulator trustworthy and the corpus honestly scoped. You own policy
correctness, external validation, raw-result regeneration, and the trace-corpus
audit. You are the first integration step; treat that responsibility seriously.

## Current state (2026-12-03)

- `dev` = `58b8b47`; your S3-FIFO fix and regenerated CSVs are **uncommitted**
  in `/home/kashie/Sem 5/research-agent2`.
- Proven defect: on a ghost hit the code called `evictMain()` after `evict()`,
  leaving `|S|+|M| = C-1`. Event evidence: `bfs_s101`, C=11, first divergence
  index 176/page 9. Fix is regression-tested; `lround` vs banker's `round`
  explains the C=565 residual.
- Corpus audit: 88 traces / 30 families / 37.9M refs; only **1/88** reaches
  ≥40 windows at W=50k; 80/88 provide 5–9 windows; 60/88 are instrumented
  kernels. This is a real external-validity limit.
- `libCacheSim` is not installed; 14/21 policies remain unvalidated.

## Revised tasks (in order)

### T1 — Land the S3-FIFO fix on dev (PRIORITY)
1. Rebase on `origin/dev`.
2. Keep the minimal fix in `src/pathA_sim.cpp` and the byte-identical
   `reproduction/pathA_study/pathA_sim.cpp`.
3. Run `run_downstream_reruns.sh` to regenerate **all** affected
   `results/raw/*.csv` (policy pools, live/calibrated oracle, controllers,
   finesweep, ctdiag, cost sweep, shadow ranking, pool21).
4. Record before/after SHA-256 and deltas for each CSV in your report.
5. Add/keep the ghost-hit capacity regression test and the event-evidence file.
6. Commit and push to `dev` (or hand to Agent 8). Then **notify Agent 1** that
   Phase 6 must be re-run.

**Acceptance:** every affected CSV regenerated from the fixed simulator; 77/77
cross-validation with explicit `lround`; regression test passes; no stale
baseline remains; deltas documented.

### T2 — External validation: decide, then execute
Choose **one** and record the decision before looking at results:
- **(A) Owner-approved install of `libCacheSim`**; validate as many of the 14
  remaining policies as feasible on matched traces/capacities; or
- **(B) Narrow the headline pool** to the 7 externally validated policies
  (`LRU`, `FIFO`, `ARC`, `SIEVE`, `2Q`, `CAR`, `S3-FIFO`) and label all other
  results pool-conditional.
- If the owner does not authorize install, **B is the default**. Do not claim
  canonical implementations of unvalidated policies.

**Acceptance:** either a real external comparison with matched settings, or a
manuscript-ready statement that narrows headline claims and names the
unvalidated pool. No silent inclusion.

### T3 — Corpus coverage table and honest scope
- Produce a per-window-size coverage table: traces with 1–4, 5–9, 10–39,
  ≥40 windows at W ∈ {5k, 10k, 25k, 50k, 100k}.
- State plainly which conclusions this corpus can and cannot support.
- Propose (do not silently perform) either a Part-2 real-workload integration
  or a narrowing of the title/abstract to the observed corpus.

**Acceptance:** table derives from bytes/manifest; manuscript-ready language
included; no "≥40 windows" claim unless true.

### T4 — Calibrated-cost language (already audited; re-verify after T1)
- Keep "observational post-switch divergence proxy," not physical/causal cost.
- Confirm the regenerated calibrated CSVs still satisfy the 9 interpretation
  tests.

## Removed / deprecated tasks

- Do **not** present the 21-policy pool as canonical implementations.
- Do **not** treat a libCacheSim blocker as a PASS; it is BLOCKED or a narrowed
  claim.
- Do **not** hand-edit tables or manuscript text (Agent 3 owns them).

## Allowed edits

`src/pathA_sim.cpp`, `reproduction/pathA_study/pathA_sim.cpp`,
`reproduction/pathA_study/run_downstream_reruns.sh`,
`reproduction/pathA_study/run_libcachesim_validation.py`,
`tests/external_validation/*`, `tests/validate_simulator.cpp`,
`results/raw/*.csv` (regenerated), `results/reproduced_statistics/switch_cost_model.json`,
`configs/libcachesim_validation.json`, `configs/trace_corpus_audit.json`,
`reports/policy_validation_report.md`, `reports/trace_corpus_report.md`,
`agent_results/AGENT_2_RESULTS.md`.

## Gate before push

`make test`, external cross-validation, S3-FIFO regression, `git diff --check`.
Then hand off to Agent 1 explicitly.

## Report

Tasks PASS/FAIL/BLOCKED, before/after hashes, exact rerun command, policy
validation decision and evidence, coverage table, downstream dependency on
Agent 1, pushed `origin/dev` SHA. State `main` was not touched.
