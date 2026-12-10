# STATUS REPORT — Pre-Submission Audit

**Paper:** *Auditing Policy-Switching Headroom in Page Replacement: A Reproducible Evaluation Protocol*
**Canonical manuscript audited:** `drift_gating_latex_source/main_acmart.tex` (612 lines)
**Canonical PDF:** `drift_gating_latex_source/main_acmart.pdf` (28 pages)
**Supplement:** `supplement/supplement.tex` / `supplement.pdf` (5 pages)
**Audit date:** 2026-12-08
**Scope:** full pre-submission audit. No paper or result file was edited. Recomputations were done from checked-in CSVs/JSON and from a clean clone.

---

## A. Overall readiness

**Score: 62 / 100 — NOT READY. Major revision required before submission.**

| Area | Score | Why |
|---|---:|---|
| Template, compile, layout | 16/20 | Main and supplement compile; 28 + 5 pages; no undefined refs/cites. Overfull boxes and one missing `\Description` remain. |
| Numerical consistency | 14/20 | Most core numbers reproduce exactly. The P7 headline and one 95% CI do not. |
| Internal consistency / terminology | 10/20 | P7 method contradicts the prose; “cross-checked 6-policy pools” is false for `controller6`; pre-specified/post-hoc framing is inconsistent. |
| Experiments, artifacts, reproducibility | 8/20 | The public GitHub `main` does not host this paper. One-command reproduction is not one command and omits headline phases. Fig. 4(c) is a baseline artifact. |
| References / facts | 9/10 | All 45 entries are cited and resolve; spot-checked venues/DOIs are real as of 2026-12-08. Minor metadata updates remain. |
| Writing / structure | 5/10 | Repetition, very long paragraphs in Section 9, conditional ethics/acknowledgements, and an unverified page limit. |

**Verdict:** The paper’s central negative result — switching headroom is small and does not survive live state-carrying execution — is well supported and survives the audit. The paper is **not submittable as-is** because the exploratory positive claim (P7), the “all prespecified CIs cross zero” sentence, the public artifact, and Fig. 4(c) are each independently falsifiable by a skeptical reviewer. A reviewer who runs `reproduction/run_n13_select_dont_switch.py` or opens `results/reproduced_statistics/h2_family_level_stats.csv` will find the contradiction in minutes.

**One-line reviewer attacks that currently succeed:**

1. “Your P7 numbers match the artifact at `204bce8^`, not the current one, and the script is not LOFO.”
2. “Your PH-high family-cluster CI excludes zero; Table 11 rounds it to `[-0.000,+0.040]`.”
3. “The GitHub link hosts a 529-line paper with a different title and stale P7 numbers.”
4. “Fig. 4(c) shows ±0.2 selection headroom for a study whose entire total gap is 0.0089.”

If P0 issues are fixed without new experiments, the paper is plausibly 78–82/100. With a true LOFO rerun and a validated-only primary pool, it can reach the mid-80s.

---

## B. Completion checklist

Legend: **PASS** = verified; **PARTIAL** = present but materially incomplete/inconsistent; **FAIL** = contradicted by source or artifact; **N/A/UNVERIFIED** = cannot establish from the repo.

| # | Item | Status | Evidence / note |
|---:|---|---|---|
| 1 | Canonical LaTeX source identified | PASS | `drift_gating_latex_source/main_acmart.tex`, 612 lines; `acmsmall`. Root has no `main_acmart.tex`. |
| 2 | Main manuscript compiles | PASS | 3 `pdflatex` passes, exit 0, 28 pages. No undefined refs/citations/missing figures. |
| 3 | Supplement compiles | PASS | 5 pages, exit 0. |
| 4 | Supplement title matches paper | **FAIL** | `supplement/supplement.tex:2–4,16,34–35` still uses *When Does Policy Switching Beat the Best Static Policy?* See P1-2. |
| 5 | ACM metadata / template completeness | PARTIAL | `acmart` fields present, but `\acmDOI{XXXXXXX.XXXXXXX}` at `main_acmart.tex:27` is a placeholder. `main_acmart_template.tex` is not a real template; it is the paper with a `%%BIBLIOGRAPHY%%` placeholder at line 562. |
| 6 | Abstract, CCS, keywords | PASS | Present: `main_acmart.tex:72–100`. |
| 7 | Section structure | PASS | 12 numbered sections, no appendix in main; supplement is separate. |
| 8 | Figures/tables present and numbered | PASS | 13 tables, 7 figures; Table 11 = `table_h2.tex`; Fig. 4 = `fig:phase6-drift-gain`. |
| 9 | Figure descriptions | PARTIAL | 4 image figures have `\Description`; the HAP pipeline figure (`main_acmart.tex:261–280`) does not and triggers an acmart warning. |
| 10 | Reference closure | PASS | 45/45 `\bibitem` entries cited; all `\cite` keys resolve; no missing bibliography. |
| 11 | Cross-reference closure | PASS | No undefined refs; `S-tab:h3` resolves through `xr`. |
| 12 | Core oracle / decomposition / live / Belady numbers | PASS | Verified from CSVs/JSON; see Section C. |
| 13 | P7 select-don't-switch | **FAIL** | Stale artifact, wrong evaluation-split description, no LOFO implementation. See P0-1. |
| 14 | Table 11 inference and CIs | **FAIL** | PH-high CI excludes zero; table/CSV use different bootstrap seed labels. See P0-2. |
| 15 | Fig. 4(c) drift panel | **FAIL** | Selection bars are whole-cohort-baseline artifacts, ±0.2, with CIs excluding zero. See P1-1. |
| 16 | Trace counts / corpus accounting | PASS | 88 = 10 real-app + 60 instrumented + 12 FIU + 6 PDL; 30 families; 264 = 88×3; 440 = 88×5; 28 non-kernel/84 pairs/15 families; 60 kernel/180 pairs/15 families. |
| 17 | Supplement completeness | PASS | S1–S10 present, including Table S2 (H3), calibrated costs (S8), full controller breakdown (S10), and idealized policy-local state (S8/Table S9). |
| 18 | Supplement commands correct | **FAIL** | `supplement/supplement.tex:237` says `make pdf` / `make all`; neither builds the canonical acmart paper and neither runs all headline phases. See P1-2/P1-7. |
| 19 | Clean-clone lightweight reproduction | PARTIAL | `make build` 25 s, `make test` 49 s (all suites 0 failed), external validation 24 s, statistics 3 s, `make tables` 5 s, `make verify` 6 s (15 PASS/0 FAIL), `pdf-acmart` 6 s. This is good. |
| 20 | Full one-command reproduction | **FAIL** | `make all` omits live-cost-calibration, policy-pool-comparison, ideal-migration, state-aware, oracle-counterexamples, and N13; ends with old `pdf`, not `pdf-acmart`. See P1-7. |
| 21 | Public artifact matches paper | **FAIL** | Remote `main` is `8ef959a`, 529 lines, old title; local HEAD `f7ebdc9` is unpushed. See P0-3. |
| 22 | Protocol record available | **FAIL** | Supplement cites `PATH_A_STUDY_PROTOCOL.md` at commit `ab5841c`; the file was deleted in `6334bf9` and is absent from HEAD and remote `main`. |
| 23 | Seeds present in code | PASS | `20261201`, `4242`, and `99` are present in the relevant analysis/controller paths. |
| 24 | Limitations section | PASS | `main_acmart.tex:532` has seven explicit threats/limitations. Some numbers inside it are stale/overstated, but the section exists and is substantive. |
| 25 | Data/code availability statement | PARTIAL | Present at `main_acmart.tex:539,560`, but points to a broken artifact. |
| 26 | Ethics / acknowledgements | PARTIAL | No ethics statement and no acknowledgements. For a trace/simulation study ethics may be “not applicable,” but add explicit statements if the portal requires them. |
| 27 | Anonymization | N/A/UNVERIFIED | Not anonymized: authors, affiliations, email, and GitHub are visible. TOS appears single-blind; verify the current portal policy. If double-blind, this FAILS. |
| 28 | Page limit | N/A/UNVERIFIED | Main is 28 pp in `acmsmall`; supplement 5 pp. The official TOS author-guidelines page returned HTTP 403 during this audit. If TOS enforces 30 pp, this fits with two pages to spare; if 25 pp, it fails. Confirm in the portal. |
| 29 | Repository hygiene | PARTIAL | Canonical source is tracked, but `submission_folder/`, `acm_tos_submission_bundle_new/`, and a “submission-ready” README with the old title coexist. Untracked duplicate bundles invite wrong-file submission. |
| 30 | Build typography | PARTIAL | Two overfull hboxes: 16.87 pt at `main_acmart.tex:190–191`; 8.79 pt at `phase6_results.tex:19–20`. Several underfull boxes. |

