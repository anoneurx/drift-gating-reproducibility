# Research and Artifact Audit

**Manuscript:** *When Does Policy Switching Beat the Best Static Policy? A
Reproducible Headroom Study*  
**Audit date:** 2026-12-02  
**Audited revision:** `dev` at `7e4c682` (`Complete Phase 6 paired bootstrap
revision`)  
**Audit type:** Research-methods, results-consistency, software-validation, and
submission-readiness review  
**Changes made by this audit:** This report only. No paper source, code,
experiment output, PDF, or branch history was changed.

## Executive assessment

**Verdict: major revision; not ready to submit.**

The study has a useful and potentially publishable question: how much
headroom an offline switching schedule has over static replacement policies,
and how that idealized result changes when switching costs and live cache
state are considered. The repository has more validation and caveats than
many early-stage studies. The Phase 5 counterexample work, matched-pool
comparison, noise controls, and idealized policy-local-state comparison are
meaningful improvements.

The central concern is not that the results are unfavorable. It is that the
manuscript, current derived outputs, and submission PDF do not yet form one
consistent, verifiable artifact. The current source still includes an
outcome-defined “non-stationary” subgroup and presents the original
uncorrected 18.8% switching share in its abstract and conclusion. The
newer trace-only drift analysis is more cautious, but its committed summary
does not match the hashes of the checked-in configuration and input files.
The tests catch at least one such mismatch. In addition, the PDF is older
than the current manuscript source.

The scientifically safest current conclusion is narrower than the headline:
the independent-replay DP demonstrates a small model-relative hindsight
gain on these traces; that gain is substantially smaller than the gap to
Belady MIN, is sensitive to the null construction, and is not a demonstrated
material online benefit. The full 21-policy interpretation is conditional on
the current implementations, since most have not been independently
validated. The evidence does not establish that trace-only drift generally
identifies workloads where practical policy switching is beneficial.

## What was inspected and tested

Inspected the canonical manuscript source and generated outputs, Phase 6
Results fragment/config/script/summary/tests, the study configuration,
reproducibility guide, roadmap, Makefile, generated tables, and external
validation output. Reviewed current branch and worktree state. Did not
independently verify every bibliography entry against its publisher or
conference record, and did not verify any specific journal's submission
policy.

Commands run:

- `make test` — passed its listed C++ and Python test targets.
- `python3 tests/verify_tables.py` — 13 checks passed.
- `python3 tests/external_validation/run_cross_validation.py` — ran the
  independent Python-reference comparisons; its 7-policy comparison agrees
  with the reported discrepancy pattern.
- `python3 -m unittest tests.test_independent_drift -v` — **36 passed, 1
  failed**. Failure: `test_config_hash_matches_summary`.
- `python3 tests/test_noise_floor.py` — 6 passed.
- `git diff --check` — passed.
- Source/PDF metadata and text checks — the PDF is 11 pages and predates the
  current manuscript source.

Important test coverage detail: `make test` does not invoke
`tests/test_independent_drift.py`. Its passing result therefore does not
override the focused Phase 6 failure.

## Findings

Severity meanings: **Critical** means the result or artifact cannot be
trusted for submission until addressed; **High** means a central claim or
validity limitation needs resolution or a substantial rewrite; **Medium**
means important reproducibility, interpretation, or submission work remains;
**Low** means a localized consistency issue.

### A1 — Critical: Phase 6 summary provenance does not match checked-in inputs

**Evidence:** `results/reproduced_statistics/independent_drift_summary.json`
records a Windows config path and a config SHA-256 of
`3a0b513f7e4554cd590a200da40fa4f434bcaa1882e4964c62ba61ff72d479fb`.
The checked-in `configs/independent_drift_metrics.json` hashes to
`42638c847edccaf2af2d6c9794ee379478382f9d51c59c808d167d629ab64b79`.
The focused test `test_config_hash_matches_summary` fails on this mismatch.
The summary also records Windows absolute paths and SHA-256 values for the
manifest, policy-pool static/oracle CSVs, and noise-floor CSV that do not
match the corresponding current checked-in data.

**Impact:** The summary does not establish that its published statistics came
from the inputs currently in the repository. This prevents a clean
independent reproduction and weakens confidence in the Phase 6 table,
figure, and manuscript claims. The current test failure is a real audit
failure, not a cosmetic warning.

