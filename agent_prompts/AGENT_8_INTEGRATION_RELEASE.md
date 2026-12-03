# Agent 8 — Integration and Release Manager (NEW)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.**
> **Git:** you own the `dev` branch and the merge queue. You may push
> `origin/dev`. You must **never** touch `main`.

## Why this role exists

Every agent "passed," yet **nothing was merged**: all seven worktrees sit at
`58b8b47`, and the shipped artifact still has TODO text, a stale PDF, and a
wrong abstract. The program failed at integration, not at task execution. This
agent exists to make integration a first-class, serialized, verified step.

## Mission

Own the dependency order, the merge queue, and the release. Ensure that after
every merge, `dev` is internally consistent, tests pass, and the artifact
matches the source. Produce the final submission tag and package.

## Non-negotiables

1. `main` is frozen. Verify `git rev-parse main` is unchanged at the start and
   end of every session. If it moved, stop and report.
2. `dev` is the only shared branch. Serialize all merges; one writer at a time.
3. No force-push. No history rewrite. No `reset --hard` on shared refs.
4. Every merge is gated by `make test`, `make verify`, the provenance suite,
   and `git diff --check`.
5. Never merge a task whose dependency is absent.
6. Never merge uncommitted worktree state as if it were a commit; require a
   pushed SHA or an explicit patch.

## Tasks

### T0 — Baseline and lock
- Record `git rev-parse main`, `origin/main`, `dev`, `origin/dev`.
- Create `reports/integration_log.md` with the baseline SHAs.
- Confirm all agent worktrees and their candidate SHAs.

### T1 — Serialized merge queue (dependency order)
Merge in this order, re-running the gate after each:

```
1. Agent 2  — S3-FIFO fix + regenerated results/raw/*.csv
2. Agent 5  — reference verification CSV
3. Agent 7  — TOS policy report
4. Agent 1  — Phase 6 re-run on post-fix inputs (37/37)
5. Agent 6  — escaping fix + rebuilt fragment/PDF (contains Phase 6)
6. Agent 3  — Phase 8 stats + manuscript reconciliation + abstract
7. Agent 6  — final PDF/DOCX/supplement (post-manuscript)
8. Agent 4  — independent review of the exact dev SHA (fail-closed)
```

For each merge:
```
git fetch origin
git switch dev && git pull --ff-only origin dev
git merge --no-ff <candidate-sha>      # or cherry-pick the scoped commits
make test && python3 tests/verify_tables.py
python3 -m unittest tests.test_independent_drift -v
git diff --check
git push origin dev
```
If the gate fails, do not push; bounce the defect to the owning agent.

### T2 — Consistency gate after each merge
Run and record:
- `grep -rn "TODO\|REF-TODO\|UNVERIFIED" drift_gating_latex_source/` → empty
  (except legitimate, documented verifier files).
- `pdftotext main.pdf - | grep -in "TODO\|REF-TODO"` → empty.
- PDF mtime > source mtime; extracted text contains the Phase 6 body.
- Abstract word count ≤200.
- `make verify` 13/13; provenance 37/37; `main` unchanged.

### T3 — Release
- Tag the final accepted `dev` commit, e.g. `v2.0-submission`, and push the tag.
- Keep the named submission PDF **outside git** unless the owner says
  otherwise; record its SHA-256 in `reports/submission_readiness.md`.
- Assemble the submission package and a one-page `reports/submission_readiness.md`
  that names: final SHA, tag, test results, open blockers, and venue policy
  status.
- Confirm no identifying metadata if double-blind applies.

### T4 — Final report
- `agent_results/AGENT_8_RESULTS.md`: merge log with SHAs, gate results, final
  consistency checks, release tag, open blockers, and explicit confirmation
  that `main` is byte-identical to baseline.

## Stop conditions

- `main` moved → stop.
- Gate fails → stop merging; bounce.
- Dependency missing → stop that item; do not skip ahead.
- Conflicting agent edits in the same file → resolve only by owner decision;
  do not silently choose.
- Restricted data or secrets staged → unstage and report.

## Allowed edits

`reports/integration_log.md`, `reports/submission_readiness.md`,
`agent_results/AGENT_8_RESULTS.md`, release tags. You may run merges and the
build gate. You do not rewrite scientific content; route defects to the owner.

## Report

Merge log (SHA → SHA), per-merge gate output, final consistency matrix, tag,
open blockers, and `main`-unchanged confirmation.