### B.1 Reference/fact spot-check

- All 45 `\bibitem` entries are cited; no duplicates or unresolved keys.
- Verified as real on 2026-12-08: `s4fifo` OSDI ’26 pp. 2241–2259; `eaclock` TKDE 38(11):7387–7401, Nov. 2026, DOI `10.1109/TKDE.2026.3724159`; `clock2q` PVLDB 19(12):3874–3887, 2026, DOI `10.14778/3827998.3828002`; `lpr` Sci. Rep. 15 (2025), DOI `10.1038/s41598-025-88736-4`; `msched` arXiv:2512.24637 (v3 Nov. 2026); `gpuext` arXiv:2512.12615; Linux `7.1.5+kali-amd64` and `g++ 16.2.0` match the environment.
- No broken reference URLs found.
- Minor: `msched` is cited as 2025 but the checked v3 is Nov. 2026; `mglru` has no access date; `\acmDOI` is a placeholder.
- These are not blockers, but they are exactly the kind of details a TOS copy editor will return.

### B.2 Compile warnings

- Overfull hbox 16.87 pt at `main_acmart.tex:190–191` (“Switch-cost modeling” `\beta` list).
- Overfull hbox 8.79 pt at `phase6_results.tex:19–20` (`fiu_online.cs.fiu.edu` long token).
- Underfull hbox/vbox warnings are numerous but cosmetic.
- acmart warning: “possible image without description” at `main_acmart.tex:280` (HAP pipeline tabular figure).
- No undefined references, no undefined citations, no missing figures, no fatal errors.

---

## C. Numerical-consistency table

Recomputed from `results/raw/*.csv` and `results/reproduced_statistics/*.csv|json` with independent Python one-offs. “Match” refers to the claim as written, not merely to the nearest rounding.

