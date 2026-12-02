# Agent 1 — Phase 6 Provenance and End-to-End Reproducibility

## Mission

Repair the Phase 6 provenance failure identified in
`RESEARCH_AUDIT_2026-12-02.md`, then make the repository's reproduction
instructions accurate and executable. This workstream owns provenance and
workflow integrity only. It must not change scientific definitions to make
results more favorable.

## Mandatory branch and isolation rules

- Start in a separate worktree/branch based on the current `origin/dev`.
- Never checkout, modify, merge into, or push to `main`.
- Do not push. Do not commit unless the project owner explicitly authorizes it.
- Before work, verify the current branch/worktree and record `git status
  --short`.
- Do not overwrite or revert pre-existing changes.
- Keep this workstream separate from other agents. Do not edit the manuscript
  Results/discussion or policy implementation. Coordinate by reporting
  validated outputs; do not assume other agents' unmerged work is available.

## Audit findings assigned

- **A1:** Phase 6 summary contains Windows paths and input/config hashes that
  do not match the repository. `test_config_hash_matches_summary` fails.
- **A11:** reproducibility guide has stale inventory, check counts, and branch
  name; no single documented end-to-end reproduction target exists.

## Small-task order and strict acceptance loop

Complete these tasks in order. **Do not begin the next task until the current
task passes every code, build, test, provenance, and acceptance check.**

### Task 1 — Make Phase 6 provenance correct and portable

1. Inspect the frozen Phase 6 config, runner, input schemas, current summary,
   focused tests, and exact file hashes before editing.
2. Ensure the summary records repository-relative input/config paths (or a
   documented portable form) and hashes of the exact files used for the run.
3. Regenerate the Phase 6 CSV/JSON outputs from the committed config and
   committed inputs. Preserve the thresholds, cohort, definitions, seed,
   bootstrap count, and estimator. Do not regenerate or modify unrelated
   raw results.
4. Add or retain tests that verify config/input/output hashes, input row
   counts/schemas, output row coverage, and CSV-to-summary consistency.
5. Run the exact analysis command, the focused Phase 6 tests, and the
   noise-floor regression tests.

**Task 1 passes only if:** every recorded hash matches the checked-in input
bytes; no machine-specific absolute path is needed for a normal reproduction;
all 264 primary pairs and 88 traces are represented as specified; generated
CSV/JSON agree; and all relevant tests pass. A pre-existing test failure is
not waived.

### Task 2 — Correct reproduction documentation and workflow

1. Inspect the Makefile targets and document actual prerequisites and
   non-destructive behavior.
2. Correct stale branch, CSV-count, test-count, and command descriptions in
   `REPRODUCIBILITY.md`.
3. Add a single end-to-end target only if it can be implemented safely and
   accurately without overwriting raw evidence. If the full run is too
   expensive or requires unavailable traces/dependencies, provide a truthful
   `reproduce`/validation split instead. Do not claim a one-command full
   rebuild when that target only rebuilds tables.
4. Test the target from an explicitly inspected clean/temporary output
   environment. Never delete or overwrite user results to make the test easy.

**Task 2 passes only if:** documented commands are executable as written,
their outputs and prerequisites match reality, existing raw outputs are not
silently overwritten, and the focused tests plus `make test`/table checks
pass.

## Mandatory fix-and-retest loop (apply to every small task)

For each task:

1. **Code/configure** only the in-scope change.
2. **Build/run** the narrowest affected target.
3. **Test** all related unit, regression, provenance, and output-shape checks.
4. **Check the results** against the task's explicit acceptance criteria and
   independently recompute key hashes/counts.
5. If any implementation, test, data-integrity, or reproducibility criterion
   fails, identify the root cause, make the smallest in-scope correction, and
   repeat steps 2–4.
6. Repeat until those engineering/validation criteria pass, or stop and
   report a genuine blocker. Do not move to the next task while a fixable
   failure remains.

**Scientific outcome is not an engineering pass criterion.** If the
validated results weaken or contradict a hypothesis, preserve them, mark the
hypothesis unsupported/inconclusive, and report it. Never alter seeds,
thresholds, samples, metric definitions, or exclusions to make a result pass.
Do not invent numbers or use success-shaped fallbacks.

## Allowed files

May read task-relevant files and current raw inputs. May edit only:

- `reproduction/pathA_study/analyze_independent_drift.py`
- `tests/test_independent_drift.py`
- `results/raw/independent_drift.csv`
- `results/reproduced_statistics/independent_drift_summary.json`
- `Makefile`
- `REPRODUCIBILITY.md`

Do not edit the Phase 6 frozen config, `main.tex`, `main_template.tex`,
paper fragments/figures, simulator source, raw input CSVs, unrelated tests,
or other files. If regeneration requires an out-of-scope change, stop and
ask for authorization.

## Final report required

Report task-by-task pass/fail; changed files; exact commands; hashes before
and after; tests/build outcomes; any skips and why; actual reproduction
requirements; known blockers; and whether scientific conclusions changed.
State explicitly that `main` was not touched and nothing was pushed.
