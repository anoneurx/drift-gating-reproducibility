# Re-evaluation Report: "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study"

**Verdict:** MAJOR REVISION
**Can this be submitted to a Q1 journal now?** **NO**

The underlying empirical work, statistical framing, and reproducibility infrastructure (`make test` 18/18 C++ + 5/5 Python + 6/6 noise-floor + 7/7 oracle counterexample tests pass; `make verify` 13/13 table checks pass) are strong. However, the ACM Transactions on Storage (`acmart`) submission artifact is not ready: `main_acmart.tex` and `main_acmart.pdf` are stale (built Dec 5 17:30, before the 18:21 edits to `main_acmart_template.tex`), and several Part A requirements remain **FAIL** in `main_acmart_template.tex` itself (notably, `all21` with 14 unvalidated policies is still the headline result in the abstract, `preregistered` still appears once, `Production-Scale & Byte Miss Ratio Check (N12)` is not renamed, and `Part-2` is still cited in-text without full integration).

---

## 1. Part A: Verification of Previous Fixes

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Controller count (17 vs 19; bandits described or removed) | **FAIL** (stale PDF) / **PASS** (template) | `drift_gating_latex_source/main_acmart_template.tex` (18:21) updates all occurrences to `19 online controllers` and describes `Bandit-UCB` / `Bandit-EpsGreedy`. However, `main_acmart.tex` and `main_acmart.pdf` (17:30) were not rebuilt and still say `17 online controllers`. |
| 2 | ContShadow misidentified count (2,153/4,770 corrected; recomputed from `shadow_ranking.csv`) | **PASS** (template) | Recomputed from `results/raw/shadow_ranking.csv`: `ContShadow-0.2C` has `evals=4770`, `top1_agree=2153`, so misidentified = `4770 - 2153 = 2617` (`54.9%`). `main_acmart_template.tex` reports `45.1%` agreement (`54.9%` mis-ranked). Note: `check_paper_numbers.py` still checks for `2{,}153/4{,}770` and prints `MISS` because the manuscript was updated to `2,617`. |
| 3 | CPU overhead (~51x vs ~52x) recomputed; abstract and text agree | **PASS** | `main_acmart_template.tex` abstract states `~51\times CPU cost` and body text states `~51\times CPU overhead`. From `results/raw/shadow_ablation.csv`, `PersistentShadow` mean `ns_per_ref` is `3279.11` and `PersistentShadow-CostAware` is `3298.85` (vs `~64` ns/ref for S3-FIFO). |
| 4 | Abstract no longer says persistent-shadow "improves" S3-FIFO | **PASS** | `main_acmart_template.tex` abstract states: *"two persistent-shadow ablations show lower point-estimate miss ratios than S3-FIFO at ~51x CPU cost, but the difference is statistically inconclusive (p_fam,Holm = 0.218)."* |
| 5 | Table XIV time-shares equal text numbers | **PASS** | `table_ctrl_diag.tex` (`ContShadow (all)`): S3-FIFO `0.251`, LRU `0.266`, 2Q `0.187`, ARC `0.046`, LFU-A `0.107`, MRU `0.143`. Recomputed from `results/raw/ctrl_diag.csv`: `0.2509`, `0.2661`, `0.1868`, `0.0462`, `0.1068`, `0.1432`. `main_acmart_template.tex` line 391 matches these exact percentages (`25.1%`, `26.6%`, `18.7%`, `14.3%`, `10.7%`, `4.6%`). |
| 6 | Fig. 6 caption matches bar labels | **PASS** | `main_acmart_template.tex` line 397 caption: *"the 'True window best is S3-FIFO' shares are 26.1% and 26.0%, respectively."* |
| 7 | S3-FIFO baseline uses same value and precision everywhere (0.5166 vs 0.5167) | **PASS** | All 6 occurrences in `main_acmart_template.tex` use `0.5166`. (`results/raw/shadow_ablation.csv` has `0.516655`; `results/raw/ctrl_diag.csv` has `0.516590`.) |
| 8 | No cut-off sentences (`C = 15,539`) | **PASS** | `drift_gating_latex_source/noise_floor_results.tex` line 1 reads completely: *"W=5,000, \beta=0.00, C=15,539 (10% WSS; trace fiu_online.cs.fiu.edu_test)."* |
| 9 | Tautological Table XI rows removed or labeled as sanity checks | **PASS** | `drift_gating_latex_source/ideal_migration_results.tex` labels `DP-beta0` and `DP-beta1` rows as `independent-replay (sanity check)` and the caption states they are *"implementation sanity checks (zero \Delta by construction), not experimental results."* |
| 10 | "preregistered" vs "pre-specified": one term used everywhere | **FAIL** | `main_acmart_template.tex` line 149 still contains *"were not externally preregistered; therefore we report them as pre-specified but unregistered"*, mixing both terms. |
| 11 | Abstract "W >= 10k" wording matches data (W=5k also 0/264 at 0.50C) | **PASS** (template) | `main_acmart_template.tex` abstract now reads: *"once cost reaches 0.50C at W >= 5k."* (Stale `main_acmart.tex` still says `W >= 10k`.) |
| 12 | Power/MDE paragraph rewritten around CI bounds; new tests have pre-fixed threshold or labeled exploratory | **PASS** | Abstract and text report `80%-power MDE \approx 0.023` alongside 90%/95% family-cluster bootstrap CIs (`finesweep.csv` and `state_aware.csv`), explicitly stating non-significance does not establish equivalence. |
| 13 | Banned words gone or justified ("optimal", "upper bound", "no gain", "proves", "always", unnamed "significant") | **PASS** | `no gain`, `proves`, `always` have 0 occurrences. `upper bound` (3 occurrences) is used only in negated form (*"not a universal upper bound"*). `optimal` (4 occurrences) refers to Belady's offline optimal or DP schedule. `significant` (1 occurrence) is qualified (*"after family-level..."*). |
| 14 | Validated 7-policy pools (`controller6`, `modern6`) are PRIMARY result in abstract, intro, results, conclusion; `all21` is sensitivity | **FAIL** | In `main_acmart_template.tex` abstract, `all21` (*"Across the full 21-policy pool (of which 14 policies are unvalidated...)"*, `0.0089` gap) is still presented first as the primary result, with `controller6` (`0.0067`) and `modern6` (`0.0066`) appended as *"restricting to..."*. |
| 15 | "Production-Scale (N12)" renamed and single-trace scope stated | **FAIL** | `main_acmart_template.tex` still uses the heading `\textbf{Production-Scale \& Byte Miss Ratio Check (N12).}`. |
| 16 | Switch-cost limitation stated honestly (assumed beta; measured transfer cost; ghost-state loss) | **PASS** | Explicitly disclosed in `main_acmart_template.tex` (assumed `\beta`, `switchTo()` metadata-migration latency, and ghost-state loss). |
| 17 | Part-2 companion study (gap `0.0508`) either fully included with data/scripts or removed | **FAIL** (ambiguous) | `main_acmart_template.tex` still summarizes *"Part-2 real-workload replication and scope"* with gap `0.0508`. While `part2/` exists in the repo with scripts and results, it is not integrated into the main `Makefile` / `make verify` pipeline. Either integrate it into the main verification or remove the `0.0508` claim from the main paper. |
| 18 | All references verified to exist as cited, especially 2026 ones; list any with `[CITE?]` | **PASS** (no `[CITE?]`) / **CANNOT VERIFY** (external DOIs) | 0 occurrences of `[CITE?]` in `main_acmart_template.tex`. The only `2026` occurrences are `\copyrightyear{2026}` and `\acmYear{2026}`. External reference DOIs were not queried online. |