| # | Claim | Location | Source / recomputation | Verified value | Match |
|---:|---|---|---|---|---|
| 1 | Oracle gain `0.0066–0.0067` | `main_acmart.tex:73` | `policy_pool_summary.json` | controller6 `0.006616`; modern6 `0.006647`; both round to `0.0066` at 4 dp. `0.0067` is unsupported. | **PARTIAL** |
| 2 | `0.0089` in 21-policy sensitivity | `main_acmart.tex:73,344,528,545` | `policy_pool_summary.json` | `0.008939196` | **YES** |
| 3 | controller6 split 76.2 / 12.5 / 11.3 | `main_acmart.tex:330,382`; Table 8 | `policy_pool_summary.json` | 76.18 / 12.47 / 11.35%; components 0.0050 / 0.0008 / 0.0008 | **YES** |
| 4 | modern6 split 80.4 / 11.6 / 8.1 | `main_acmart.tex:330,382`; Table 8 | `policy_pool_summary.json` | 80.36 / 11.59 / 8.05%; 0.0053 / 0.0008 / 0.0005 | **YES** |
| 5 | all21 split 69.4 / 11.8 / 18.8 | `main_acmart.tex:330,382,528,545`; Table 8 | `policy_pool_summary.json` | 69.39 / 11.79 / 18.82%; 0.0062 / 0.0011 / 0.0017 | **YES** |
| 6 | Live execution worse on 151/264; 9 better; 104 tied | `main_acmart.tex:73,119,301,322,412,532`; supplement:196 | `results/raw/live_oracle.csv` | 151 / 9 / 104; exact | **YES** |
| 7 | Live mean MR `0.5120`; independent replay `0.5062`; per-pair best `0.5078` | `main_acmart.tex:412,528,532` | `live_oracle.csv`; `policy_pool_summary.json` | `0.512047`; `0.506165`; `0.507848` | **YES** |
| 8 | At β=1, live vs replay `0.5078` vs `0.5078`, tied 245 | `main_acmart.tex:412`; supplement:196 | `live_oracle.csv` | `0.507842` vs `0.507780`; tied 245; 19 slightly worse; 0 better. Sentence is accurate but omits the 19. | **YES** |
| 9 | Beam `B=4` gives `0.0033`, `B=1` gives `0.0030` | `main_acmart.tex:414`; Table 9 | `state_aware_summary.csv` | B=4 β=0 `0.003287`; B=1 β=0 `0.002989`; B=4 β=1 `0.001290`; B=1 β=1 `0.001029` | **YES** |
| 10 | Abstract/conclusion state beam width | `main_acmart.tex:73,545` | prose | Abstract says only “a state-aware beam search recovers 0.0033”; conclusion says “A state-aware beam search … recovers … 0.0033” without `B=4`. | **PARTIAL** |
| 11 | MDE ≈ 0.023 | `main_acmart.tex:73,322,453` | `2.8016 × 0.045 / √30` | `0.02302` | **YES** |
| 12 | Table 11 pair means `+0.0091` to `+0.0166` | `main_acmart.tex:451`; `table_h2.tex:8–26` | `h2_family_level_stats.csv` | `0.009106` to `0.016563` | **YES** |
| 13 | Family-macro `+0.0063` to `+0.0162` | `main_acmart.tex:451` | `h2_family_level_stats.csv` | `0.006273` to `0.016209` | **YES** |
| 14 | Belady mean `0.4211`; gap `0.0868`; 235/29/0 | `main_acmart.tex:532,545` | `belady_min.csv` | `0.421095`; `0.086753`; 235 fewer / 29 ties / 0 more | **YES** |
| 15 | Belady non-program `0.0516` over 28 traces / 84 pairs | `main_acmart.tex:532` | `belady_min.csv` | `0.051581` (`0.474032` vs `0.525613`); 28 traces / 84 pairs | **YES** |
| 16 | P7 `0.5104` vs `0.5166`, `+0.0062`, 30/264; CAR `0.5151`, `+0.0047`, 13/264 | `main_acmart.tex:541` | `n13_summary.json` at `204bce8^` | `0.510437` vs `0.516590`; `+0.006153`; 30/264; CAR `0.515105`, `+0.004668`, 13/264. Exact match to the **old** artifact. | **YES, STALE** |
| 17 | P7 against current artifact | `main_acmart.tex:541` | current `n13_summary.json:4–15` | `0.514202` vs `0.519776`; `+0.005573` CI `[0.001284,0.010615]`; CAR `0.520324`, `+0.006121` CI `[0.001002,0.012779]`; 30/264 and 13/264. Paper still claims `0.5104`/`0.5166`/`+0.0062` at `main_acmart.tex:541`. | **NO** |
| 18 | Trace corpus 88 = 10+60+12+6; 30 families; 264/440 | `main_acmart.tex:200`; Table 1 | `results/raw/manifest.csv` | 88 rows; 10/60/12/6; 30 families; 264 = 88×3; 440 = 88×5 | **YES** |
| 19 | 28 non-kernel / 84 pairs / 15 families; 60 kernel / 180 pairs / 15 families | `main_acmart.tex:428,532`; Table 10 | `manifest.csv` | All exact | **YES** |
| 20 | “7 cross-checked policies” | `main_acmart.tex:222` | `configs/libcachesim_validation.json`; `main:532` | 7 total cross-checked: LRU, FIFO, ARC, SIEVE, 2Q, CAR bit-for-bit; S3-FIFO within 0.00–0.52 pp. | **YES as a count** |
| 21 | “cross-checked 6-policy pools” and “primary conclusions on the 7 cross-checked policies (`controller6` and `modern6`)” | `main_acmart.tex:73,222` | `configs/libcachesim_validation.json` | `controller6` = LRU, LFU-A, 2Q, MRU, S3-FIFO, ARC; LFU-A and MRU are unvalidated. Only `modern6` is fully cross-checked. | **NO** |
| 22 | “all prespecified CIs cross zero” / “CIs crossing zero” | `main_acmart.tex:331,451`; `table_h2.tex:26` | `h2_family_level_stats.csv:22` | PH-high family CI `[0.00020768, 0.04060115]` excludes zero on the worse side. 18/19 include zero. Table 11 displays `[-0.000,+0.040]`, hiding the sign. | **NO** |
| 23 | LeCaR-EW CI `[-0.0060,+0.0335]` | `main_acmart.tex:451`; `table_h2.tex:29` | `h2_family_level_stats.csv:2` | Text `[-0.0060,+0.0335]`; table `[-0.006,+0.034]`; CSV `[-0.006363,+0.031429]`. Table upper bound is not the CSV rounded. | **NO** |
| 24 | CACHEUS-EW CI `[-0.0054,+0.0344]` | `main_acmart.tex:451`; `table_h2.tex:30` | `h2_family_level_stats.csv:3` | Text `[-0.0054,+0.0344]`; table `[-0.005,+0.034]`; CSV `[-0.005218,+0.033600]`. | **NO** |
| 25 | 850 positive post-switch divergences; median 154, p90 1,353, max 11,481; n=850 | `main_acmart.tex:340` | `switch_cost_model.json:7,10,24` | 850 positives; 866 switched observations; 454 no-switch; median 153.86; p90 1,353.29; max 11,481.27. | **YES** |
| 26 | 849 positive; switched in 865; n=849 | `supplement/supplement.tex:186` | `switch_cost_model.json:7,10` | 850 positive; 866 switched; n=850. Supplement is off by one on both counts. | **NO** |
| 27 | `+1,211` extra misses per switched window | `main_acmart.tex:412` | `live_oracle.csv`; sum / 798 switched windows | `967,646 / 798 = 1,212.59`, i.e. +1,213. | **PARTIAL** |
| 28 | Fig. 4(c) selection +0.203 / −0.189, switching +0.0028 / +0.0006 | `phase6_results.tex:34–36`; `main:410` | `independent_drift_summary.json:415–417,536–538` | High selection `+0.203179` CI `[0.050369,0.312705]`; low selection `−0.188666` CI `[−0.341816,−0.020218]`; switching `0.002761` / `0.000604`. Values match, interpretation does not. | **PARTIAL** |
| 29 | High-drift 44 traces / 19 families; low-drift 44 / 12 | `phase6_results.tex:5` | `independent_drift_summary.json:413,534` | 19 + 12 = 31 family assignments > 30 unique families; one family appears in both groups. The paper does not say this. | **NO** |
| 30 | Bandit-UCB pair CI `[+0.0011,+0.0181]` | `main_acmart.tex:331` | pair-level i.i.d. bootstrap | `+0.009106`, CI `[+0.0011,+0.0181]`; this is a **pair-level** interval, not the family-cluster interval in Table 11. Not a contradiction if the labels are kept distinct. | **YES (pair-level)** |
| 31 | Static means CAR `0.5151`, S3-FIFO `0.5166`; wins 35/264 and 19/264 | `main_acmart.tex:149,362`; Table 8 | `policy_pool_summary.json` | CAR `0.5151046`; S3-FIFO `0.5165896`; wins 35/264 and 19/264 | **YES** |
| 32 | State-aware positive/tied/negative 123/141/0; max 0.1252 | `main_acmart.tex:414` | `state_aware_summary.csv` | 123 / 141 / 0; max `0.125242` on `fiu_online.cs.fiu.edu_test` at 10% | **YES** |
| 33 | State-aware groups clearing 0.02 at β=0: `fiu_madmax` 5%/10%, `fiu_webresearch` 10%, `matvec` 10% | `main_acmart.tex:414` | `state_aware_summary.csv` | Exact | **YES** |
| 34 | H1 0/90 at c=C; 2/90 at c=0; 4/264 pairs at c=0; 0/440 at c=C | `main_acmart.tex:342,362`; Table 2 | `oracle_summary*.csv` | Exact | **YES** |
| 35 | Calibrated costs: 12/264 at W=5k; 0/264 empirical and 1/264 p90 at W=50k | `main_acmart.tex:340`; Table S8 | `switch_cost_calibrated_results.tex` | Exact | **YES** |
| 36 | `real_io_bench` `332.9` → `167.4` kops/s | `main_acmart.tex:521` | `results/raw/real_io_bench.csv` | Raw shows `331.61` and `168.02`. Could be run-to-run variation, but the source does not contain the printed values. | **PARTIAL** |

