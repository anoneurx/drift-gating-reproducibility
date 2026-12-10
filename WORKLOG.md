# WORKLOG

## 2026-12-08 - Orient (no paper edits yet)
- Loaded available skills (opencode, report); `tos-paper-completion` skill not found in environment and no SKILL.md/references files in repo. Proceeding by user's stated Golden Rules.
- Read STATUS.md, README.md, claims_to_sources.csv (175 rows), REVIEW_Q1_AUDIT.md, ISSUE_BOARD.md, main_template.tex (article, canonical), main_acmart_template.tex (acmart/TOS).
- Git working tree has user/uncommitted changes (templates, noise_floor_results.tex, check_paper_numbers.py, supplement pdf, etc.). Will not revert/overwrite.
- Key finding: acmart template already contains partial HAP/P1-P7 framing ("six-step... P1-P6 + optional P7"); article template (canonical per STATUS) is still "Reproducible Headroom Study" framing with no P1-P7 labels.
- Key finding: title/contribution reframing (Phase 1 tasks 1-2) requires changing title/contributions => rule 10 requires STOP+ask before doing.
- Next: ask user for decision on title/contribution reframing scope (article template vs acmart vs both) and confirm TOS target formatting; then execute Phase 1 task 1.

## 2026-12-09 - Session: T1-T11 task list (methodology framing, HAP P1-P7)
Skill read: /home/kashie/Sem 5/AGENT SKILLS/tos-paper-completion/SKILL.md + references/ (found outside repo).

### T1 plan - equivalence analysis fix (box 30-45 min; no new experiments) [PRE-STATED before running]
1. New script reproduction/pathA_study/tost_controllers.py (replaces untracked /tmp-era output; old CSV backed up to .bak-20261209).
2. Inputs: results/raw/controllers.csv, results/raw/oracle_policy.csv (policy == S3-FIFO). Merge keys: trace, cap_frac, window. Assert 264 merged rows per controller.
3. delta = MR_controller - MR_S3FIFO (negative = controller better). Margin m = 0.02 (existing pre-stated materiality threshold).
4. Unit: workload family (30). Two statistics, both labelled: (i) family-macro mean (mean of 30 family means); (ii) pair-weighted mean (mean of 264 pairs; same estimand as Table 12 / audit_headroom.py).
5. CI: 95% percentile family-cluster bootstrap, B = 10,000, RNG = default_rng([20261201, controller_index]), controller_index = position in fixed list PRIMARY(19) + POSTHOC(2) + V2(3) (alphabetical inside each group as in audit_headroom.py). S3-FIFO self row removed.
6. Decision rules (pre-stated): pass_non_superiority = ci95_low > -m; pass_non_inferiority = ci95_high < m; pass_equivalence = both.
   NOTE: this uses 95% two-sided CI bounds, i.e. each one-sided test at alpha = 0.025 (conservative vs. 90%-CI TOST at alpha = 0.05). Stated as such.
7. Print pass counts for the 19 primary and the 5 post-hoc/V2 rows separately. Headline = primary 19, family-macro statistic.

### T1 result (2026-12-09): done-verified, commit a8c5a19. Rerun byte-identical. 19/19 non-superiority; 0/19 equivalence.

### T2 plan - number audit (box 60 min; no new experiments)
1. Run python3 check_paper_numbers.py and make verify; record output.
2. Check the listed items: abstract/body 0.0064/0.0065 vs Table 7; Sec 9.3 PH-high Wilcoxon p=0.561 vs "every naive CI excludes zero"; 151/264 scope (all21) vs controller6 live result; unused bib entries in the article build; Table 12 statistic label; leftover "P1-P6"/"six-step".
3. Text-only mismatches: fix in both templates. Numeric disagreements between two sources: log BLOCKED, do not pick a number.
4. Fix missing label sec:hap-protocol (undefined ref found in T1 build).
- T2 sub-check (pre-stated): naive pair-level inference recomputation. New script reproduction/pathA_study/naive_pair_inference.py. For each of 21 controllers (19 primary + 2 post-hoc EW): delta = MR_ctrl - MR_S3FIFO over 264 pairs (merge trace,cap_frac,window). (a) iid pair bootstrap 95% percentile CI of the mean, B=10,000, default_rng([20261201,k]); (b) two-sided Wilcoxon signed-rank on 264 pair deltas (zero_method='wilcox'). Purpose: verify text numbers in Sec 9.2 "Without P5" item. Recorded text values: Bandit-UCB +0.0091 [+0.0011,+0.0181] p=0.0081; PH-high +0.0166 [+0.0077,+0.0268] p=0.561. Original seed unknown -> CI may differ in 4th decimal; Wilcoxon p is deterministic and must match.
### T2 result: done-verified. checker OVERALL OK; make verify 15/15; both builds 0 undefined refs. No BLOCKED numeric disagreements (all mismatches had one source of truth).

