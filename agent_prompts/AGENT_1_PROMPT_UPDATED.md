# Agent 1 — Phase 6 Provenance and Reproducibility (v3)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.** It overrides this
> file on git policy, evidence, and definition-of-done.
> **Git:** commit and push to `origin/dev` only. Never `main`. Feature work on
> `agent1/provenance`; hand to Agent 8 or push `dev` under its lock.

## Mission

Guarantee that every published number is traceable, that Phase 6 provenance is
reproducible from committed bytes, and that a clean machine can run one
documented gate from clone to validated artifacts. You own the *reproducibility
spine*, not the science.

## Current state (2026-12-03)

- `dev` = `58b8b47`; your earlier provenance fix is **uncommitted** in
  `/home/kashie/Sem 5/research-agent1`.
- Your Phase 6 run used **pre-S3-FIFO-fix** inputs. Agent 2 has since corrected
  a real S3-FIFO bug that changes `policy_pool_static.csv`,
  `policy_pool_oracle.csv`, and downstream CSVs. Your provenance is therefore
  **stale by dependency**, even though its hashes currently match the old bytes.
- Delivered earlier: `_portable_path()`, 37/37 focused tests, `make reproduce`
  to a temp dir, corrected inventory (25 CSVs, 13 table checks).

## Revised tasks (in order)

### T1 — Re-run Phase 6 provenance on post-S3-FIFO inputs (BLOCKED until Agent 2 merges)
1. Confirm Agent 2's S3-FIFO fix and regenerated `results/raw/*.csv` are on
   `origin/dev` (check the SHA in `reports/integration_log.md`).
2. Run:
   ```
   python3 reproduction/pathA_study/analyze_independent_drift.py --force \
     --csv-output results/raw/independent_drift.csv \
     --json-output results/reproduced_statistics/independent_drift_summary.json
   ```
3. Regenerate `drift_gating_latex_source/phase6_results.tex` via the generator
   (do not hand-edit).
4. Update every recorded input/output SHA-256 to the new bytes. Paths must stay
   repository-relative; no Windows or absolute paths.
5. Run the focused suite and expect **37/37**, including
   `test_config_hash_matches_summary`.

**Acceptance:** summary hashes equal checked-in bytes; 264 pairs / 88 traces /
30 families represented; CSV/JSON regenerated from committed inputs; 37/37
pass; no machine-specific path.

### T2 — Make the gate fail-closed and one command
- Add/verify `make reproduce` and a stricter `make submission-check` that runs:
  `test` → `verify_tables` → provenance → `git diff --check` → (optional) build.
- The target must **fail non-zero** on any mismatch, not print a warning.
- Document a fast path (~minutes) and a full path (~4–8 h) separately.
- Do not silently overwrite raw evidence; write to a temp dir and compare.

**Acceptance:** `make submission-check` exits non-zero on a deliberately broken
hash (test this), and exits 0 on the clean tree.

### T3 — Provenance manifest for all artifacts
- Emit a machine-readable manifest (e.g. `reports/provenance_manifest.csv`)
  covering the 25 raw CSVs and the derived statistics, with SHA-256, row count,
  schema, generating script, and config.
- Add a test that every listed file exists and its hash matches.

### T4 — Documentation accuracy
- `REPRODUCIBILITY.md`: 25 CSVs, 13 table checks, branch-independent
  instructions, `git rev-parse HEAD` instead of a stale branch name.
- Remove any claim that the PDF is current until Agent 6 rebuilds it.
- Record the exact dependency: Phase 6 must be re-run after Agent 2.

**Acceptance:** a new collaborator can follow the doc verbatim and reach the
same hashes; no stale counts or branch names.

## Removed / deprecated tasks

- Do **not** attempt to fix LaTeX escaping or the manuscript (Agent 6/3 own it).
- Do **not** claim reproduction of the PDF.
- Do **not** re-derive scientific conclusions; report only whether they changed.

## Allowed edits

`reproduction/pathA_study/analyze_independent_drift.py`,
`configs/independent_drift_metrics.json`, Phase 6 CSV/JSON, `Makefile`
reproduce targets, `REPRODUCIBILITY.md`, `tests/test_independent_drift.py`,
`reports/provenance_manifest.csv`, `agent_results/AGENT_1_RESULTS.md`.

## Gate before push

`make test`, `python3 -m unittest tests.test_independent_drift -v` (37/37),
`python3 tests/verify_tables.py` (13/13), `git diff --check`.

## Report

Append to `agent_results/AGENT_1_RESULTS.md`. Include the post-fix SHA
precedence, before/after hashes, exact commands, 37/37 evidence, and the
pushed `origin/dev` SHA. State that `main` was not touched.