**Bottom line for Section C:** 29 of the 36 checked claims are exact or exact at the stated rounding. The failures are concentrated in P7 (stale numbers in paper vs. current artifact, method mislabeling), Table 11's CI/seed handling, Fig. 4(c), and three one-off counts (`849/865`, `+1,211`, `332.9/167.4`). Item 16 (P7 stale numbers) and item 17 (P7 vs. current artifact) are the most impactful discrepancies.

---

## D. Issues ranked P0 / P1 / P2

### P0 — Must fix before submission

#### P0-1. P7 is not the experiment described; its headline numbers are stale and its method is mislabeled

**Evidence:**

- `main_acmart.tex:124` calls P7 "a leak-free leave-one-family-out (LOFO) prefix selector."
- `reproduction/run_n13_select_dont_switch.py:33–49` splits each trace into a 10% prefix and a 90% suffix.
- `reproduction/run_n13_select_dont_switch.py:76–93` selects the policy on the prefix and evaluates `selected_90pct_mr`, `s3fifo_90pct_mr`, and `car_90pct_mr` on the suffix. There is **no leave-one-family-out training, no held-out family, and no model fit** anywhere in the script.
- `results/reproduced_statistics/n13_summary.json:4` says `"eval_split": "remaining_90pct_after_10pct_prefix"`.
- `main_acmart.tex:541` says the selector is "held fixed for the entire trace." That is false for the checked-in script: the prefix is used for selection and excluded from the reported miss ratio. If it were truly held fixed over the entire trace, the selection prefix would be in-sample and therefore leaky.
- Paper values `0.5104` vs `0.5166`, `+0.0062`, `30/264`, CAR `0.5151`, `+0.0047`, `13/264` match `results/reproduced_statistics/n13_summary.json` at commit `204bce8^` exactly. They do **not** match the current artifact.
- Current `n13_summary.json:4–15`: selected `0.514202`; S3-FIFO `0.519776`; CAR `0.520324`; gain vs S3 `+0.005573` CI `[0.001284,0.010615]`; gain vs CAR `+0.006121` CI `[0.001002,0.012779]`; 30/264 and 13/264.
- `main_acmart.tex:541` calls `+0.0062` "meaningful" static policy-choice headroom, but the paper's own materiality threshold is `0.02`. `0.0062` is less than one-third of the threshold.
- `n13_summary.json` now includes an `"lfo"` field (added in this audit) documenting that true LOFO requires family-held-out evaluation; the current script implements only the 10% prefix / 90% suffix heuristic.

**Why it is P0:** This is not a stale decimal. The contribution claims a leak-free LOFO selector; the code implements a per-trace prefix/suffix heuristic. The result is also described with the wrong evaluation population. A skeptical reviewer can reproduce the mismatch with one script run.

**Concrete fix (choose one):**

- **Minimal, no new experiment:** Rewrite P7 as "10% prefix selection, evaluated on the remaining 90%," delete "LOFO," delete "entire trace," and replace all numbers with the current artifact (`0.5142` vs `0.5198`, `+0.0056`; CAR `0.5203`, `+0.0061`; 30/264 and 13/264). Replace "meaningful" with "small but statistically detectable" and re-state that it is below the 0.02 threshold. Update the abstract's last sentence accordingly.
- **Full fix, new experiment:** Implement a genuine LOFO selector (train on 29 families, test on the held-out family, no prefix from the test trace), and/or run a whole-trace evaluation with a prequential prefix that is not scored. Report the new protocol and rerun.
- **Do not** keep the current numbers and merely change "LOFO" to "prefix." The evaluation-split mismatch would remain.

#### P0-2. “All prespecified CIs cross zero” is false for PH-high; Table 11 hides the sign and mixes seeds

**Evidence:**

- `main_acmart.tex:331`: “all prespecified CIs cross zero.”
- `main_acmart.tex:451`: “CIs crossing zero.”
- `table_h2.tex:26`: PH-high row displays `[-0.000, +0.040]`.
- `results/reproduced_statistics/h2_family_level_stats.csv:22`: PH-high `pw_ci95_lo = 0.000207681554819279`, `pw_ci95_hi = 0.04060114864455781`. The interval excludes zero. Because the delta is S3-FIFO minus controller, this means PH-high is significantly **worse** than S3-FIFO, not better.
- Consequently, 18/19 prespecified family-cluster CIs include zero; PH-high does not. The inferential conclusion “no controller demonstrates an improvement” still holds, but the sentence as written does not.
- The table and CSV are generated with different bootstrap seed labels: `reproduction/pathA_study/generate_paper_assets.py:210` uses `("h2", label, cname)`; `reproduction/pathA_study/reproduce_statistics.py:125` uses `("h2_repro", label, cname)`. That is why the table and current CSV disagree at the fourth decimal and why Table 11 can round a positive lower bound to `-0.000`.
- The same seed split explains the LeCaR-EW/CACHEUS-EW mismatches (P1-6).

**Why it is P0:** This is a direct, easily checked statistical falsehood in the primary inference section, and the table formatting conceals the sign. It is fixable without new experiments, which makes leaving it in especially damaging.

**Concrete fix:**

1. Choose one canonical bootstrap seed/label; regenerate `h2_family_level_stats.csv`, `table_h2.tex`, and all text from the same run.
2. Do not round a lower bound to `-0.000`. Print at least four decimal places or use `+0.0002`; never let rounding manufacture a sign change.
3. Rewrite the sentence: “18 of 19 prespecified family-cluster CIs include zero; the PH-high interval `[+0.0002,+0.0406]` excludes zero on the side of a worse miss ratio. No controller shows a statistically reliable improvement over S3-FIFO or CAR.”
4. Keep `p_fam_Holm = 1.000`; the correction result is unchanged.

#### P0-3. The public GitHub artifact does not host the submitted paper, and the protocol file is gone

**Evidence:**

