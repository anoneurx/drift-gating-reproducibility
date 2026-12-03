# Agent 3 — Statistics, Shadow Regret, and Manuscript (v3)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.** It overrides this
> file on git policy, evidence, and definition-of-done.
> **Git:** commit and push to `origin/dev` only. Never `main`. Feature work on
> `agent3/statistics-manuscript`; you are **last in the analysis wave** and the
> only agent allowed to edit the canonical manuscript.

## Mission

Turn validated numbers into a defensible, submission-ready manuscript. You are
the critical path. The paper currently contains literal `TODO:` text, a stale
PDF, a 405-word abstract against a 200-word limit, and a headline claim
(18.8%) that the paper itself says is uncorrected. Fixing that is your job.

## Current state (2026-12-03)

- `dev` = `58b8b47`. Only **Task 1 (shadow regret)** is complete and it is
  uncommitted in `/home/kashie/Sem 5/research-agent3`.
- The earlier fidelity CI `[0.5061, 0.6265]` was **withdrawn** as an estimand
  mismatch. Report fidelity descriptively; do not reintroduce that interval.
- Audit findings still open: **A3** (`g(0)>0.001` outcome-defined subgroup at
  `main_template.tex:167,227`), **A4** (uncorrected 18.8%), **A8** (regret),
  **A9** (raw p-values, one-sided test, forest plot, LOFO), **A10** (abstract),
  **A13** (PDL WSS 171,823 vs 171,824), **A14** (β=1 dominates).
- Supervisor findings: **C1** TODOs, **C3** abstract ~405 words / wrong class,
  **C5** 18.8% leads, **M1** hindsight framing, **M2** effect size buried,
  **M5** no power analysis, **M6** Part 2 not integrated.

## Dependency gates (hard)

Do not begin T3–T6 until **all** are on `origin/dev` and reviewed by Agent 4:
1. Agent 2's S3-FIFO fix + regenerated `results/raw/*.csv`.
2. Agent 1's post-fix Phase 6 provenance (37/37).
3. Agent 6's escaping fix + a PDF that contains Phase 6.
4. Agent 5's completed `reports/reference_verification.csv`.
5. Agent 7's resolved TOS policy (blinding, page limit, template).

If a gate is blocked, do the non-dependent analysis (T1, T2) and stop. Do not
invent values.

## Revised tasks (in order)

### T1 — Freeze Phase 7 shadow regret (already done; verify + commit)
- Keep same-window fidelity descriptive, with no inferential CI over nested
  windows/traces. Keep per-window regret and matched baselines.
- Ensure CSV/config/JSON/figure/Results agree and the 5 focused tests pass.
- Commit this as its own change.

### T2 — Phase 8 complete statistics
1. Preserve **raw** p-values for every test.
2. Add the **pre-registered one-sided** Wilcoxon for H2; fix the alternative
   before running; keep two-sided as supplementary.
3. Apply Holm across the stated family; state the family size and why.
4. Add family medians, a family-level forest plot, and leave-one-family-out
   sensitivity.
5. **Add a power / minimum-detectable-effect paragraph** for the negative
   result at n=30 families (M5). State what effect the study could have
   detected. Without this, "no significant improvement" is uninterpretable.
6. Keep "non-significance ≠ equivalence" next to every null claim.

**Acceptance:** raw and adjusted values reproducible; tests for direction,
family unit, raw retention, multiplicity; forest plot and LOFO regenerate from
scripts; power statement present and quantified.

### T3 — Reconcile the manuscript (the core fix)
1. **Remove every `TODO:`** from Discussion and Conclusion. If the control
   correction cannot be completed, **remove the 18.8% decomposition** from the
   abstract, discussion, and conclusion and label any retained split as
   exploratory/uncorrected. Do not substitute the Phase-6 switching-only
   correction for a corrected total.
2. **Remove or relabel** the `g(0)>0.001` outcome-defined subgroup. If kept for
   transparency, mark it post hoc and keep it out of inferential claims.
3. **Fix the framing of 69.4%:** state explicitly that per-trace selection is
   a hindsight oracle component that no evaluated online controller captures.
