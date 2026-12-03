> **SUPERSEDED (2026-12-03).** Use `AGENT_3_PROMPT_UPDATED.md` (v3) and
> `AGENT_SKILLS_AND_RULES.md`. Kept for provenance only.

# Agent 3 — Statistical Analysis, Shadow Regret, and Final Manuscript

## Mission

Complete the remaining inferential and shadow-evaluation work, then reconcile
the manuscript and submission artifacts with validated results. This is the
only workstream permitted to edit canonical manuscript sources. Do not begin
final paper integration until its analysis outputs have passed their own
tests and the Phase 6 provenance deliverable has been corrected.

## Worktree and branch

Work only in:

`/home/kashie/Sem 5/research-agent3`

Branch: `agent3/statistics-manuscript` (branched from **post-Wave-1 integrated `dev`**, after Agent 1, Agent 2's S3-FIFO fix + raw refresh + Agent 1's post-fix Phase 6 provenance refresh, Agent 5, Agent 6, and Agent 7 pass Agent 4 Gate A review).

## Mandatory branch and isolation rules

- Never checkout, modify, merge into, or push to `main`.
- Do not push. Do not commit unless the project owner explicitly authorizes it.
- Verify working directory, branch, HEAD, and `git status --short` before work. Preserve pre-existing changes; never reset/clean/revert unrelated files.
- Do not edit Phase 6 analysis/config/output files, simulator code (`src/pathA_sim.cpp`), Phase 9 trace-conversion files, or other agents' `agent_results/` reports.
- Do not claim full validation or publication readiness while any critical audit finding remains blocked.

## Audit findings assigned

- **A3:** the outcome-defined `g(0)>0.001` subgroup remains in Methods/Results (`main_template.tex:167, 227`).
- **A4:** the 18.8% within-trace split is still prominently reported despite lacking full noise correction.
- **A8:** shadow analysis reports top-1 misranking rather than per-window regret and predictive performance with matched baselines (and must use matching estimands with 30-family cluster bootstrap CIs).
- **A9:** requested raw p-values, one-sided H2 tests, family medians/forest plot, and family sensitivity are incomplete.
- **A10:** abstract is approximately 453 words and contribution framing is unfinished.
- **A12:** journal blinding/formatting requirements (ACM TOS via Agent 7) must be applied cleanly once confirmed.
- **A13:** PDL median WSS differs between prose (`171,823` at `main_template.tex:157`) and generated table (`171,824` at `table_sources.tex:8`).
- **A14:** β=1/full-refill stress results still dominate parts of the narrative despite the calibrated-cost headline plan.
- **A2 & Stale Readiness Docs:** final PDF, DOCX, supplement, `REVIEW_Q1_AUDIT.md`, `RESEARCH_ROADMAP.md`, and `reports/submission_readiness.md` must all be rebuilt/updated against the final integrated `dev` state.

## Dependency gates