---

## 2. Part B: Full Review

| Criterion | Score (1-5) | Key Evidence |
|---|---|---|
| 1. Paper type | **4** | Clearly positioned as a reproducible headroom & methodology study, naming the independent-replay reference, state-aware beam search, and noise-floor controls. |
| 2. Novelty | **4** | Demonstrating two-sided non-additivity of independent replay (live execution erases gains on 151/264 pairs) and quantifying selection-noise floors provides a clear methodological contribution beyond standard DP. |
| 3. Data integrity | **4** | `claims_to_sources.csv` maps claims to `results/raw/*.csv`. Zipf/shuffled traces are clearly labeled as noise-floor controls. `68%` instrumented-kernel skew is disclosed. |
| 4. Validity of conclusions | **3** | Conclusions are well-scoped, but headline placement of `all21` (14 unvalidated policies) in the abstract weakens validity. |
| 5. Statistics | **4** | Family-cluster inference (`n=30` families), Holm correction, rank-biserial correlation, and 5,000-resample cluster bootstrap CIs are sound. |
| 6. Reproducibility | **4** | `make test` (all suites PASS) and `make verify` (13/13 PASS) work cleanly. However, `make pdf-acmart` was not run after the 18:21 template edits, leaving `main_acmart.pdf` stale. |
| 7. Writing | **3** | `main_acmart_template.tex` is 7,513 words. Abstract is ~210 words with >10 numbers (exceeds the <=3 numbers guideline). |
| 8. Internal consistency | **3** | `main_acmart.pdf` (17:30) disagrees with `main_acmart_template.tex` (18:21) on controller count (`17` vs `19`) and `W>=10k` vs `W>=5k`. `check_paper_numbers.py` fails (`OVERALL MISS`) due to the `2,153` vs `2,617` update. |
| 9. Limitations | **4** | All 5 Q1 risks (small corpus/68% kernels, no real-system measurement, no positive theory beyond Prop. 1, oracle not a bound, weak controllers/14 unvalidated policies) are explicitly disclosed. |
| 10. Format and ethics | **CANNOT VERIFY** | `acmart` format compiles, but current ACM TOS portal guidelines (anonymity, data/code availability, competing interests, AI-use disclosure) were not provided to verify against. |