**Required action:** Regenerate Phase 6 outputs from the exact committed
config and committed inputs on a clean `dev` checkout. Store portable
repository-relative input paths, hashes that match the actual inputs, and
the resulting output hashes. Run the focused Phase 6 tests after generation.
Do not treat the current Phase 6 outputs as provenance-verified until this
passes.

### A2 — Critical: submission PDF is stale relative to manuscript source

**Evidence:** `drift_gating_latex_source/main_template.tex` and
`main.tex` have timestamps around 22:07 on the audit date; the compiled
`drift_gating_latex_source/main.pdf` and the named local PDF have timestamps
around 10:40. The current source includes `\input{phase6_results}`, but
searching extracted text from the PDF finds no Phase 6 passage. Both PDF
copies have the same SHA-256, so the named local copy is also stale.

**Impact:** The PDF currently available for circulation does not contain
the latest source revision or Phase 6 discussion. A reviewer could receive
a different paper from the one represented by the checked-in TeX files.

**Required action:** Once text and result provenance are finalized, rebuild
the manuscript and supplement, inspect the generated PDF text and metadata,
and verify the named local PDF is byte-identical to the intended final build.
Keep that named PDF out of Git unless the authors explicitly change their
prior instruction.

### A3 — High: the outcome-defined subgroup remains in the main analysis

**Evidence:** `drift_gating_latex_source/main_template.tex:167` and `:227`
still define/report “non-stationary” traces using `g(0)>0.001` and give
the corresponding 37-trace/68-pair result. The newer trace-only analysis is
included separately at `:277` through `phase6_results.tex`.

**Impact:** The manuscript simultaneously presents an outcome-defined
subgroup and a trace-only drift analysis. Defining the subgroup using the
same gain later summarized within it is circular and creates a selection
bias. Adding a trace-only analysis elsewhere does not remove this defect
from the old H1 result or dataset-method text.

**Required action:** Remove the `g(0)>0.001` subgroup from inferential
claims, or label it explicitly as a post hoc descriptive subset and do not
use it as evidence that non-stationarity predicts gain. Recompute affected
text/tables from the frozen trace-only labels if they are intended to remain.

### A4 — High: the headline 18.8% within-trace share is still uncorrected

**Evidence:** The abstract (`main_template.tex:64`), discussion
(`:361`), and conclusion (`:372`) continue to state that 18.8% of the
global-best-static-to-oracle gap is within-trace switching. The discussion
and conclusion also explicitly say it is not noise-corrected and leave a
TODO. Phase 6 reports a paired correction to switching gain by drift group,
but states that selection headroom is not identifiable from available
control outputs. It does not provide a complete corrected decomposition
of the 69.4% / 11.8% / 18.8% headline split.

**Impact:** The abstract calls the 18.8% share part of the central finding
before qualifying it much later. A reader can reasonably interpret it as
an observed switching contribution, despite the acknowledged selection
noise and unresolved control-based decomposition.

**Required action:** Either collect per-policy losses on the controls and
recompute the full decomposition, or remove the percentage from the
abstract/conclusion and state clearly that the split is exploratory and
uncorrected. Do not present the Phase 6 subgroup correction as if it
corrected the overall split.

### A5 — High: 21-policy oracle conclusions are implementation-conditional

**Evidence:** The validation section reports independent Python
cross-checks for only 7 of 21 policies. The remaining 14, including four
“-style” approximations, are still part of the 21-policy pool. The known
S3-FIFO discrepancy reaches 4.6% relative at `synth_zipf`, C=10, and
463 misses at `bfs_s101`, C=11. The paper attributes this to a one-slot
middle-queue rule, but the requested step-by-step trace-diff evidence and
libCacheSim validation are not present. The roadmap still lists external
validation as pending.

**Impact:** The all21 best-static policy, per-pair minima, and DP ceiling
depend on the implementations in that pool. Errors in unvalidated policies
could change the oracle and ranking. The current results support claims
about this implementation pool, not necessarily canonical implementations
of all named algorithms.

**Required action:** Complete matched external validation, investigate the
S3-FIFO discrepancy with an event-level trace diff, and either fix/document
it with evidence. Until then, keep all21 claims explicitly implementation-
and-pool-conditional, and move unvalidated approximations out of headline
claims or label them unmistakably.

### A6 — High: trace-corpus breadth limits external validity

**Evidence:** `table_sources.tex` reports 88 traces from 30 families, of
which 60 are instrumented-program traces across 15 kernels (68.2% of the
traces, around 0.30M references each). The manuscript states that these
provide only 2–5 windows at the larger window settings. Public PDL inputs
are 1.00M-reference prefixes; the long-trace expansion to at least 40
windows at W=50,000 is still on the roadmap.