1. **Wave 1 Gate (hard blocker):** Do not finalize Tasks 2–5 until Agent 2's S3-FIFO fix + post-fix `results/raw/*.csv`, Agent 1's post-fix Phase 6 provenance (`37/37` tests passing), Agent 6's TeX-escaping PDF fix, Agent 5's `reports/reference_verification.csv`, and Agent 7's `reports/acm_tos_submission_policy.md` are reviewed by Agent 4 and integrated onto `dev`.
2. **Analysis gate:** Run and validate Phase 7 and Phase 8 calculations (including updating any S3-FIFO baseline expectations in `tests/expected/baseline_numbers.csv` if Agent 2's fix shifted S3-FIFO numbers, with explicit before/after delta tracking) before editing claims that depend on them.
3. **Manuscript gate:** Only after those inputs are accepted, update canonical manuscript source, tables/figures, supplement, DOCX/PDF, and readiness reports.
4. If a dependency or TOS portal detail remains blocked/unresolved, stop that dependent integration, document the exact blocker in `reports/submission_readiness.md` and `agent_results/AGENT_3_RESULTS.md`, and do not invent values.

## Small-task order and strict acceptance loop

Complete each task and pass its stated criteria before proceeding to the
next. Do not skip a failed check because a later task is more convenient.

### Task 1 — Phase 7 shadow regret and baselines

1. Inspect only the existing shadow outputs and identify exactly what scores,
   policies, windows, timestamps, and decision information were recorded.
2. If available data support it, calculate:
   - same-window fidelity (explicitly labeled hindsight/fidelity, not
     prediction);
   - next-window prediction using only information available through
     window `t-1`;
   - regret per window = chosen-policy miss ratio minus the best policy's
     miss ratio on that scored window.
3. Add matched baselines where inputs support them: fixed-seed random choice
   with documented repetitions, always-S3-FIFO, always-CAR, and previous-
   window winner.
4. Report regret distributions, family-level summaries, **family-clustered CIs**
   (explicitly declaring descriptive vs. inferential targets, keeping each point
   estimate paired strictly with its matching-estimand CI — never pairing a
   pooled-window estimate with a trace-level CI — resampling the 30 family IDs
   as clusters with deterministic seed/replicates so all nested traces/windows
   move together), sample coverage, and top-1 agreement only alongside regret.
   Explicitly phrase non-significant controller tests as *"no statistically
   significant improvement detected"* — never as equivalence or proof that
   improvement is impossible.
5. If data lack policy-level losses or decision-time information, stop the
   affected protocol. Do not infer scores or claim predictive validity.
6. Add a frozen config, analysis script, raw output, summary, figure/Results
   fragment, and focused hand-computable multi-family fixture tests (asserting
   exact calculations and failing on estimand mismatch, not CI-width checks).

**Task 1 passes only if:** regret arithmetic is hand-tested, all methods use
the same eligible scored windows, the prediction protocol has no lookahead,
random results reproduce from the fixed seed, and CSV/summary/figure values
agree. If there is insufficient data, the honest outcome is “not
identifiable”; no fabricated baseline is allowed.

### Task 2 — Phase 8 complete statistical reporting

1. Inventory all hypothesis tests and preserve raw, unadjusted p-values.
2. Add the prerequested one-sided Wilcoxon signed-rank analysis for H2 with
   the alternative fixed before running; retain the two-sided results as
   supplementary reporting and apply Holm adjustment across the specified
   family of tests.
3. Add family medians, forest plot, and leave-one-family-out sensitivity.
4. Regenerate/check the trigger-kind count, PDL WSS, and window-size claims
   directly from scripts/data. Do not hand-edit numeric values.
5. Add tests for test direction, family-level units, raw p-value retention,
   multiplicity correction, and output consistency.

**Task 2 passes only if:** the test family and alternative are explicit;
raw and adjusted values are reproducible; all table/figure numbers trace to
raw outputs; and the requested inconsistencies either resolve from generated
data or remain explicitly reported.

### Task 3 — Reconcile manuscript claims and structure

After Tasks 1–2 and dependency gates pass:

1. Remove the `g(0)>0.001` outcome-defined subgroup as inferential evidence.
   If retained for transparency, label it post hoc and separate it from
   trace-only drift grouping.
2. Remove the 18.8% decomposition from the abstract/conclusion unless a
   valid complete control correction exists. State clearly which component
   is uncorrected; do not substitute the Phase 6 switching-only correction
   for a corrected total split.
3. Integrate the validated Phase 6 trace-only result, Phase 7 regret, and
   Phase 8 statistics in all relevant places without duplicating or
   contradicting results.
4. Reorganize Results so β in `{0, 0.02, 0.05, 0.10, 0.25}` and the
   calibrated observational proxy lead; β=1 is a stress test. Keep the
   proxy caveat adjacent to each claim.
5. Correct the PDL WSS and other count discrepancies only from generated
   files. Remove stale TODOs after a verified fix; do not conceal unresolved
   issues.
6. Preserve implementation-conditional language for unvalidated policies.
   Do not imply the parallel-state counterfactual is a shared physical
   resident-set result.

**Task 3 passes only if:** abstract, Methods, Results, Discussion, Conclusion,
tables, and supplement tell the same story and every included numeric claim
has a traceable source row/script.

### Task 4 — Abstract, contributions, references, and blinding

1. Rewrite abstract to approximately 200 words: question, method, strongest
   validated findings, implication. Use few numbers; do not overstate
   hindsight or generality.
2. Reduce contributions to four accurate items tied to completed work.
3. Audit every reference's bibliographic metadata and DOI/stable URL using
   authoritative records. Do not invent references or mark unverified
   references as verified.
4. Confirm the target journal and its review/blinding policy from an
   authoritative source. If the target venue is unknown, stop the blinding
   decision and report the needed information; do not assume.
5. If double-blind submission is required, create a blinded submission
   source/package without altering the author-identified master improperly.

**Task 4 passes only if:** word count is measured, references have explicit
verification status, and the submission package conforms to the confirmed
venue policy or clearly records the unresolved venue dependency.

### Task 5 — Build and final consistency report

1. Build manuscript and supplement from the final source; regenerate tables
   and figures only from validated scripts/outputs.
2. Inspect compiler logs, citations, page count, extracted text, PDF metadata,
   and links/references. Confirm the intended source revision appears in the
   PDF.
3. Create a number-to-source consistency report (`reports/number_source_consistency.csv`)
   for every numeric claim in abstract, introduction, and conclusion, plus any
   corresponding table or figure. Include source CSV, row/filter, and calculation.
4. Update **all** readiness and status documents so none describe an earlier
   state: replace stale claims in `REVIEW_Q1_AUDIT.md`, update `RESEARCH_ROADMAP.md`
   statuses, and write `reports/submission_readiness.md` against the final
   integrated `dev` commit SHA and current `make test` / `make verify` /
   `unittest tests.test_independent_drift` / `run_cross_validation.py` outputs.
5. Verify named and canonical PDFs match when intended, refresh `artifact_anonymous/`
   if TOS requires blinding, and keep any local named submission PDF outside
   Git unless the owner explicitly changes that instruction.

**Task 5 passes only if:** builds succeed without unresolved errors; all
reported numbers reconcile; citations are resolved/clearly marked; and the
PDF corresponds to the final source.

## Mandatory fix-and-retest loop (apply to every small task)

For each task:

1. **Inspect** permitted inputs and record schemas, cohort, and provenance.
2. **Freeze** protocol, seed, thresholds, test direction, and exclusions
   before outcome analysis.
3. **Code** the smallest implementation and add a focused test before
   interpreting results.
4. **Build/run** the affected experiment and generator.
5. **Test/check** arithmetic, leakage, data coverage, family-level inference,
   output shape, and exact source-to-table consistency.
6. **Compare** the result with predeclared scientific/materiality
   requirements. If the implementation or check fails, find the cause,
   minimally fix it, and repeat steps 4–6. Do not start the next task until
   the current task's engineering checks pass.
7. If validated findings do not meet the scientific threshold or contradict
   the hypothesis, mark the claim unsupported/inconclusive and rewrite it
   honestly. Do not alter the design to force a pass.
8. If blocked by unavailable data, references, permissions, or venue policy,
   report the exact blocker and stop dependent integration. Never invent
   numbers, source details, or evidence.

## Allowed files

May read Phase 7/8 inputs and outputs, statistical scripts, canonical
manuscript, bibliography/build files, supplement, and related tests. May
create/edit only:

- `agent_results/AGENT_3_RESULTS.md` (create `agent_results/` if needed)
- `configs/shadow_regret.json`
- `reproduction/pathA_study/analyze_shadow_regret.py`
- `tests/test_shadow_regret.py`
- `results/raw/shadow_regret.csv`
- `results/reproduced_statistics/shadow_regret_summary.json`
- `drift_gating_latex_source/phase7_results.tex`
- `drift_gating_latex_source/figs/fig_shadow_regret.pdf`
- `reproduction/pathA_study/reproduce_statistics.py`
- `tests/test_reproduce_statistics.py`
- `results/reproduced_statistics/` files directly generated by that script
- `drift_gating_latex_source/` Phase 8-generated tables and figures only
- `drift_gating_latex_source/main_template.tex`
- `drift_gating_latex_source/main.tex`
- `drift_gating_latex_source/build.py`
- `supplement/supplement.tex`
- `drift_gating_latex_source/main.pdf`
- `drift_gating_latex_source/main.docx`
- `supplement/supplement.pdf`
- `reports/number_source_consistency.csv`
- `reports/reference_verification.csv` (read-only input from Agent 5; flag any gaps)
- `reports/submission_readiness.md`
- `REVIEW_Q1_AUDIT.md` (update from stale Nov-29 state to final integrated state)
- `RESEARCH_ROADMAP.md` (update Phases 7–11 status accurately)
- `tests/expected/baseline_numbers.csv` (only if updated post-S3-FIFO numbers are approved/verified against regenerated `results/raw/`)

Do not edit `Makefile`, Phase 6 deliverables, simulator code, corpus/raw
trace files, the named root submission PDF, or unrelated files. Do not update
generated LaTeX numbers by hand. If a necessary file is outside this list,
stop and request approval.

## Final report required

Report task-by-task status; files changed; exact reproduction/build/test
commands; all failed/retried checks; results and confidence intervals;
claims weakened or contradicted; data limitations; reference and venue
verification status; number-source audit status; and supervisor verdict.
Distinguish “valid analysis” from “hypothesis supported.” State explicitly
that `main` was not touched and nothing was pushed.

Write this report to the shared repository-relative folder:
`agent_results/AGENT_3_RESULTS.md`. This is a distinct file reserved for
Agent 3; do not overwrite or edit the Agent 1 or Agent 2 reports. Include
commit SHA(s) for the code, data, and manuscript being reported so Agent 4
can review the report against the exact candidate revision.