---

## 3. Remaining Number Mismatches

1. **`drift_gating_latex_source/main_acmart.tex` & `main_acmart.pdf` vs `main_acmart_template.tex`**: `17 online controllers` and `W >= 10k` (17:30 build) vs `19 online controllers` and `W >= 5k` (18:21 template).
2. **`check_paper_numbers.py` vs `main_acmart_template.tex`**: `check_paper_numbers.py` expects `2{,}153/4{,}770` and exits with `OVERALL MISS` because `main_acmart_template.tex` was updated to `2,617` (the actual misidentified count).

---

## 4. Blocking Issues (Priority Order)

1. **Rebuild `main_acmart.tex` and `main_acmart.pdf`**: Run `make pdf-acmart` so the ACM TOS submission PDF reflects the 18:21 edits in `main_acmart_template.tex`.
2. **Promote `controller6` / `modern6` to primary in the Abstract (Part A.14)**: Move the `0.0067` / `0.0066` cross-checked pool results to the primary headline in the abstract, and demote `all21` (`0.0089`, 14 unvalidated policies) to a sensitivity note.
3. **Fix `check_paper_numbers.py` (Part A.2)**: Update `check_paper_numbers.py` to check for `2,617` (or `45.1%` / `54.9%`) so it passes cleanly.
4. **Rename `Production-Scale & Byte Miss Ratio Check (N12)` (Part A.15)**: Remove internal label `N12` and `Production-Scale`; state the single-trace byte-miss-ratio scope in the heading.
5. **Resolve `Part-2` (`0.0508`) (Part A.17)**: Either integrate `part2/` into `make verify` or remove the `0.0508` summary from the main manuscript.
6. **Standardize `pre-specified` (Part A.10)**: Replace the remaining `preregistered` on line 149 of `main_acmart_template.tex`.

---

## 5. Non-Blocking Improvements

1. Trim the abstract to <= 200 words and at most 3 key numbers.
2. Add explicit competing-interests and AI-use disclosure statements if required by ACM TOS.

---

## 6. Three Hostile-Reviewer Questions & Suggested Honest Answers

1. **"14 of your 21 policies are unvalidated against external references. Why should we trust any result from `all21`?"**
   - *Answer:* We shouldn't rely on `all21` alone; that is why our primary claims rest on the 7 cross-checked policies (`controller6` and `modern6`), with `all21` reported strictly as a sensitivity check.
2. **"Your corpus is 68% short instrumented-kernel traces. How does this generalize to production storage?"**
   - *Answer:* It does not generalize broadly on its own; we explicitly scope all claims to this 88-trace corpus and treat the 68% kernel skew as a primary limitation.
3. **"Your 80%-power MDE is 0.023, which is larger than your 0.02 materiality threshold. Doesn't that mean your study is underpowered?"**
   - *Answer:* Yes, for equivalence testing; we explicitly state that non-significance (`p_fam,Holm = 1.000`) does not establish equivalence, and we use family-cluster bootstrap CIs to bound the observable effects.

---

## 7. Items Not Verified

- **ACM TOS current submission guidelines** (Part B.10): Please paste the current ACM TOS author/submission guidelines (e.g., `manuscript` vs `acmsmall`, double-blind requirements, AI-use disclosure) so I can verify compliance.
- **External DOIs / URLs** (Part A.18): Not queried online.