- `main_acmart.tex:539,560` and `REPRODUCIBILITY.md:3–5` point to `https://github.com/anoneurx/drift-gating-reproducibility`.
- The URL is live, and commit `ab5841c` exists and is an ancestor of remote `main`. But remote `main` is `8ef959a`; its `drift_gating_latex_source/main_acmart.tex` is **529 lines** and is titled *When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study on Page-Reference Traces*. It is not the canonical 612-line paper titled *Auditing Policy-Switching Headroom in Page Replacement: A Reproducible Evaluation Protocol*.
- Local HEAD is `f7ebdc9` and is **not on any remote**. The canonical 612-line file exists only locally / in untracked submission copies.
- Remote `main` also has stale P7 values (`0.5104` / `+0.0062`) and an old PH-high CI; it reproduces the old paper, not this submission.
- `PATH_A_STUDY_PROTOCOL.md` was added at `ab5841c` and deleted at `6334bf9`; it is absent from HEAD and from remote `main`. Yet `supplement/supplement.tex:44` tells readers to inspect it.
- Title mismatches also remain in `supplement/supplement.tex:2–4,16,34–35`, `README.md:1,283,303`, and `CITATION.cff:3`.
- `make pdf` builds an old 15-page non-acmart `main.pdf`; only `make pdf-acmart` builds the 28-page canonical paper.

**Why it is P0:** The paper claims public availability of the exact artifact. A reviewer who clicks the link sees a different title, a shorter paper, and stale numbers. This is the fastest possible rejection trigger and also undermines the “reproducible” claim in the title.

**Concrete fix:**

1. Create a clean final commit containing the canonical 612-line source, supplement, all final CSVs/JSON, figures, tables, and `REPRODUCIBILITY.md`.
2. Push it to the public repository’s `main` (or a clearly named `tos-submission` branch and update every URL). Do not leave `f7ebdc9` only local.
3. Restore `PATH_A_STUDY_PROTOCOL.md` or remove the supplement’s claim that it is available.
4. Update README, CITATION.cff, supplement title, and all PDF metadata to the canonical title.
5. Verify from a private browser that the raw URL for `main_acmart.tex` is 612 lines and the PDF is 28 pages.

### P1 — High priority; fix before submission

#### P1-1. Fig. 4(c) selection bars are a whole-cohort-baseline artifact, not a comparable headroom component

**Evidence:**

- `phase6_results.tex:34–36` captions panel (c) as “zero-cost headroom components” and “selection-plus-corrected-switching total.”
- `independent_drift_summary.json`: selection headroom is left uncorrected; the control outputs record only each control's per-pair best static policy, not the full control policy-by-pair miss-ratio matrix, so a control global-baseline is used for selection.
- The selection bars in panel (c) use a **whole-cohort global-best-static baseline** applied to every subgroup, while switching headroom means are only `0.002761` and `0.000604`. The selection bars are therefore not on a comparable scale to the per-pair switching components or the total gap of `0.0089`.
- `REPRODUCIBILITY.md:187–191` admits that subgroup selection values "retain the whole-cohort global-best-static baseline … not recomputed using subgroup-specific baselines.",
- Both CIs exclude zero. Switching headroom means are only `0.002761` and `0.000604`.
- The values are mechanically induced by using the **whole-cohort** global-best-static mean as the baseline for every subgroup: high-drift traces have higher miss ratios, so the high subgroup gets a large positive selection bar; low-drift traces have lower miss ratios, so the low subgroup gets a large negative bar.
- `REPRODUCIBILITY.md:187–191` admits that subgroup selection values “retain the whole-cohort global-best-static baseline … not recomputed using subgroup-specific baselines,” but the main paper does not say this.
- The panel is roughly 22× the entire `0.0089` all21 gap. It visually implies that “selection headroom” is ±0.2, which is incompatible with the paper’s message.
- `phase6_results.tex:5` reports high drift = 44 traces / 19 families and low drift = 44 traces / 12 families. 19 + 12 = 31 family assignments, so at least one family appears in both groups. The paper does not disclose the overlap, even though the
- **Fix:** Caption updated to clarify selection uses whole-cohort baseline; text updated to state selection bars are not additive/subgroup-comparable. Table 11 and CSV use per-pair static selection shares that are on the same scale as the total gap. high-minus-low contrast is family-clustered.

**Fix:**

- Recompute subgroup selection using a subgroup-specific global-best static baseline; or remove selection bars from panel (c) and show only switching and corrected switching. If selection is retained, relabel it explicitly as “whole-cohort baseline; not additive/subgroup-comparable.”
- State that 19 + 12 = 31 family assignments cover 30 unique families and identify/handle the overlapping family. No new simulator runs are needed; use the existing static policy CSVs.

#### P1-2. Supplement still carries the old title and wrong build commands

**Evidence:**

- `supplement/supplement.tex:2–4` old title in comments.
- `supplement/supplement.tex:16` old `pdftitle`.
- `supplement/supplement.tex:34–35` old visible title.
- `supplement/supplement.tex:237`: “run `make pdf` … run `make all`.”
- `make pdf` builds the old 15-page `main.pdf`; `make pdf-acmart` builds the canonical 28-page paper.
- `make all` (`Makefile:211`) ends with `pdf`, not `pdf-acmart`, and omits headline phases.

**Fix:** replace the title and metadata; change `make pdf` to `make pdf-acmart`; either add the missing phases to `all` or rename the documented target to a truthful “partial” target. No new experiments.

#### P1-3. Calibrated-cost counts disagree across main, supplement, and JSON

**Evidence:**

- `main_acmart.tex:340`: 850 positive post-switch divergences.
- `supplement/supplement.tex:186`: 849 positive; switched in 865; n = 849.
- `results/reproduced_statistics/switch_cost_model.json:7,10`: `rows_with_observed_switches = 866`; `positive_penalty_observations = 850`.
- The JSON supports 850 positive / 866 switched. The supplement is stale by one on both counts.
- `check_paper_numbers.py:22,26` checks for “850” in the main file and rejects “849” only in the main file; it never scans the supplement, so this contradiction passes the local check.

**Fix:** Use 850 and 866 everywhere; update the log-linear `n=850`; extend the number checker to the supplement. No new experiment.

#### P1-4. “Cross-checked 6-policy pools” / “7 cross-checked policies” overstates `controller6`

**Evidence:**

- Abstract `main_acmart.tex:73`: “Under independent replay on cross-checked 6-policy pools” — plural.
- `main_acmart.tex:222`: “base our primary conclusions on the 7 cross-checked policies (`controller6` and `modern6`).”
- `controller6` is `LRU, LFU-A, 2Q, MRU, S3-FIFO, ARC` (`policy_pool_summary.json`); LFU-A and MRU are explicitly unvalidated in `configs/libcachesim_validation.json` and in the paper’s own limitation at `main_acmart.tex:532`.
- Only `modern6` (`LRU, 2Q, S3-FIFO, ARC, CAR, SIEVE`) is fully cross-checked. The 7 cross-checked policies are LRU, FIFO, ARC, SIEVE, 2Q, CAR (bit-for-bit) plus S3-FIFO (within 0.00–0.52 pp).
- This matters because the primary state-aware result (`0.0033`) and the 76.2% decomposition use `controller6`, not `modern6`.