**Impact:** Many trace files do not equal independent workload families:
the four seeds per instrumented kernel are clustered. The result is a
diverse simulator corpus, but not broad production-trace evidence. Family
weighting helps prevent counting seeds as independent, but it does not
replace missing production systems or long-running windows.

**Required action:** Complete the production-trace extension if the intended
claim is general cache-workload behavior. Otherwise narrow the abstract,
title framing, and conclusion to the observed trace corpus and explicitly
state the short-window and family-coverage limitations.

### A7 — High: switching-cost calibration is a proxy, not a measured physical cost

**Evidence:** Phase 2 estimates a positive post-boundary miss divergence
per switch from the zero-cost live schedule and uses that estimate in the
calibrated oracle. The reproducibility guide correctly says this is an
observational proxy, not an isolated causal measurement of metadata
migration cost.

**Impact:** This quantity combines policy choice, trace regime, schedule,
cache-state divergence, and transition behavior. It is not a direct
physical switch penalty and may be conditional on the zero-cost schedule.
Calling it “empirical transition cost” without the nearby caveat could
overstate what the experiment identifies.

**Required action:** Keep the caveat adjacent to every headline use. Refer
to the estimate as an observational post-switch divergence proxy. Do not
describe it as an actual per-switch cost or causal migration effect unless
an experiment isolates that effect.

### A8 — Medium: shadow evaluation does not yet measure regret or predictive value

**Evidence:** The failure analysis reports top-1 agreement/misranking for
ContShadow-0.2C and FullShadow-1.0C, but the requested Phase 7 regret
analysis and matched baselines (random, always-S3-FIFO, always-CAR,
previous-window winner) remain in the roadmap. The present results do
not establish a held-out next-window prediction protocol.

**Impact:** Top-1 disagreement treats a tiny miss difference and a large
miss difference equally. It does not quantify the cost of the ranking
error. Same-window ranking is fidelity/hindsight, not a prospective
controller result. The statement that the controller loses “because
mis-timed switches discard resident/ghost state” is causal and is not
established by top-1 accuracy alone.

**Required action:** Report per-window regret with matched baselines, and
clearly separate same-window fidelity from next-window prediction without
future leakage. Reword causal failure explanations as hypotheses unless
supported by a controlled intervention.

### A9 — Medium: statistical reporting remains incomplete for the requested claims

**Evidence:** The current manuscript reports two-sided Wilcoxon signed-rank
tests with Holm correction (`main_template.tex:289`). The roadmap still
lists one-sided H2 tests, raw p-values for all tests, family medians,
a family-level forest plot, and leave-one-family-out sensitivity as
pending.

**Impact:** The current analysis can support the reported two-sided
comparisons, but does not yet provide the complete prerequested statistical
record or the requested family-level sensitivity picture. “No significant
difference” must not be interpreted as equivalence; the paper currently
states this caveat, which is good.

**Required action:** Add and preserve the requested raw and adjusted
statistics, family-level summaries, and sensitivity analysis. Keep the
two-sided results and state the one-sided alternative before testing.
Do not select the test direction after looking at results.

### A10 — Medium: the abstract and contribution framing remain unfinished

**Evidence:** The current abstract is approximately 453 words and contains
many detailed numeric results, validation gaps, controller outcomes, and
ranking statistics. The introduction has five contribution bullets.
The requested final rewrite to approximately 200 words and four
contributions is still deferred in the roadmap.

**Impact:** The abstract is difficult to follow and gives equal prominence
to exploratory/controller details and the main research question. It
also presents the uncorrected 18.8% split as a central result.

**Required action:** Rewrite only after results are frozen. Lead with the
research question, method, strongest supported findings, and implication.
Use only a small number of essential numbers, qualify the hindsight
selection component, and align contributions with completed, validated
work.

### A11 — Medium: no single command reproduces the full final artifact

**Evidence:** The guide documents multiple commands for primary
experiments, analysis, tables, tests, and documents. The Makefile has no
single `reproduce` target. `REPRODUCIBILITY.md` says there are 22 raw CSV
files, but the current `results/raw/` directory contains 25. It describes
`tests/verify_tables.py` as 10 checks, while the current direct run passes
13. It also names a stale “Revision Branch”
`research-validation-revision`.

**Impact:** A new collaborator cannot rely on the guide’s inventory or
branch metadata, and the complete path from source data to submission
documents is not one reproducible operation.

