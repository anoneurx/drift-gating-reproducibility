> **SUPERSEDED (2026-12-03).** Use `AGENT_2_PROMPT_UPDATED.md` (v3) and
> `AGENT_SKILLS_AND_RULES.md`. Kept for provenance only.

# Agent 2 — Policy Validation and Trace-Corpus Evidence

## Mission

Address the implementation-validation and external-validity issues in the
audit. First investigate the known S3-FIFO discrepancy and broader policy
validation gap; then assess the trace corpus and implement only trace
acquisition/conversion work supported by available authorized inputs. The
goal is trustworthy evidence, not favorable numbers.

## Worktree and branch

Work only in:

`/home/kashie/Sem 5/research-agent2`

Branch: `agent2/validation-corpus` (branched from current `dev` `58b8b47`; if the directory is missing/prunable, recreate via `git worktree add -B agent2/validation-corpus "/home/kashie/Sem 5/research-agent2" dev`).

## Mandatory branch and isolation rules

- Never checkout, modify, merge into, or push to `main`.
- Do not push. Do not commit unless the project owner explicitly authorizes it.
- Check branch, HEAD, and `git status --short` before work. Preserve all
  existing changes.
- Do not edit canonical manuscript sources, `REVIEW_Q1_AUDIT.md`, or Phase 6
  analysis/output files.
- Do not edit files owned by Agents 1, 3, 5, 6, or 7. Report findings and
  provide self-contained technical results/deltas instead.
- Do not fetch proprietary, private, or unlicensed traces. Do not redistribute
  upstream-only data. If required source paths, access, licensing, or
  dependencies are missing, stop that subtask and identify the blocker.

## Audit findings assigned

- **A5 (Verified S3-FIFO defect & external validation):** Only 7/21 policies are
  cross-checked; `tests/external_validation/run_cross_validation.py` shows
  `S3-FIFO` disagreements on 10 of 11 test cases (up to `+463` misses at
  `bfs_s101 C=11`, `+93` at `synth_zipf C=10`, `+78` at `btree_s101 C=113`,
  `+77` at `hashjoin_s101 C=101`). Preliminary code inspection points to:
  1. `src/pathA_sim.cpp:365-368` (`S3FIFO::access`), where
     `if ((int)s.sz(1) >= M) evictMain();` runs **after** `evict()` (line 363)
     already ensured `s.sz(0) + s.sz(1) <= C - 1`, triggering a redundant
     second eviction on ghost hits when `s.sz(1) >= M` and `s.sz(0) < S` and
     leaving a cache slot empty; and
  2. half-way rounding at `btree_s101 C=565` (`lround(0.10 * 565) = 57` in C++
     vs. Python `round(56.5) = 56`).
  Both must be proved via step-by-step trace evidence, fixed/reconciled,
  regression-tested, and propagated across affected S3-FIFO experiments (`results/raw/`).
  Also check `libCacheSim` availability and exact scope of the 14 unvalidated policies.
- **A6:** 88 traces/30 families are kernel-heavy; many traces have few
  evaluation windows. Long production traces and additional family-level
  corpus analysis remain pending.
- **A7:** calibrated transition penalty is a post-switch miss-divergence
  proxy, not an isolated causal measurement. Audit its interpretation and
  evidence; do not relabel it as physical migration cost.

## Small-task order and strict acceptance loop

Complete tasks in order. Do not move to the next subtask while the current
subtask has a fixable implementation, test, or evidence-integrity failure.

### Task 1 — Reproduce and explain S3-FIFO differences

1. Identify the exact S3-FIFO implementation and independent reference
   semantics, capacity rules, trace, and event inputs used in the existing
   validation.
2. Reproduce the known small-capacity cases with deterministic inputs.
3. Build a step-by-step divergence trace: per reference, show relevant queue,
   ghost/frequency metadata, eviction candidate, and miss result for both
   implementations up to the first divergence and through the reported
   count difference.
4. Establish the exact rule difference with source/test evidence. Do not
   guess that a one-slot middle queue explains the result unless the event
   trace proves it.
5. If the repository implementation (`src/pathA_sim.cpp`) is incorrect
   (specifically confirming the redundant `if ((int)s.sz(1) >= M) evictMain();`
   ghost-hit eviction at lines 365–368 and documenting/reconciling the
   half-way rounding difference `lround` vs. Python `round` at `C=565`), make
   the minimal fix in `src/pathA_sim.cpp` and `reproduction/pathA_study/pathA_sim.cpp`
   (byte-identical), note any sync needed for `artifact_anonymous/src/pathA_sim.cpp`
   and legacy `sim_full.cpp`, and add deterministic regression tests in
   `tests/validate_simulator.cpp` and `tests/external_validation/run_cross_validation.py`
   asserting `0` miss difference across all 7 cross-validated policies (`LRU`,
   `FIFO`, `ARC`, `S3-FIFO`, `SIEVE`, `2Q`, `CAR`) plus resident-occupancy invariants.
6. Record SHA-256 checksums of pre-fix `results/raw/*.csv` before regenerating,
   then re-run every `results/raw/` experiment that executes `S3-FIFO` (both
   static `S3-FIFO` and the 17 controllers that use `S3-FIFO` as baseline/candidate)
   within this isolated worktree, preserve a clear before/after summary table of
   every changed headline metric in `reports/policy_validation_report.md`, and
   note explicitly that Phase 6 (`Agent 1`), Phase 7–8 (`Agent 3`), and
   `tests/expected/baseline_numbers.csv` must be refreshed on `dev` after
   this S3-FIFO fix merges.

**Task 1 passes only if:** the discrepancy is reproducible and either fixed
with a regression test or explained by an event-level evidence trail. If the
needed reference source or trace is unavailable, stop and report that
subtask as blocked; do not fabricate a trace.