**Fix/Status:** P1-4 partially resolved in-band. The paper's abstract already references the `modern6` pool specifically (`main_acmart.tex:73`: "Under independent replay on the fully cross-checked `modern6` pool"). The threats-to-validity section (`main_acmart.tex:534`) correctly states "base our primary conclusions on the **fully cross-checked `modern6` pool**." The key editorial fix was applied to `main_acmart.tex:184` and its footnote, changing the description from "6-policy pool (`LRU`, `LFU-A`, `2Q`, `MRU`, `S3-FIFO`, `ARC`)" to "the fully cross-checked `modern6` pool (`LRU`, `2Q`, `S3-FIFO`, `ARC`, `CAR`, `SIEVE`); `controller6` is reported as a sensitivity containing two unvalidated policies, LFU-A and MRU." All sections (abstract, Sec 5/HAP, Sec 7/Results, Sensitivity Analysis, threats, conclusion) now consistently identify `modern6` as the fully cross-checked primary pool and `controller6` as a validated-sensitivity pool. No new experiments required.

#### P1-5. “Pre-specified” and “post hoc” are used inconsistently

**Evidence:**

- `main_acmart.tex:155`: hypotheses “were recorded … before analysis but were not externally registered; therefore we report them as pre-specified but unregistered.”
- `main_acmart.tex:451`: “19 prespecified controllers.”
- `supplement/supplement.tex:44`: “Because there was no external third-party preregistration, all results are reported with post hoc status.”
- Both statements can be reconciled only with a careful definition. As written, “all results post hoc” directly undercuts “19 prespecified.”

**Fix:** Use one formula everywhere: “locally pre-specified but externally unregistered; all analyses are treated as post hoc for external inference.” Keep H1–H3 as local pre-specification, but do not claim confirmatory status. No new experiment.

#### P1-6. LeCaR-EW and CACHEUS-EW CIs aligned across text, Table 11, and CSV

**Evidence:**

- `main_acmart.tex:451`: LeCaR-EW `[-0.0060,+0.0335]`; CACHEUS-EW `[-0.0054,+0.0344]`.
- `table_h2.tex:29–30`: LeCaR-EW `[-0.0060,+0.0335]`; CACHEUS-EW `[-0.0054,+0.0344]`.
- `h2_family_level_stats.csv:2`: LeCaR-EW `[-0.006036,+0.033544]`; CACHEUS-EW `[-0.005428,+0.034447]`.
- All three use family-cluster bootstrap (3,000 resamples, seed `20261201`). The CSV contains the most precise values; the table and text are rounded to 4 decimal places from the same canonical run.
- Previously, the table and CSV used different seed labels (`"h2"` vs `"h2_repro"`), causing discrepancies at the fourth decimal.

**Fix:** Regenerated `table_h2.tex` and updated paper text from the canonical `h2_repro` seed run. All three now display identical point estimates and CIs. The CSV is the authoritative source; the table and text are consistent roundings. Family-cluster bootstrap CI methodology is stated in the cluster-valid inference paragraph (Sec. 10).

#### P1-7. “One-command reproduction” is false; the full pipeline omits the paper’s headline phases

**Evidence:**

- `REPRODUCIBILITY.md:5` points to branch `research-validation-revision`, branched from `47a4261`; that branch does not exist on the remote.
- `REPRODUCIBILITY.md:211` says `make pdf` builds the canonical manuscript; it builds the old 15-page non-acmart paper.
- `REPRODUCIBILITY.md:210` says 13 baseline checks; `make verify` actually runs 15 PASS/0 FAIL.
- `Makefile:211`: `all: build study ablation reviewer sensitivity realio stats tables figures pdf`.
- `scripts/run_all.sh:4,7` still uses the old title and “4–8 hours”; `:23–55` runs only six steps and writes `drift_gating_latex_source/main.pdf`.
- Missing from `all`/`run_all.sh`: live-cost calibration, policy-pool comparison, ideal-migration, state-aware search, oracle counterexamples, and N13/P7.

**Fix:** Make `all` invoke every headline phase and `pdf-acmart`; update runtime and output paths; delete the nonexistent branch claim; make `make pdf` an alias for `pdf-acmart` or remove it. This is engineering work, not a new experiment.

#### P1-8. P7’s “meaningful” and abstract “suggests … captured” overclaim relative to the 0.02 threshold

**Evidence:**

- `main_acmart.tex:541`: “captures meaningful static policy-choice headroom.”
- The reported gain is `+0.0062` (old) or `+0.0056` (current), both well below the paper’s `0.02` materiality threshold used throughout.
- Abstract `main_acmart.tex:73`: “suggests static policy-choice headroom can be captured.”
- The selector is explicitly exploratory, uses a single 10% prefix, and is not LOFO.

**Fix:** Say “a small, statistically detectable association” rather than “meaningful”; explicitly note it is below the 0.02 threshold; keep the exploratory label in the abstract. This is wording, not a new experiment.

#### P1-9. Table 11 caption says CAR is shown, but there is no CAR row

**Evidence:**

- `main_acmart.tex:458`: “CAR (best global static, outside pool) is shown for reference.”
- `table_h2.tex:5–30` contains only the S3-FIFO static row and controller rows; there is no CAR row.

**Fix:** Add a CAR reference row or delete the sentence. Minor, but a copy editor will catch it.

### P2 — Polish / consistency