**Required action:** Update the inventory and branch-independent artifact
instructions. Provide one documented end-to-end target that checks
prerequisites and regenerates analyses, tables, figures, manuscript, and
supplement without overwriting raw evidence. If a truly full rebuild is
too expensive, document separate fast validation and complete reproduction
commands.

### A12 — Medium: journal blinding and author-identifying materials are unresolved

**Evidence:** The manuscript includes authors, affiliation, corresponding
author email, and a public repository link. The target journal and its
double-blind policy have not been established in the inspected materials.

**Impact:** The current document may violate the target venue's review
policy even if the research is otherwise acceptable.

**Required action:** Confirm the target journal and policy. Prepare a
blinded manuscript and separate title page/artifact link if required.
Do not assume the current named PDF is suitable for anonymous review.

### A13 — Low: PDL median WSS differs by one page between prose and table

**Evidence:** `main_template.tex:157` says median PDL WSS is 171,823;
`table_sources.tex` reports 171,824.

**Impact:** Small, but it undermines trust in hand-maintained numeric
consistency and may indicate that the prose was not regenerated from the
manifest.

**Required action:** Recompute from the source manifest/table generator and
use the generated value consistently.

### A14 — Medium: manuscript still foregrounds a stress-cost result

**Evidence:** Results introduces calibrated proxy costs and the desired
primary beta set, but the next H1 paragraph and abstract prominently lead
with beta=1/full-refill counts and results. The roadmap states that beta=1
should be a stress test rather than the headline.

**Impact:** The manuscript's narrative still gives the arbitrary full-refill
stress case more emphasis than the calibrated proxy and primary
`{0, 0.02, 0.05, 0.10, 0.25}` range.

**Required action:** Reorganize the headline Results and abstract after
the calibrated numbers are finalized. Keep beta=1 in sensitivity/stress
reporting and do not imply its result characterizes realistic costs.

## Strengths and work worth preserving

- The DP is described as a standard offline tracking benchmark, not a new
  algorithmic contribution.
- The corrected C=2 example uses continuous full-trace per-policy warm
  state and is asserted by a test (6 independent-replay misses versus 5
  state-carrying misses).
- C=6 examples demonstrate that independent replay is not a universal
  upper bound for state-carrying execution; this limitation is stated.
- The paper distinguishes per-pair best static from global best static.
- The three pool comparison reduces the unfairness of comparing a
  21-policy oracle with six-policy controllers.
- Noise controls are separated by null construction, and the paper notes
  that shuffles preserve block structure.
- The idealized policy-local-state experiment is correctly labeled as a
  counterfactual, not a shared-resident-set implementation.
- The authors explicitly avoid treating non-significance as equivalence
  and disclose unvalidated policies and trace-corpus limitations.
- Current table checks and the repository's listed test suite pass; the
  Phase 6 focused suite exposes a provenance problem that should be fixed,
  not hidden.

## Recommended resolution order

1. **Repair Phase 6 provenance first:** regenerate from committed inputs,
   make the summary portable, and require the config/input-hash tests in
   the standard test target.
2. **Reconcile the manuscript:** remove the gain-defined subgroup, fix or
   remove the uncorrected 18.8% headline split, and carry the Phase 6
   conclusion into abstract, Results, discussion, and conclusion.
3. **Regenerate the current PDF and supplement** only after source/result
   reconciliation; verify extracted text and hashes.
4. **Finish Phase 7 and 8** before using shadow misranking or controller
   inference as major contribution claims.
5. **Resolve external validation and trace scope** or narrow all claims to
   the current code and corpus.
6. **Rewrite the abstract/contributions, audit references, and confirm
   journal blinding policy.**
7. Run a full end-to-end reproduction and create the requested
   number-to-source consistency report before submission.

## Supervisor-style conclusion

The study has a defensible negative-result direction, but the current
headline is stronger than the verified evidence. The best-supported
statement is that this implementation's offline independent-replay oracle
has small switching headroom on the evaluated traces; the gain is sensitive
to control construction, does not demonstrate a broad trace-only drift
effect, and is not validated across the full 21-policy pool. Live
state-carrying results and idealized policy-local-state results answer
different models and must not be conflated.

**Research integrity:** promising and mostly candid, but the current
source/output provenance mismatch and stale PDF are submission blockers.
**Scientific hypothesis:** material switching benefit is not established;
the broad drift-targeting interpretation is unsupported by the current
Phase 6 evidence.  
**Submission readiness:** not ready; major results reconciliation,
validation, and editorial work remain.
