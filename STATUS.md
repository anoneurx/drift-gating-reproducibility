# STATUS (agent keeps this current)
Updated: 2026-12-10   Session: Q1 revision (REVISION_PLAN.md)

## Submission manuscript
- **ONLY submission source:** `drift_gating_latex_source/main_acmart_template.tex` -> `python3 build.py --acmart` -> `main_acmart.pdf` (+ `supplement/supplement.pdf`).
- `main_template.tex` / `main.pdf` (article format) is LEGACY and out of date (old framing, no held-out study). Do not submit it.

## Revision state (see REVISION_PLAN.md for the todo table)
- Done: T0-T4, T5 (held-out primary, HC1-HC5 supported), T6 (planted v2), T7 (published claims), T8a-c (structure, sections, framing), README.
- Held-out secondary phase (S1) complete 2026-12-10; reported in sec:holdout (HC4 does not replicate in controller6).
- Phase 2 (PREREG_ADDENDUM_REALSYSTEM.md) complete 2026-12-10: Redis RS1-RS4 supported; object-size BH1-BH2 supported; second published-claims audit (+ sized secondary) done. New sec:realsystem, tab:published2, supplement S-sec:supp-realsystem.
- Final gate passed after Phase 2 (0 undefined refs, make verify 15/15, check_paper_numbers OVERALL OK incl. 17 JSON-derived phase-2 checks; main 32 pp after second review, supplement 17 pp). PR #1 merged into main (c7288e6), tagged v1.0-submission, GitHub release created, Software Heritage save requested (id 2747656). Left for authors: merge PR, Zenodo DOI, confirm TOS page limit.


## Orient (2026-12-08)
- **Goal (user):** Turn draft into a METHODOLOGY paper for ACM TOS. Contribution = Headroom Audit Protocol (HAP): definitions, validity conditions, proofs, decision rules, runnable tool. 88-trace results = VALIDATION CASE STUDY only.
- **Skill check:** `tos-paper-completion` skill NOT available in this environment; no `SKILL.md` / `references/` files found in repo. Following user's stated Golden Rules.
- **Git:** `c6c0ef44663172c9bd19e4ed398088157e3eba73` (from prior STATUS). Working tree currently dirty (modified: check_paper_numbers.py, drift_gating_latex_source/main.tex, main_acmart.pdf/.tex/_template.tex, main_template.tex, noise_floor_results.tex, supplement/supplement.pdf; untracked: PATH_A_STUDY_PROTOCOL.md, STATUS_REPORT.md, drift_gating_latex_source/supplement/, reports/agentB/, reports/verification_round2.md). These are treated as existing user work; no reverts.
- **Manuscript sources:** canonical = `drift_gating_latex_source/main_template.tex` (article; `build.py` generates `main.tex`); TOS/acmart = `drift_gating_latex_source/main_acmart_template.tex` (build via `python3 build.py --acmart` / `make pdf-acmart`). Both must be kept consistent where claims overlap.
- **Audit/artifacts present:** `REVIEW_Q1_AUDIT.md` (Y), `claims_to_sources.csv` (175 rows, Y), `configs/study.yaml` (Y), `src/pathA_sim.cpp` (Y), raw results in `results/raw/` (many CSVs), `Makefile`, `check_paper_numbers.py`.
- **Build/verify:** `make build`, `make pdf`, `make pdf-acmart`, `make verify` (13/13 PASS last recorded), `make test`.
- **Key mismatch found (Phase 1 target):** `main_template.tex` is framed as "A Reproducible Headroom Study..." (measurement paper) and has no P1-P7 labels. `main_acmart_template.tex` already contains partial HAP/P1-P7 framing ("six-step... P1-P6, plus optional exploratory baseline P7") and a HAP protocol box — but wording/count needs consistency audit ("intro says 7, Sec 8 says 6+1" per user task).
- **Rule 10 gate:** Phase 1 tasks 1-2 require changing title/contributions. I must STOP and ask before changing title or contributions.

## Current focus
Issue #: Phase 1, Task 1 (blocked pending user decision)   Plan: WORKLOG.md (2026-12-08 orient)

## Decisions (user, 2026-12-05, preserved)
- Title: keep "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study" (decline N1 title rename). The N1 overclaim fix is in the body (H1/definition/model-relative wording), not the title.
- Build source: keep `drift_gating_latex_source/main_template.tex` as the canonical source. `build.py` generates `main.tex` from it; `main.tex` remains a build artifact, not the hand-edited file.
- Cleanup (2026-12-05): archived stale reviewed PDF/backups/working notes under `reports/archive/`; regenerated `main.txt`; moved the legacy IEEE generator to `reproduction/legacy/`; hardened `scripts/make_anon.sh`; regenerated `artifact_anonymous/`.

## Done and verified (prior)
- See CHANGELOG_AGENT.md for detailed history.
- make verify 13/13 PASS last recorded (2026-12-05 session notes). Not re-run this orient session (no paper-number changes).

## In progress
- Orient complete; awaiting user decision for Phase 1 reframing (title/contributions).

## Blocked (needs user)
- **Phase 1 Task 1/2 (title + contributions) — requires rule-10 decision.** See report.

## Open risks / things that look wrong
- The all21 state-aware β=0 mean is inflated by two C=1 `prog_stringmatch` pairs; manuscript reports all21 as sensitivity and gives excluding-C=1 mean (0.0028). Do not headline all21 0.0048.
- State-aware search is a heuristic over window boundaries at β ∈ {0,1} only; not an optimum and not run at intermediate costs.
- Canonical article template and acmart template have diverged in framing (study vs HAP protocol). Reframing must keep claims/numbers consistent across both.
- 14/21 policies unvalidated against third-party reference (libCacheSim); only 7 cross-checked. Primary conclusions must stay on cross-checked pools.
- No `tos-paper-completion` skill/references in repo; may miss TOS-specific checklist from that skill.

## Next 3 actions
1. Get user decision on title/contributions reframing (rule 10).
2. After decision: Phase 1 Task 1 - draft new title+abstract (<=200 words, <=3 numbers, says "protocol") in chosen template(s); verify word/number counts.
3. Run `make verify` / build check as appropriate; update claims_to_sources.csv + CHANGELOG_AGENT.md.