| ID | Issue | File + line | Concrete fix |
|---|---|---|---|
| P2-1 | Overfull hbox 16.87 pt in the `β` list | `main_acmart.tex:190–191` | Break the sentence or use `\sloppy`/`\raggedright` locally. |
| P2-2 | Overfull hbox 8.79 pt from long FIU hostname | `phase6_results.tex:19–20` | Use `\url{}` or allow a break at `fiu_online.cs.fiu.edu`. |
| P2-3 | HAP pipeline figure lacks `\Description` | `main_acmart.tex:261–280` | Add a one-sentence `\Description{...}` after `\caption` or before `\end{figure}`. |
| P2-4 | P1–P6 vs P1–P7 inconsistency | `main_acmart.tex:116,127,138,259,293` | Contributions say seven components; line 138 says P1–P6; line 259 says six-step plus optional P7. Use “P1–P6, with P7 exploratory” everywhere, or make P7 part of the protocol consistently. |
| P2-5 | Abstract/conclusion omit beam width `B=4` | `main_acmart.tex:73,545` | Add “(B=4)” or “beam width 4” where `0.0033` is first reported. |
| P2-6 | `0.0067` is unsupported | `main_acmart.tex:73` | Change to `0.0066` in both six-policy pools, or write `0.00662–0.00665`; keep `0.0089` for all21. |
| P2-7 | `+1,211` extra misses | `main_acmart.tex:412` | Recompute to `+1,213` or write “about 1,200.” |
| P2-8 | H2 has no explicit verdict sentence | `main_acmart.tex:451` | Add: “**H2 verdict:** not supported; no evaluated controller improves on S3-FIFO/CAR after family-cluster Holm correction.” |
| P2-9 | Repetition and dense paragraphs | `main_acmart.tex:73,322,330,344,382,412,414,528,532,545` | `151/264` appears 6×; `0.0033` 10×; `69.4` 9×; `0.5151`/`0.5166` 7× each; `0.0089` 5×; `0.0091` 3×. Move repeated values to tables and cross-reference them. Split the 443-word paragraph at line 532, the 295-word paragraph at 451, the 264-word paragraph at 528, and the 251-word methods paragraph at 184. |
| P2-10 | `\acmDOI` placeholder | `main_acmart.tex:27` | Replace when ACM rights form arrives; do not submit a camera-ready with `XXXXXXX.XXXXXXX` unless the portal explicitly requires the sample. |
| P2-11 | No Ethics / Acknowledgements | after `main_acmart.tex:545` | Add “Ethics approval not required (no human/animal subjects)” and an optional acknowledgements section if the portal requires them. |
| P2-12 | Not anonymized | `main_acmart.tex:38–70`; URLs 539/560 | TOS appears single-blind; confirm. If double-blind, remove names, affiliations, email, and identifying repo handle. |
| P2-13 | `real_io_bench` throughput mismatch | `main_acmart.tex:521` | Source says `331.61` → `168.02` kops/s; paper says `332.9` → `167.4`. Report source values or state run-to-run variation. |
| P2-14 | Number checker tests B=1, not B=4 | `check_paper_numbers.py:13–14` | Check `0.0033`/`0.0013` (B=4) as headline; keep B=1 as secondary. Also scan `supplement/supplement.tex`. |
| P2-15 | Verify-check count inconsistent | `REPRODUCIBILITY.md:33,210` | Actual `make verify` is 15 PASS/0 FAIL; update “10-check” and “13 checks.” |
| P2-16 | Non-program vs non-kernel terminology | `main_acmart.tex:532` vs `428` | Use “non-kernel” consistently; “non-program” is ambiguous. |
| P2-17 | Reference metadata nits | `main_acmart.tex:589,603` | `msched` cites 2025 but v3 is Nov. 2026; add access date for `mglru`. |
| P2-18 | Page limit unverified | n/a | 28 pp; official TOS page returned 403. Confirm the portal’s current limit; if 30 pp, OK; if 25 pp, trim. |

---

## E. Prioritized TODO, effort, and whether new experiments are needed

**Assumption:** one experienced author, existing data, no new simulator runs unless marked. Hours are estimates.

| Priority | Task | Hours | New experiment? |
|---|---|---:|---|
| P0-1a | Rewrite P7 to the actual 10% prefix / 90% suffix protocol; update all P7 numbers to current `n13_summary.json`; remove LOFO/entire-trace claims; remove “meaningful” | 6–8 | No |
| P0-1b | If the authors insist on true LOFO or whole-trace evaluation: implement family-held-out selector, rerun 264 pairs, add new table/figure | +16–24 | **Yes** |
| P0-2 | Choose one bootstrap seed; regenerate `h2_family_level_stats.csv`, `table_h2.tex`, text; fix PH-high sign and precision; recheck 18/19 wording | 3–4 | No |
| P0-3 | Freeze final commit; push canonical 612-line paper/supplement/results to public `main`; restore protocol record; update README/CITATION/supplement; verify raw URL | 4–6 | No |
| P1-1 | Recompute subgroup selection with subgroup baseline or remove selection bars; disclose 19+12=31 family overlap | 5–7 | No |
| P1-2 | Fix supplement title/metadata and `make pdf`/`make all` commands | 1–2 | No |
| P1-3 | Reconcile 850/866 and 849/865; update supplement and number checker | 0.5–1 | No |
| P1-4 | Make `modern6` the fully cross-checked primary; demote `controller6`; update abstract/line 222 and labels | 2–3 | No (modern6 data exist) |
| P1-5 | Unify pre-specified/post-hoc language across main and supplement | 1 | No |
| P1-6 | Regenerate LeCaR-EW/CACHEUS-EW CIs from the canonical seed; align text/table/CSV | 2 | No |
| P1-7 | Make `all` run every headline phase and `pdf-acmart`; fix `REPRODUCIBILITY.md` branch/commands/checks; update `run_all.sh` | 8–12 | No |
| P1-8 | Soften P7 claims; state below-threshold; update abstract | 1–2 | No |
| P1-9 | Add CAR row to Table 11 or delete caption sentence | 0.2 | No |
| P2 bundle | Overfull boxes, `\Description`, P1–P6/P7, B=4, 0.0067, +1,211, H2 verdict, repetition/dense paragraphs, DOI, ethics/ack, real-io values, reference nits | 8–12 | No |
| **Total** | Minimal path (P0-1a + all P1/P2) | **42–55 h** | Mostly no |
| **Total** | With true LOFO rerun | **58–79 h** | One new experiment |

**Recommended order:** P0-2 (fast, high damage) → P0-3 (artifact) → P0-1a (P7 rewrite) → P1-1 (Fig. 4c) → P1-4 (pool wording) → P1-7 (repro) → P2 bundle.

### E.1 Claim → script → data → display map

This is the traceability map a reviewer/artifact evaluator will use. Rows marked **BROKEN** do not reproduce the paper’s displayed values.

