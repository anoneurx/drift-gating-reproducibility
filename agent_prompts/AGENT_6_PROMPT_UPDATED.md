# Agent 6 — Build, PDF, and Artifact Integrity (v3)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.**
> **Git:** commit and push to `origin/dev` only. Never `main`.

## Mission

Own the build. The current `main.pdf` is **stale** (built 10:40 while source is
22:07, and it lacks the Phase 6 body), and the source/PDF contain `TODO:` text.
Your job is a reproducible build whose extracted text matches the committed
source and contains no placeholders.

## Current state (2026-12-03)

- You already fixed the unescaped `wss_turnover_mean` /
  `reuse_interval_jsd_mean` at the generator (`_tex_escape`) with 6/6 tests.
  That fix is uncommitted in `/home/kashie/Sem 5/research-agent6`.
- The escaping fix alone is not enough: the fragment must be regenerated after
  Agent 1's post-S3-FIFO Phase 6 run, and the PDF rebuilt after Agent 3's
  manuscript rewrite.

## Revised tasks (in order)

### T1 — Keep the escaping fix; make the build reproducible
- Keep the one-line generator fix and `tests/test_phase6_tex_escaping.py`.
- Provide a single build command that runs `build.py` twice (bibliography +
  cross-refs), fails non-zero on any LaTeX error, and records the output hash.
- Ensure the build writes no absolute paths into artifacts.

**Acceptance:** `pdflatex` succeeds with 0 errors; 6/6 escaping tests pass; same
source → same page count and no missing refs.

### T2 — Rebuild after each upstream integration
Order:
1. Agent 2 S3-FIFO fix → results changed.
2. Agent 1 re-runs Phase 6 → `phase6_results.tex` regenerated.
3. Agent 3 reconciles manuscript (removes TODO, rewrites abstract, acmart).
4. You rebuild `main.pdf`, `main.docx`, `supplement/supplement.pdf`.

**Acceptance:** PDF created after the source mtime; extracted text contains the
Phase 6 body (`high-drift group`, `Jensen-Shannon`, `44 traces`); grep for
`TODO` and `[REF-TODO]` returns nothing.

### T3 — Apply the confirmed TOS format
- Once Agent 7 confirms, install `texlive-publishers`/`acmart` (owner-approved)
  and build under `acmart` with `\acmJournal{TOS}`.
- If blinding is required, produce the anonymous build via `scripts/make_anon.sh`
  and verify metadata is stripped (author, affiliation, email, repo URL,
  `pdfauthor`).
- If U1 is unresolved, build both `article` and `acmart` variants and mark the
  decision BLOCKED; do not assume.

**Acceptance:** format matches confirmed policy; anonymized build leaks no
identity; both variants build cleanly if the policy is unresolved.

### T4 — Artifact integrity report
- Record source SHA, build time, page count, PDF SHA-256, and extracted-text
  checks (Phase 6 present, no TODO, abstract word count).
- Confirm the named submission PDF is **outside git** unless the owner says
  otherwise.

## Removed / deprecated tasks

- Do **not** change scientific values or manuscript claims.
- Do **not** hand-edit generated fragments; fix the generator.
- Do **not** ship a PDF whose mtime predates the source.

## Allowed edits

`drift_gating_latex_source/build.py`, `scripts/make_anon.sh` (build only),
`drift_gating_latex_source/*.pdf`, `drift_gating_latex_source/*.docx`,
`supplement/supplement.pdf`, `tests/test_phase6_tex_escaping.py`,
`reproduction/pathA_study/analyze_independent_drift.py` **only** for the
escaping hunk (coordinate with Agent 1), `reports/build_integrity.md`,
`agent_results/AGENT_6_RESULTS.md`.

Do not edit manuscript prose or statistics.

## Report

Before/after hashes, page count, extracted-text checks, format decision,
anonymization evidence, pushed `origin/dev` SHA. State `main` was not touched.