4. **Foreground the effect size:** the entire global-best-static → oracle gap
   is 0.0089, below the paper's own 0.02 materiality threshold before switching
   cost. Lead with "even the zero-cost oracle barely moves."
5. **Integrate Part 2** (38 real-app traces, 17 families, gap 0.0508,
   76.2/12.4/11.4 split) as a second study, or explicitly scope it out with a
   sentence explaining why. Do not ignore it.
6. Reorganize Results so the calibrated proxy and β ∈ {0, .02, .05, .10, .25}
   lead; β=1 is a stress test.
7. Fix PDL WSS prose to the generated value; regenerate, do not hand-edit.

**Acceptance:** no TODO strings; abstract/discussion/conclusion agree; every
included number has a source row/script; the 18.8% is gone or explicitly
uncorrected.

### T4 — Abstract, contributions, TOS format
1. Rewrite the abstract to **≤200 words** (TOS limit). Question, method,
   strongest validated finding, implication. Few numbers. Do not lead with the
   uncorrected split.
2. Reduce contributions to **four** accurate items tied to completed work.
3. Apply Agent 7's confirmed TOS format (`acmart`, `\acmJournal{TOS}`) and
   blinding decision. If blinding is unresolved, do not guess; mark BLOCKED and
   document.
4. Replace the `[REF-TODO; UNVERIFIED …]` placeholder with a verified entry or
   remove the claim.

**Acceptance:** measured word count ≤200; four contributions; TOS class
compiles; no unverified placeholder; blinding matches confirmed policy.

### T5 — Rebuild and number-to-source audit
1. Rebuild manuscript, supplement, DOCX, and (if required) anonymous package
   from final sources via Agent 6's toolchain.
2. Verify extracted PDF text contains the Phase 6 body, no `TODO`, no
   `[REF-TODO]`, and matches the source revision.
3. Produce `reports/number_source_consistency.csv` for every numeric claim in
   abstract, intro, conclusion, and each table/figure: value, source CSV,
   row/filter, calculation.
4. Update `REVIEW_Q1_AUDIT.md`, `RESEARCH_ROADMAP.md`, and
   `reports/submission_readiness.md` to the **final dev SHA** — remove stale
   "READY" claims.

**Acceptance:** PDF corresponds to source; all numbers reconcile; readiness
docs describe the current commit, not an earlier state.

## Removed / deprecated tasks

- Do **not** reintroduce the withdrawn `[0.5061, 0.6265]` interval.
- Do **not** keep the 18.8% in the abstract "for now."
- Do **not** present per-trace selection as achievable.
- Do **not** hand-edit generated LaTeX numbers.
- Do **not** ship the β=1 stress case as the headline.

## Allowed edits

`configs/shadow_regret.json`, `reproduction/pathA_study/analyze_shadow_regret.py`,
`tests/test_shadow_regret.py`, `results/reproduced_statistics/shadow_regret*`,
`drift_gating_latex_source/phase7_results.tex`,
`drift_gating_latex_source/figs/fig_shadow_regret.pdf`,
`reproduction/pathA_study/reproduce_statistics.py`,
`tests/test_reproduce_statistics.py`, `results/reproduced_statistics/*`,
`drift_gating_latex_source/*.tex`, `supplement/supplement.tex`, `build.py`,
`main.pdf`, `main.docx`, `supplement/supplement.pdf`,
`reports/number_source_consistency.csv`, `reports/submission_readiness.md`,
`REVIEW_Q1_AUDIT.md`, `RESEARCH_ROADMAP.md`,
`tests/expected/baseline_numbers.csv`, `agent_results/AGENT_3_RESULTS.md`.

Do not edit `Makefile`, Phase-6 deliverables, simulator code, or raw traces.

## Gate before push

`make test`, `make verify`, prose/word-count check (≤200), TODO grep returns
nothing, PDF text check, `git diff --check`.

## Report

Task-by-task PASS/FAIL/BLOCKED; exact commands; abstract word count; the
18.8% decision; power-analysis result; Part-2 decision; rebuilt artifact
hashes; number-source audit status; pushed `origin/dev` SHA. State `main` was
not touched.