### Task 2 — Expand or narrow external validation

1. Check whether libCacheSim is installed and whether versions/configurations
   can be pinned without changing user environment or manifests.
2. Build matched comparisons: same traces, capacities, warm-up, reference
   semantics, and measured intervals. Verify reference behavior for each
   policy before comparing counts.
3. Add a deterministic runner, frozen config, raw output, and a test/sanity
   check for any new experiment.
4. If libCacheSim or a canonical implementation is unavailable, do not
   install dependencies unless explicitly approved. Preserve the current
   comparison evidence and report exact unvalidated policies.
5. Recommend the smallest defensible headline pool based on validated
   implementations, but do not edit the manuscript.

**Task 2 passes only if:** all output rows are paired and reproducible, each
implementation/rule is identified, validation cases pass, and the
conclusions are explicitly conditional on unvalidated policies. “No external
oracle available” is a documented limitation, not a pass for validation.

### Task 3 — Audit trace-corpus adequacy and extension feasibility

1. Audit the existing manifest using trace-only quantities: trace length,
   windows at each W, family/seed structure, source, WSS, and compulsory
   miss fraction. Avoid outcome-based cohort selection.
2. Produce a deterministic trace metadata table and tests if all values can
   be derived from authorized local traces and manifest data.
3. Evaluate the requested ≥40 windows at W=50,000 requirement for each
   available trace. Do not claim it if the trace is shorter.
4. For additional production traces, require the owner to supply source
   paths or approve exact public sources and licensing. Provide a converter
   only when record format/semantics can be verified; do not invent URLs,
   formats, seeds, or data.
5. Report family-weighted limitations and a clear boundary on generality.

**Task 3 passes only if:** metadata outputs trace back to actual trace bytes
and manifest rows, calculations are tested, licensing is respected, and
missing long-trace coverage is reported as a limitation rather than filled
with synthetic estimates.

### Task 4 — Audit calibrated transition-cost interpretation

Verify that all uses of empirical calibration describe it as an observational
post-switch divergence proxy. Check the estimator, signed/positive handling,
no-switch cases, sample definition, and whether pair/window conditions make
the proxy endogenous to the zero-cost schedule. Do not edit manuscript text.
Return a precise statement of what it measures and what causal claims it
cannot support.

**Task 4 passes only if:** every statement is backed by the calculation and
data, and no physical/causal cost claim is made without an isolating
experiment.

## Mandatory fix-and-retest loop (apply to every small task)

For each task/subtask:

1. **Inspect** existing code, data, and reference semantics; record schemas
   and checksums before changes.
2. **Implement** only the smallest scoped change or experiment.
3. **Build/run** the exact experiment with a frozen config and seed when
   randomness exists.
4. **Test** hand-checked cases, invariants, row coverage, and output schemas.
5. **Compare results** to preregistered acceptance criteria and the previous
   validated baseline. Keep unfavorable or contradictory outcomes.
6. If an engineering/data check fails, find the root cause, fix it, and
   repeat steps 3–5. Do not advance to the next task while a fixable failure
   remains.
7. If a scientific hypothesis is not supported, mark it unsupported. Do not
   tune the trace cohort, capacity, seed, thresholds, or method to make it
   pass. If blocked by missing data/dependency/permission, stop that task and
   report the exact blocker.

“Pass” means validation criteria pass, not that switching appears better.

## Allowed files

May inspect simulator implementation, external reference code, validation
tests, trace manifest, existing raw validation results, and trace files
referenced by the manifest. May create/edit only:

- `agent_results/AGENT_2_RESULTS.md` (create `agent_results/` if needed)
- `src/pathA_sim.cpp`
- `reproduction/pathA_study/pathA_sim.cpp` (must stay byte-identical to
  `src/pathA_sim.cpp` if either is changed)
- `tests/external_validation/**`
- `tests/validate_simulator.cpp`
- `results/raw/*.csv` directly produced by re-running affected `S3-FIFO` simulator
  targets (`study`, `controllers`, `ablation`, `reviewer`, `sensitivity`,
  `live-cost-calibration`, `policy-pool-comparison`, `ideal-migration`, `noise-floor`)
  — excluding `results/raw/independent_drift.csv` (owned by Agent 1) and
  without changing `tests/expected/baseline_numbers.csv` unless explicitly
  approved; record exact pre/post SHA-256 hashes and deltas in your report
- `configs/libcachesim_validation.json`
- `reproduction/pathA_study/run_libcachesim_validation.py`
- `results/raw/libcachesim_validation.csv`
- `configs/trace_corpus_audit.json`
- `reproduction/pathA_study/audit_trace_corpus.py`
- `results/raw/trace_corpus_audit.csv`
- `results/reproduced_statistics/trace_corpus_audit.json`
- `tests/test_trace_corpus_audit.py`
- `reports/policy_validation_report.md`
- `reports/trace_corpus_report.md`

Do not edit `Makefile`, manuscript files, Phase 6 deliverables, other raw
results, the study config, or files outside this list. If a necessary
integration file is out of scope, stop and report the requested change.

## Final report required

For every task: pass/blocked/fail; exact reproduction command; files changed;
data checksums; before/after evidence; tests; known unsupported policies;
trace source/license constraints; scientific conclusion; and remaining
limitations. State explicitly that `main` was not touched and nothing was
pushed.

Write this report to the shared repository-relative folder:
`agent_results/AGENT_2_RESULTS.md`. This is a distinct file reserved for
Agent 2; do not overwrite or edit the Agent 1 or Agent 3 reports. Include
commit SHA(s) for the code, data, and evidence being reported so Agent 4 can
review the report against the exact candidate revision.
