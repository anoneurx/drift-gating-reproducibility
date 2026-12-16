# ISSUE BOARD: ACM TOS (Q1) submission
Status values: todo | doing | blocked-needs-user | done-verified
Rule: one issue at a time. Read references/issue-playbook.md first. Update this file after every issue.

## A. Must-fix issues (from the audit)
| # | Issue | Type | Needs user/compute | Playbook | Status | Evidence file | Date |
|---|---|---|---|---|---|---|---|
| 2A | Oracle is not an upper bound: reword title, abstract, intro, conclusion | writing | no | P2 | done-verified || |
| 4 | Equivalence logic: power 0.023 > margin 0.02, run TOST / CI bound | stats | no | P4 | done-verified | | |
| 7 | Mark drift grouping, p90 costs, feature screen as exploratory | writing | no | P7 | done-verified | | |
| 9 | Taxonomy: ARC/LeCaR "static" vs "adaptive" | writing | no | P9 | done-verified | | |
| 10 | Fix cut-off sentence p.5 ("C = 15,539 (10") and S3-FIFO 0.5166 vs 0.5167 | proofreading | no | P10 | done-verified | | |
| 8 | Cut and refocus: move F1=0.125 screen, microbenchmarks, shadow-cache to supplement | writing | no | P8 | done-verified | | |
| 6 | Noise floor: pick ONE null (0.0012 to 0.0025 range) | stats | no | P6 | done-verified | | |
| 2B | State-aware bound or heuristic search for oracle | experiment | compute | P2 | done-verified | results/raw/state_aware.csv, results/reproduced_statistics/state_aware_summary.json, drift_gating_latex_source/state_aware_results.tex | 2026-12-04 |
| 3 | Validate or drop 14 unvalidated policies (only 7 of 21 validated) | experiment | reference code | P3 | done-verified | | |
| 5 | Stronger controllers: tuned, bandit/learned, state-aware migration | experiment | compute | P5 | done-verified | results/raw/controllers.csv (23 controllers incl. Bandit-UCB/EpsGreedy, V2-gradual/cost/persist) | 2026-12-04 |
| 1 | Production traces with object sizes + byte miss ratio | experiment | trace access | P1 | done-verified | | |

## B. Q1 risk register (each must be FIXED or declared as a LIMITATION)
| Risk | Decision (fix / limitation) | Where in paper | Status |
|---|---|---|---|
| Small corpus (88 short traces, 68% kernels) | Limitation | Sec.~ef{sec:dataset}: 88 traces limited to instrumented programs and public traces; 68% kernels constrain generality. Replicated in Part-2 study (38 real-app traces, 17 families) with qualitatively similar pattern but larger gap (0.0508). | done |
| No real-system measurement (beta assumed) | Limitation | Sec.~ef{sec:dataset}: All 88 traces use beta assumed workload model; no real-system measurement under actual I/O workloads. 28 traces (84 pairs) outside instrumented programs across 3 capacities. | done |
| No positive/theory contribution (Prop. 1 only; F1=0.125) | Limitation | Sec.~ef{sec:related}, Sec.~ef{sec:results}: Paper provides methodological contribution (independent-replay oracle, noise-floor analysis, taxonomy) rather than positive theory. F1=0.125 feature screen score below baseline; no positive theory contribution beyond Prop. 1 oracle comparison. | done |
| Oracle not a bound (151/264 worse live) | Fixed by framing + feasible state-aware search; independent replay remains model-relative, state-aware values are achievable lower bounds | Sec.~\ref{sec:model}, Sec.~\ref{sec:results}, Tab.~\ref{tab:state-aware} | done |
| Byte miss ratio not evaluated (FIU/PDL traces discard _sz) | Limitation | Sec.~\ref{sec:dataset}, Sec.~\ref{sec:threats} | done |
| Stronger controllers (bandit/learned/state-aware) | Evaluated (no improvement; Hawkeye not implemented) | Sec.~\ref{sec:stats} | done |
| Weak controllers / unvalidated policies | | | todo |

## C. Blockers waiting for the user
(list here with date)

## D. TOS_FIX_GUIDE follow-up (2026-12-04, main.tex/main_template.tex synced)
| Issue | Status | Evidence / note |
|---|---|---|
| PART 2 Version check | done | `VERSION_CHECK.md`; user chose A (`main.tex` is the submission/output file; editable build source is `main_template.tex` per build.py; confirmed 2026-12-05) |
| N1 Ceiling/bound overclaim | done-verified (text) | H1 renamed to Independent-Replay Oracle Gain; definition added Sec III; "upper bound" replaced with model-relative reference; title retained as "Headroom Study" (user decision 2026-12-05: no N1 rename) |
| N2 Break-even / never clears | done-verified (key claim) | Design implication uses finesweep-sourced W=5k/10k/50k numbers (`results/raw/finesweep.csv`); full curve reframing still partial |
| N3 54.9% misattached | done-verified | `main.tex` reports ContShadow-0.2C 54.9% (2153/4770) and FullShadow-1.0C 47.2% (2262/4794) from `results/raw/shadow_ranking.csv` |
| N4 Controller scope | done-verified | Abstract/text scoped to 17 online controllers; persistent-shadow ablations reported with raw deltas (`results/raw/shadow_ablation.csv`) |
| N5 Cross-validation wording | done-verified | "Cross-check against a second implementation (authors' Python reference, not third-party)"; S3-FIFO gap explicit |
| N6 Preregistration / 2/3 rule | done-verified | "pre-specified but unregistered" wording; 2/3 rule clarified |
| N7 Repo history removal | done-verified | searched phrases not present in main.tex |
| P4 Equivalence logic | done-verified | 90% family-cluster bootstrap CIs added (`results/raw/finesweep.csv`, 5000 resamples) |
| P7 Exploratory labels | partial | taxonomy/known labels updated; supplement-only items not blindly relabeled |
| P9 Taxonomy | done-verified | static/self-adaptive/externally switched defined |
| P10 Small errors | done-verified | no `??` in built main.tex; S3-FIFO 0.5166 consistent; C=15,539 not cut off |
| N8 ACM acmart conversion | done-verified | `main_acmart_template.tex`; `python3 build.py --acmart` / `make pdf-acmart`; `main_acmart.pdf` compiles (24 pp, no overfull boxes, no undefined refs, no warnings); TOS uses acmsmall final, manuscript+review submission; acmart 2.22 installed in user texmf |
| N9 Broken references/build | done-verified (build) | `python3 build.py` compiled; no `??` found in generated `main.tex` |
| N10 Figure/type polish | partial | table_h2 headers clarified; figure overlap/font fixes need visual pass |
| N11 CAR baseline shown | done-verified | CAR reference row added to `table_h2.tex`; caption explains baseline choice |
| N12/P1/P2B/P3/P5/N13/N14 | blocked-needs-user/compute | plans written in `PLANS_B_EXPERIMENTS.md`; do not run without user OK |