### T3 plan - formal propositions (box 60-90 min; no compute)
1. Add subsection "Formal properties" to Sec 4 (Mathematical Model) in both templates: Prop 1 (independent replay bounds state-carrying execution in neither direction; C=2 example 6 vs 5 and C=6 example 39 vs 63 from tests/validate_oracle_bound.cpp), Prop 2 (break-even for DP minimizer, exchange-argument proof; example C=6: 39 vs 43 at c=C=6), Prop 3 (beam value = achievable lower bound; "what is not claimed" list).
2. Verify example numbers by running make test (done: 7/7 oracle-bound PASS) and hand-trace the C=2 example.
3. Article template: add amsthm + proposition env. Build both.
### T3 result: done-verified. make test PASS; both builds clean; examples only from tests/validate_oracle_bound.cpp.

### T4 plan - Naive vs HAP table (box 45 min; no compute)
One table in Sec 9.2 (sec:res_naive), 5 rows (oracle as bound; no noise correction; all gap to switching; iid vs family-cluster CI; live vs replay). Each cell value copied from an existing output file (headroom_split.md, noise_floor_results.tex/noise_floor.csv, state_aware_summary.json, naive_pair_inference.csv, table_h2.tex, tost_controllers_vs_s3fifo.csv, live_oracle.csv, state_aware.csv). No new numbers. acmart only if article lacks Sec 9.2.
### T4 result: done-verified (acmart build clean; 0 undefined refs).

### T5 plan - planted control (box 90 min compute cap)
Spec pre-stated in PLANTED_CONTROL_SPEC.md and committed BEFORE generating/running any planted trace. Smoke test of simulator I/O used a uniform-random throwaway trace only (not the planted design). Est. compute: 36 traces x ~10 s = ~6 min.

### T6 progress: moved LOFO / shadow ablation / microbenchmarks to supplement (S4, S13, S14); added confirmatory-vs-exploratory paragraph with commit dates; inline "(exploratory)" tags.
- FINDING (BLOCKED, needs user): protocol ab5841c lists 17 controllers; Bandit-UCB/EpsGreedy were added and run 2026-12-04 (CHANGELOG line 9; first committed controllers.csv d1bcb6e has 17). Manuscript says "19 pre-specified but unregistered" -> factually 17 pre-specified + 2 post-hoc bandits. Not rewritten (headline/Holm-family change).

### T7: BLOCKED. LOFO static baseline needs per-policy prefix and 90%-suffix MR for all modern6 policies; n13_select_dont_switch.csv only stores selected/S3-FIFO/CAR suffix MR and no raw file has per-window per-policy misses. Needs new simulation (extend N13 runner). P7 stays exploratory; family-cluster CI already present (n13_summary.json: +0.0056 [0.0013,0.0106]).

