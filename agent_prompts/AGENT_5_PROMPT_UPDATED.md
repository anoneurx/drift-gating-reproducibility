# Agent 5 — Bibliographic Reference Verification (v3)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.**
> **Git:** commit and push to `origin/dev` only. Never `main`.

## Mission

Make every citation verifiable. The manuscript still contains a
`[REF-TODO; UNVERIFIED …]` placeholder and **21 of 41 references are
unverified**. That is a credibility failure at a Q1 venue. Finish the job.

## Current state (2026-12-03)

- 41 keys enumerated from `build.py` REFS and `main_template.tex`.
- Verified 19; partially verified 1 (`s4fifo` — OSDI 2026 venue/pages
  unconfirmed); unverified 21; mismatches 0.
- CSV `reports/reference_verification.csv` exists but is **not on dev**.

## Revised tasks

### T1 — Complete all 41 references
For every key, record: citation key, manuscript metadata, verified metadata,
source URL/DOI, access date, status (`verified | partial | mismatch |
unverified`), and notes.

Priority order:
1. The 21 currently unverified.
2. The 1 partial (`s4fifo`) — confirm or correct venue/pages.
3. Re-check the 19 verified for silent metadata drift (year, pages, venue).

Sources: DOI resolution, Crossref, publisher pages, USENIX/ACM DL, arXiv,
Linux docs, CMU PDL. If a source returns 403/blocked, say so; do not guess.

**Acceptance:** 0 `unverified` for references that remain in the manuscript;
any remaining `unverified` has an explicit "cannot verify" note and the
manuscript either removes the claim or does not rely on it.

### T2 — Resolve the `[REF-TODO]` placeholder
- Identify which key the placeholder corresponds to.
- Provide verified metadata (DOI/URL) or recommend removal of the sentence.
- Hand the fix to Agent 3; **do not edit the manuscript yourself.**

### T3 — Correct metadata without editing the paper
- For any mismatch, supply the corrected BibTeX/metadata in the CSV.
- Agent 3 applies it. Keep the CSV schema stable.

### T4 — Freeze and commit
- Commit `reports/reference_verification.csv` to `dev`.
- State the final counts and the exact list of references that must not be
  cited until fixed.

## Removed / deprecated tasks

- Do **not** edit `.tex`, `build.py`, or the bibliography (Agent 3 owns them).
- Do **not** mark a reference verified without an authoritative source.
- Do **not** invent DOIs, page numbers, or venues.

## Allowed edits

`reports/reference_verification.csv`, `agent_results/AGENT_5_RESULTS.md`.

## Report

Counts by status; the `[REF-TODO]` resolution; mismatches and corrections;
sources/access dates; pushed `origin/dev` SHA. State `main` was not touched.
