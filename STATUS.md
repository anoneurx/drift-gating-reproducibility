# STATUS (agent keeps this current)
Updated: 2026-12-05   Agent session: dev-task-STEP-A (title/build-source decision)

## Project map (fill in at STEP A; do not guess)
- Manuscript source: drift_gating_latex_source/main_template.tex (article) and main_acmart_template.tex (acmart); build.py generates main.tex/main_acmart.tex, then main.pdf/main_acmart.pdf and main.docx.
- Build command: make build (compiles C++ simulator), make pdf (compiles LaTeX → PDF), make documents (generates PDF/DOCX + anon copies)
- Audit file: REVIEW_Q1_AUDIT.md  (found? Y ✅)
- Claims map: claims_to_sources.csv (found? Y ✅)
- Config: configs/study.yaml (found? Y ✅)
- Simulator: src/pathA_sim.cpp (found? Y ✅)
- Result files (raw): 88 CSV files in results/raw/ including calibrated_oracle.csv, controllers.csv, cost_sweep.csv, ctrl_diag.csv, features.csv, finesweep.csv, live_oracle.csv, live_oracle_calibration.csv, noise_floor.csv, oracle_counterexamples.csv, oracle_policy.csv, oracle_summary.csv, oracle_summary_w100000.csv, policy_pool_oracle.csv, policy_pool_static.csv, shadow_ablation.csv, shadow_ranking.csv, switch_cost_calibration.csv, trace_corpus_audit.csv
- Table/figure -> script map:
  * Tables & figures: reproduction/generate_paper_assets.py --results-dir results/raw/
  * Paper numbers: python3 reproduction/check_paper_numbers.py
  * Table VII stats: reproduction/analyze_main_study.py
  * Bootstrap CIs: reproduction/scenario_clustered_bootstrap.py
  * Makefile targets: tables+figures → generate_paper_assets.py; stats → reproduce_statistics.py + audit_h3_ml.py
- Git commit at start of session: c6c0ef44663172c9bd19e4ed398088157e3eba73 (recorded per Step A)

## Current focus
Issue #: N8 (complete)   Plan: ACM TOS/acmart submission version compiles; build.py and Makefile support `--acmart`; next pick from ISSUE_BOARD.md.

## Decisions (user, 2026-12-05)
- Title: keep "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study" (decline N1 title rename). The N1 overclaim fix is in the body (H1/definition/model-relative wording), not the title.
- Build source: keep `drift_gating_latex_source/main_template.tex` as the canonical source. `build.py` generates `main.tex` from it; `main.tex` remains a build artifact, not the hand-edited file.
- Cleanup (2026-12-05): archived stale reviewed PDF/backups/working notes under `reports/archive/`; regenerated `main.txt`; moved the legacy IEEE generator to `reproduction/legacy/`; hardened `scripts/make_anon.sh` (drop backups/bytecode/logs, strip emails and home paths, expanded leak check); regenerated `artifact_anonymous/`. `make documents` OK; `make verify` 13/13 PASS; anonymous identity and stale-title greps clean.

## Done and verified
- REVIEW_Q1_AUDIT.md: all 44 headline claims reproduce exactly per audit (read only)
- claims_to_sources.csv: 156 claim-to-source mappings read only
- configs/study.yaml: all hyperparameters match paper Table II & Sections III-IX (read only)
- src/pathA_sim.cpp: 21 policies implemented; DP oracle, switching controllers, seed 99/4242 recorded (read only)
- Manuscript abstract matches headline numbers: 0.0089 gap, 69.4%/11.8%/18.8% split, Belady 0.0868 (read only)
- make verify + make test: 15/15 tests pass; oracle non-additivity validators 6/6 (verified — ran make verify)
- Issue 2A (oracle claim rewording): complete; edits to abstract (line 64), H1 (line 227), effect size (line 229) per playbook P2; all numbers consistent; make verify 13/13 PASS
- Issue 4 (equivalence logic / TOST): complete; added TOST statement per playbook P4 steps 1-6: 80%-power MDE ≈ 0.023 exceeds 0.02 materiality threshold; study cannot establish equivalence; cannot rule out gains larger than minimum detectable effect without adding workload families; all "no gain"/"negligible" characterizations rewritten as model-relative headroom statements; make verify 13/13 PASS
- Issue 2B (state-aware oracle): complete; added state-aware beam search carrying real cache state (B ∈ {1,4}, β ∈ {0,1}, controller6/all21), 2,112 raw rows over 264 pairs, ex-post best-static fallback; reported achievable lower bounds with family-cluster CIs. controller6 B=4 β=0 gain 0.0033 [0.0011,0.0064], 13/264 pairs and 4/90 groups ≥0.02; β=1 gain 0.0013 [0.0001,0.0034], 5/264 pairs and 1/90 group. all21 β=0 0.0048 before and 0.0028 after excluding the four C=1 pairs. Manuscript updated with method paragraph, table, and revised framing; evidence in results/reproduced_statistics/state_aware_summary.json; make verify 13/13 PASS.

- N8 (ACM TOS/acmart): complete. Installed acmart 2.22 and its Libertine/Inconsolata/newtx fonts into the user `~/texmf` tree (no system sudo). Added `main_acmart_template.tex` TOS front matter, accessible `\Description` text for all six figures, and `--acmart` support in `build.py` plus `make pdf-acmart`. `main_acmart.pdf` compiles in 24 pages with no overfull boxes, no undefined references, and no remaining warnings.

## In progress
- —

## Blocked (needs user)
- —

## Open risks / things that look wrong
- The all21 state-aware β=0 mean is inflated by two C=1 `prog_stringmatch` pairs where W-TinyLFU initialization freezes; the manuscript reports all21 as a sensitivity and gives the excluding-C=1 mean (0.0028). Do not headline the all21 0.0048.
- State-aware search is a heuristic over window boundaries at β ∈ {0,1} only; it is not an optimum and was not run at intermediate costs.

## Next 3 actions
1. Pick next issue from ISSUE_BOARD.md (remaining todo rows in the risk register).
2. Record git commit hash before making any changes.
3. Run `make verify` before and after each issue; keep 13/13 PASS.