### T8 sub-check plan (pre-stated, exploratory): modern6 controller pool
Apply the identical T1 rule (tost_controllers.py, same seeds/B/margin) to results/raw/controllers_modern6.csv (S3-FIFO baseline from the same file's S3-FIFO controller rows? -> NO: use oracle_policy.csv S3-FIFO as in T1, since S3-FIFO static is pool-independent). Report non-superiority / equivalence counts for the 19 (17+2) and post-hoc rows. Exploratory; added to Limitations only.
### T5 result: done-verified (criteria pre-stated; PC1 FAILED and reported). Compute ~7 min.

### T8 plan - validity & scope text (box 45 min; text/labels only)
1. Abstract: <=200 words, <=4 numeric tokens; drop all21 151/264 and the exploratory beam value from the headline; use controller6 89/264 and the non-superiority result (both labelled exploratory in body); mention planted-control limit and "no upper bound".
2. Contributions: add Propositions bullet; case-study bullet uses controller6; add planted control.
3. Limitations: rewrite as an enumerated list covering every Q1 risk in the task list, each "fixed" or "listed", incl. modern6 status (controllers WERE rerun on modern6: exploratory result equivalence 19/19) and the Bandit pre-specification issue.
4. Conclusion: make consistent; remove all21-only and beam-only headline phrasing.
5. Verify: word/number count script; build; check_paper_numbers.

## 2026-12-09 - Revision session (REVISION_PLAN.md), user away; blanket go-ahead given
### T1 result: done-verified, commit 2b8a296. 17 primary (protocol ab5841c) + 4 post hoc. All CIs byte-identical (frozen seed labels); only Holm families/labels changed. make verify 15/15.

### T2 plan - libCacheSim cross-check of all 21 policies with a MATCHED measurement [PRE-STATED before running]
Finding: reproduction/run_libcachesim_14policy_val.py compared our post-warm-up miss ratio with libCacheSim's
whole-trace miss ratio (cold misses included). That is not a like-for-like comparison.
Matched measurement: eval_mr_lcs = (MR_full*N - MR_prefix*N_warm)/(N - N_warm), N_warm = min(100000, floor(0.1N)),
MR_prefix from `cachesim -n N_warm`. Exact for deterministic policies (cache state at the boundary is identical).
cachesim prints 4 decimals -> eval-MR resolution ~ 6e-5.
- libCacheSim: ~/libCacheSim commit 9fb64ef, _build/bin/cachesim, --ignore-obj-size=true, txt trace.
- Traces: prog_bfs_s101, prog_btree_s101, prog_hashjoin_s101 (as before) + sqlite_oltp_scan_s101, pdl_msr, fiu_homes_test.
- Capacities: 1%, 5%, 10% WSS (C exactly as in oracle_policy.csv).
- Policies: core 7 (LRU, FIFO, ARC, SIEVE, 2Q, CAR, S3-FIFO) + the 14 with an lcs equivalent (CLOCK, CLOCK-Pro, LFU-A->lfuda, MRU, LIRS, LeCaR, CACHEUS, W-TinyLFU->wtinyLFU, LHD).
- S3-FIFO primary params = S3-FIFO paper semantics (= ours): small-size-ratio=0.10, ghost-size-ratio=0.90, move-to-main-threshold=1. libCacheSim default (threshold=2) reported as sensitivity.
- Known structural difference stated in advance: libCacheSim "2q" is documented in its source as "20% Ain + ARC", not classic 2Q -> 2Q mismatch is expected and will be reported as not-comparable if large.
- Verdict per (policy, trace, C): PASS if |diff| <= 0.001 (same threshold as before). Per policy: "matches" if PASS on all configs that ran.
- Report as-is in paper (Sec 6) and supplement; old unmatched CSV kept, not deleted.
- Randomised policies (LeCaR, CACHEUS, LHD, W-TinyLFU) may differ by RNG; reported but threshold applied anyway.

### T3 plan - modern6 state-aware beam search [PRE-STATED]
Exploratory on the 88-trace corpus (D1 in REVISION_PLAN.md). Same config as controller6: W=50k, 264 primary pairs,
B in {1,4}, beta in {0,1} -> results/raw/state_aware_modern6.csv; beta in {0.05,0.10,0.25} -> state_aware_mid_modern6.csv.
Code change: --state-pools option only (default unchanged); regression check = one controller6 pair reproduces existing row.
Analysis = analyze_state_aware.py logic (pair-weighted gain vs per-pair best static in pool, family-cluster CI, seed 20261201).
Reported side by side with controller6 whatever the outcome.
### T3 result: done-verified. modern6 B=4: beta=0 gain 0.0031 [0.0011,0.0059], 12/264 pairs, 4/90 groups; beta=1 0.0014 [0.0000,0.0035], 5/264, 1/90.
Live vs replay (beta=0): worse 100, better 33, tied 131. Old pools' summary rows byte-identical. First run crashed (binary rebuilt mid-run; PermissionError) -> rerun from scratch; mid-cost run used post-rebuild binary (stateaware code unchanged).
### 2026-12-09 session restart: background jobs were killed when the previous session ended.
- Fetch resumed (existing prefixes reused; seeded order => identical selection). Jobs now launched with setsid nohup.
- T2 DEVIATION: libCacheSim `lfuda` timeout lowered 1800 s -> 300 s (it did not finish 30,000-request prefixes within 1800 s in the first attempt). Reported as LCS_ERR:timeout.
- Planted v2 rerun from scratch (no partial outputs had been written).
### T2 result (matched-span libCacheSim, 6 traces x 3 capacities): reported as-is
PASS 18/18: LRU, FIFO, ARC, SIEVE, 2Q, CLOCK, MRU. S3-FIFO (paper params) 13/18: lcs gives MR 1.000 at C=10,11 (no hits;
cause not investigated), bfs 5% 0.0044, fiu_homes 5% 0.0121 / 10% 0.0074. CAR 2/18 (max 0.052). LFU-A 3/13 (+5 timeouts).
LIRS 3/18, CLOCK-Pro 3/18, CACHEUS 2/18, W-TinyLFU 2/18, LHD 0/18, LeCaR 12/18 (randomised).
Earlier 14-policy check (unmatched span) had wrongly failed CLOCK and MRU.
### T3b plan (exploratory, decided after seeing T2): modern5 = modern6 minus CAR; state-aware beam on 88 corpus, same config as T3.
Built to a separate binary src/pathA_sim_m5 (running jobs use src/pathA_sim). Reported as sensitivity only.
### T5b scheduling (no change to computations): held-out runner split into PHASE=primary (all --modern6; stateaware modern6; P3) and
PHASE=secondary (controllers controller6; stateaware controller6) so HC1-HC5 inputs finish first. Per-pair cache in results/holdout/raw/pairs{,_secondary}/.
Reason: ~half of held-out traces have WSS > 1M (C up to ~500k); single-pass cost 40-60 min/pair. Machine rebooted ~18:25 (uptime), which killed earlier jobs.
### T3b result (exploratory): modern5 B=4 beta=0 0.0030 [0.0009,0.0059] 11/264, 3/90; beta=1 0.0013 [0.0000,0.0034] 5/264, 1/90; live worse 83 / better 38 / tied 143.
### T6 result (planted v2, pre-stated): PV1 PASS 18/18 (all AD); PV3 PASS (negatives 0 at W=50k; W=10k one neg P1=0.026, P6=0); PV2 not evaluable in modern6 (empty set); all21 PV2 set 12, P2<0.02 on 12/12.
Unplanned: AB K>=3: P6 0.079-0.127 while g_true<0.02 and P1<0.02 (18/18). Diagnostic (one trace, AB K3 C1000 s0): beam = 2Q on A, SIEVE on B (live 0.372 vs best static 0.477); spec ground truth chose B:ARC by replay misses. Reported as replay understating achievable gain.
### 2026-12-09 21:40: jobs killed again by session teardown (no reboot). /tmp (437 MB) had filled at 21:00 -> 12 pair failures (not cached; rerun).
Now: temp files on /home/kashie/claude_work; jobs run as systemd user units holdout-pipeline.service and t7-claims.service (Linger=yes).
Held-out primary: 109/159 pairs cached before relaunch.
### T7 ops: first T7 service OOM-killed (24.7 GB peak; libCacheSim memory ~2 GB per 1M requests on near-unique-object traces). Re-queued to start after holdout-pipeline, MemoryMax=24G, 2 workers. No setting changed.
### T7 ops 2026-12-10: switched libCacheSim input to oracleGeneralBin (txt reader >8 GB/run; binary 0.18 GB). Same IDs/order; no analysis change. 3 workers.
### T5c result (pre-registered, official run on 159/159 validated pairs): HC1-HC5 all SUPPORTED.
HC1 live-replay +0.0084 [0.0051,0.0118] (130 worse/10 better/19 tied); HC2 beam 0.0039 [0.0014,0.0074], 9/159 >=0.02;
HC3 17/17 non-sup, 17/17 equivalence, largest compat. improvement 0.0018; HC4 T 57.5% S 30.2%, T-S 0.0025 [0.0006,0.0046]; HC5 0/159.
S2 beta=1: HC1 not supported (-0.0003 [-0.0010,0.0000]); HC2 0.0011. Beam MR 0.5382 < replay 0.5394 (replay understates achievable).
Superseded: first analysis at 02:45 used 6 incomplete pairs (see DEVIATIONS.md).
### T7 result (pre-registered S3; libCacheSim oracleGeneralBin; 636/636 configs): LeCaR-LRU -0.0044 [-0.0083,-0.0020]; CACHEUS-LRU -0.0113 [-0.0185,-0.0052] (median -0.0001);
LeCaR-ARC +0.0149 [0.0095,0.0206]; CACHEUS-ARC +0.0079 [0.0022,0.0126]. Naive and cluster CIs agree in sign.

## 2026-12-10 12:3x PKT — held-out secondary phase complete
- holdout-secondary (systemd user unit, restarted 10:28 after power cut) finished 148/148 new pairs; aggregated; validate_pairs: 315 files, 0 incomplete.
- analyze_holdout: HC1-HC5 (modern6) unchanged, all supported. S1 (controller6): HC1, HC2, HC3 (non-superiority) hold; equivalence 0/17 (all controllers reliably worse than S3-FIFO); HC4 NOT supported (T-S CI [-0.0005, 0.0058]). Reported as-is in sec:holdout; synthesis point (iii) qualified.
- PLACEHOLDER-S1 filled; README key-results row 1 filled. Backups: main_acmart_template.tex.bak-20261210-s1, README.md.bak-20261210-s1.

## 2026-12-10 14:3x-14:45 PKT — Phase 2 runs
- fetch-sizes finished: 53/53 sized prefixes (traces_holdout_sized/, gitignored); lengths match the ID files, no zero sizes.
- Redis study: code check of 64 finished pairs (scratch copy of the locked analysis) found calibration overshoot when the warm-up + 2W prefix has < C distinct keys. Fixed (prefix extended to >= 1.25*C distinct keys), 5 affected finished pairs superseded, 98 pairs rerunning via phase2-pipeline. DEVIATIONS 2026-12-10c; commit f01cd40.
- Added run_published_claims2_sized.py (addendum C secondary, which run_published_claims2.py lacked); settings fixed before running (DEVIATIONS); unit phase2b runs it after phase2-pipeline. Commit cb2ae20.
- bytesim timing: 24 s (msr_prxy_1, f=0.05), 3 min (twitter cluster39, f=0.10, beam 4).

## 2026-12-10 16:45-20:15 PKT — Phase 2 results and write-up
- Redis 159/159; one pair (cloudphysics w51 0.05) failed the registered calibration criterion -> window-rounding fix, rerun (DEVIATIONS 2026-12-10d). RS1-RS4 supported. Overhead bench done.
- Remaining jobs run in parallel (bytesim 4 workers, claims2 2, claims2-sized 2) at user request; 0 failures.
- Bytes: BH1, BH2 supported; exploratory floored gain added (beam pruned the static path on 50 pairs).
- Claims2: P5 flips SIEVE-ARC on byte MR (naive excludes 0, cluster does not).
- Paper: new sec:realsystem (Redis + bytes, tab:realsystem), tab:published2 + paragraph, abstract/contributions/discussion/limitations/conclusion updated (methodology framing per user). Supplement S-sec:supp-realsystem (4 tables generated from JSON). check_paper_numbers: 17 JSON-derived checks. Gate: 0 undefined refs, verify 15/15, OVERALL OK; 33 pp main, 12 pp supplement.

## 2026-12-10 night — final polish
- Trimmed main paper 33 -> 30 pp: phase6 drift-metric analysis (exploratory), H1-by-source table, cost-sweep table and (previously unreferenced) Pareto figure moved to the supplement; main text keeps summaries and points to S-sec:supp-drift, S-tab:h1, S-tab:sweep, S-fig:pareto. No numbers changed. Gate: 0 undefined refs (main + supplement), verify 15/15, check_paper_numbers OVERALL OK.
- Cover letter drafted at submission/cover_letter.md (not committed).

## 2026-12-10 night — supervisor review fixes
- S3-FIFO 13/18: all 5 differences traced (tests/external_validation/s3fifo_diff_diagnosis.py) to libCacheSim choices (tiny-small-queue admission refusal; promotion without main eviction; fill-main-first). HC3 vs libCacheSim S3-FIFO: 17/17 non-superior even at 0.005 (exploratory).
- Found: all21 CACHEUS == LRU on 264/264 pairs (identical weight updates). Disclosed in paper/S7.
- Margin sensitivity (exploratory): all decisions hold at 0.01; at 0.005 HC2, P6 byte and RS4 fail. Reported.
- P6 fallback alignment in byte study (0.0034 [0.0018,0.0055]); BH2 registered value kept.
- Pool table (tab:pools) in main; Holm vs family-macro sentence; softened P5 and abstract; "pre-specified" wording; methodology refs (Georges 2007, Kalibera & Jones 2013, Hoefler & Belli 2015); few-clusters and lower-bound limitations.
- Supplement: stale table copies replaced; S6 empty column removed; S7 rewritten; complexity corrected; S13/S15 layout; verbatim wrap.
- Clean clone (fresh shallow clone of 523ea63): all documented steps succeed; stale noise-floor values found and regenerated; generator fixed.
- Main 31 pp, supplement 13 pp; gate: 0 undefined, verify 15/15, check_paper_numbers OK.