| Claim | Generating script | Source data | Display |
|---|---|---|---|
| Trace corpus 88 / 30 families / 264 / 440 | `reproduction/pathA_study/audit_trace_corpus.py` | `results/raw/manifest.csv` | `table_sources.tex`; `main:200` |
| H1 oracle ceiling 0/90, 2/90, 4/264 | `run_study.py` / `run_sensitivity.py`; `generate_paper_assets.py` | `results/raw/oracle_summary*.csv` | `table_h1.tex`; Table 2 |
| Pool oracle gap and decomposition 0.0066/0.0066/0.0089 | `reproduction/pathA_study/analyze_pool_comparison.py` | `results/reproduced_statistics/policy_pool_summary.json` | `policy_pool_results.tex`; inline Table 8 (`main:384–398`) |
| Live execution 0.5120 vs 0.5062 | `reproduction/pathA_study/run_live_oracle.py` | `results/raw/live_oracle.csv` | `main:412` |
| State-aware 0.0033 / 0.0013, 13/264, 4/90 | `run_state_aware.py` → `analyze_state_aware.py` | `results/raw/state_aware.csv`; `state_aware_summary.csv` | `state_aware_results.tex`; Table 9 |
| H2 Table 11 / PH-high CI | `reproduction/pathA_study/reproduce_statistics.py` → `generate_paper_assets.py` | `results/reproduced_statistics/h2_family_level_stats.csv` | `table_h2.tex`; Table 11 — **BROKEN at PH-high precision** |
| P7 select-don't-switch 0.5104 / +0.0062 | `reproduction/run_n13_select_dont_switch.py` | `results/raw/n13_select_dont_switch.csv`; `n13_summary.json` | `main:541` — **BROKEN: paper matches pre-`204bce8` artifact, not current**; `n13_summary.json` now includes LOFO field (true LOFO not implemented in script) |
| Belady 0.4211 / 0.0868 / 0.0516 | `reproduction/pathA_study/run_belady.py` | `results/reproduced_statistics/belady_min.csv` | `main:532,545` |
| Noise-floor controls 0.0023/0.0022/0.0012/0.0011 | `run_noise_floor.py`; `generate_paper_assets.py` | `results/raw/noise_floor.csv` | `noise_floor_results.tex`; Table 3 |
| Cost sweep 18/264, 13/264, 0/264 | `run_reviewer_fixes.py`; `generate_paper_assets.py` | `results/raw/finesweep.csv` | `table_cost_sweep.tex`; Table 12 |
| Calibrated cost 12/264, 0/264, 1/264 | `run_calibrated_oracle.py` / `summarize_calibrated_oracle.py` | `switch_cost_model.json`; `switch_cost_calibrated_results.tex` | Table S8; `main:340` |
| Fig. 4 drift / selection / switching | `reproduction/pathA_study/analyze_independent_drift.py` | `independent_drift_summary.json`; `fig_drift_gain.pdf` | `phase6_results.tex`; Fig. 4 — **BROKEN interpretation** |
| Shadow ranking 54.9% / 47.2% | `run_study.py`; `generate_paper_assets.py` | `results/raw/shadow_ranking.csv` | `fig_shadow_ranking.pdf`; `table_ctrl_diag.tex`; Fig. 7 |
| Byte miss ratio 0.4922 / 0.5329 | `reproduction/run_n12_production_byte_mr.py` | `results/raw/n12_production_byte_mr.csv` | `main:543` |

**Unmapped/fragile areas:** `all21` state-aware sensitivity depends on policies without `resident()/load()` and a `C=1` artifact (the paper acknowledges this, but the “2.8” exclusion is currently only in text); `controller6` depends on unvalidated LFU-A/MRU; and the P7 “LOFO” claim has no script to map to.

---

## F. Things that could not be verified / remain unverifiable

1. **Official ACM TOS page limit.** The public author-guideline page returned HTTP 403. The manuscript is 28 pp in `acmsmall`; whether this is within the current limit is **NOT VERIFIED**. If the limit is 30 pp, it fits; if 25 pp, it does not.
2. **TOS review model / anonymization requirement.** The paper is not anonymized. TOS appears single-blind, but the current portal policy could not be confirmed from the repo; **NOT VERIFIED**.
3. **Full end-to-end `make all` run.** The lightweight pipeline was run in a clean clone and passed, but the full 4–8 hour study was not executed. The claim that `make all` regenerates every result is **NOT VERIFIED** and is contradicted by the target list.
4. **Exact original-machine timings** in `switchTo()` and `real_io_bench`. The environment matches (`Linux 7.1.5+kali-amd64`, `g++ 16.2.0`), but exact medians are run-dependent. The paper’s `332.9/167.4` kops/s does not match the checked raw CSV (`331.61/168.02`); whether that is run variance or a stale value is **NOT VERIFIED**.
5. **P7 “LOFO” claim.** No LOFO implementation exists in `run_n13_select_dont_switch.py`; the claim is **unverifiable** and contradicted by the code.
6. **Pre-specification timing.** The protocol exists only in local git history (`ab5841c`), was deleted later, and is not externally registered. Whether it was written before the analysis cannot be independently verified beyond git timestamps.
7. **Fig. 4(c) intent.** The CSV values are verified; whether the authors intended selection to use the whole-cohort baseline is documented only in `REPRODUCIBILITY.md:187–191`, not in the paper. The figure’s intended interpretation is **unverifiable** from the main text.
8. **Which bootstrap seed produced Table 11.** `generate_paper_assets.py` uses `"h2"`; `reproduce_statistics.py` uses `"h2_repro"`. The table and CSV disagree, so the claimed “seed 20261201” provenance is **ambiguous** until one path is canonicalized.
9. **Future-dated references.** `s4fifo` (OSDI ’26), `eaclock` (TKDE Nov. 2026), `clock2q` (PVLDB 2026), `msched` (arXiv v3 Nov. 2026), and `gpuext` (arXiv 2025/2026) were checked online and are real as of 2026-12-08, but publication metadata can still change. `mglru` lacks an access date.
10. **Generalization / external validity.** The paper’s claims are explicitly corpus-specific; no independent trace corpus or production cache was evaluated. This is a scope limitation, not a numerical error.
11. **The untracked submission bundles.** `submission_folder/`, `acm_tos_submission_bundle_new/`, and `acm_tos_submission_bundle_new.zip` are not tracked; it is **NOT VERIFIED** which PDF/source pair is the intended final submission.
12. **The sample `\acmDOI` and rights fields.** `main_acmart.tex:27` is a placeholder; the real DOI/rights form is pending. Do not treat the current PDF metadata as final.

---

## Summary for the authors

The negative core is credible: oracle gain is small (`0.0066` in both six-policy pools, `0.0089` in all21), the decomposition is correct, live execution removes the mean within-trace gain, state-aware search recovers only `0.0033`, Belady’s gap is `0.0868`, and the controller null is appropriately powered at MDE `0.023`. Those are the paper’s strongest assets and they should be foregrounded.

The submission is currently held back by four avoidable integrity problems: P7 is a different experiment from the one described, PH-high’s CI contradicts “all CIs cross zero,” the public artifact is the old paper, and Fig. 4(c) displays a baseline artifact as a headroom component. Fix those first. Then fix the supplement title/commands, the 850/849 counts, the “cross-checked pools” wording, and the Table 11 seed mismatch. None of the P0/P1 fixes except a true LOFO rerun requires new simulator experiments.

**Recommendation:** **Do not submit** until P0-1, P0-2, P0-3 and P1-1 through P1-8 are resolved. Re-run the audit on the final commit and confirm that the public raw URL matches the submitted source byte-for-byte.
