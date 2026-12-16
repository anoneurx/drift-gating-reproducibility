# HAP revision: Stages 2–5 (plus a Stage 1 correction)

Source of every number: `drift_gating_latex_source/main_acmart_template.tex` (built as `main_acmart.tex`, 32 pp., text pp. 1–29) and `supplement/supplement.tex` (17 pp.).
- "Reported" means the number is in the paper.
- "Derived" means a count or pass/fail I got by comparing a reported CI bound with a margin. No new runs were done.
- None of these edits have been applied to the .tex files.

---

## Stage 1 correction

Built section numbers are: planted controls §12, held-out §13, Redis/bytes §14, published claims §15. In Stage 1, replace:
- item 1: "(Sections 4, 9, 10)" → "(Sections 4, 12–14)"
- item 4: "(Section 9)" → "(Section 13)"
- item 4: "(Sections 10–11)" → "(Sections 14–15)"

---

# STAGE 2: Restructure to keep the protocol central

## 2.1 Proposed outline (acmsmall pages; the current text runs pp. 1–29)

The target is about 14 pages, half the current text.

| New § | Title | Content (from old §) | Target pp. | Old pp. |
|---|---|---|---|---|
| 1 | Introduction | Old §1, tightened; Stage 1 contributions; kernel disclosure | 1.25 | 2 |
| 2 | Background and positioning | Old §2 compressed; Stage 1 "Novelty and positioning" | 0.75 | 1 |
| 3 | Replay vs. state-carrying execution | Definitions (old 3.1); the DP in five lines, credited to [herbsterwarmuth]; Prop. 4.1 with the C=2 counterexample; Props. 4.2 and 4.3 stated without proof; "What is not claimed" | 1.5 | 3 |
| 4 | The Headroom Audit Protocol | Fig. 1, Table 1, practitioner rules (old 3.2–3.3); margin choice, stating that δ = 0.02 is lenient | 2.25 | 3 |
| 5 | Evaluation design | The three corpora (case study with kernels disclosed; held-out; Redis/bytes); pools; a 10-line summary of implementation status; a pre-specification status table (what was fixed when, and where) | 1.25 | 4 |
| 6 | Does HAP find known headroom? Planted controls | Old §12: v1 failure stated first, then v2 (PV1/PV3 pass, PV2 not evaluable, the unplanned understatement finding) | 1.25 | 1.5 |
| 7 | Confirmatory held-out study | Old §13, including Table 10, the margin-sensitivity table (Stage 3) and the reworded outcome language | 1.75 | 2 |
| 8 | Transfer: Redis and byte capacities | Old §14 with Table 11 | 1.25 | 1.5 |
| 9 | What each step changes: exploratory case study | Old §8.2–8.3 merged into one step-ablation table (2.4 below); headroom decomposition table (old Table 6); H3 failure paragraph (2.3) | 1.5 | 9 |
| 10 | Applying P5 to published claims | Old §15: keep Table 13 (S3-FIFO/SIEVE, with the borderline verdict); LeCaR/CACHEUS table becomes one sentence and moves to the supplement | 0.5 | 1 |
| 11 | Threats to validity | Table (Stage 3) | 0.75 | 1.5 |
| 12 | Conclusion and artifact | Old §17 | 0.25 | 0.5 |
| | **Total** | | **≈14.25** | ≈29 |

## 2.2 What moves to the supplement and what stays

**Moves to the supplement** (each keeps at most one sentence and a pointer in the main text):

| Old location | Item | One-sentence residue in main text |
|---|---|---|
| §4.1 | Proofs of Props. 4.2 and 4.3; the C=6 break-even example | "Proofs in Supplement S-x." |
| §4 | Full break-even derivation (Eq. 3 and the numeric example) | None |
| §5 | Full controller list with budgets (CUSUM h, PH λ, ADWIN δ, Periodic, Random); shadow sampling parameters; four shadow ablations; ContShadow-21 | "17 pre-specified epoch-based controllers from five trigger families (7 effective units)" |
| §5, §8.4 | **Calibrated transition costs** (1,320 observations, p90 scenario) | None |
| §5, §8.4 | **Idealized parallel policy-local state** | None |
| §5 | Normalized-cost range details (β grid) | Main text keeps β ∈ {0, 1} as endpoints |
| §6 | LD_PRELOAD interposition details; oracleGeneral conversion | None |
| §7 | libCacheSim S3-FIFO and CAR diagnoses; CACHEUS degeneracy detail; second-implementation table; counterexample Table 3 | A summary table: policy, libCacheSim pass count, pool membership. Disclose CACHEUS = LRU in one sentence |
| §8.1 | Noise-floor figure and table detail | The two corrected values (0.0023 / 0.0022) |
| §8.4 | **Trace-only drift metrics** | None |
| §8.4 | **Corpus-skew split** | One sentence: the kernels attenuate headroom (oracle 0.0002 vs. 0.0020; beam 0.0015 vs. 0.0072) |
| §8.4 | Capacity scaling 25–50% WSS; full per-pool state-aware text (keep a condensed Table 7: controller6 and modern6 only); all21 details; P7 prefix selector numbers | P7 in two sentences |
| §9 | Wilcoxon/rank-biserial details; Table 9 (H2); post-hoc controller rows; effective-unit discussion | Table 8 keeps only the held-out column plus the case-study modern6 column |
| §10 | Window/cost sensitivity sweep | One sentence |
| §11 | **Controller failure modes** (shadow accuracy 45.1% / 52.8%) | One sentence in Discussion |
| §15 | LeCaR/CACHEUS Table 12 | One sentence |
| §16 | Belady MIN discussion | One row in the threats table |

**Stays in the main text:**
- Fig. 1 and Table 1 (the protocol)
- Prop. 4.1 with the C=2 counterexample
- Props. 4.2 and 4.3 (statements only)
- Planted v1 and v2
- Held-out Table 10 and margin table
- Redis/bytes Table 11
- Headroom decomposition (old Table 6)
- Step-ablation table (replaces old Tables 5 and the §8.3 bullets)
- H3 failure paragraph
- Table 13 (published S3-FIFO/SIEVE claims)
- Threats table
- Reproducibility statement

## 2.3 The failed H3 screening, back in the main text (new §9)

**OLD** (§10 end, line in template "Exploratory LOFO feature screening (moved to the supplement)"):
> **Exploratory LOFO feature screening (moved to the supplement).** A separate leave-one-family-out screen of trace features did not give a useful binary classifier of zero-cost headroom ($F_1=0.125$); details are in Supplement Section S-sec:h3_supp.

**NEW:**
> **H3 failed: trace features did not predict headroom.** H3 asked whether features computed from the reference sequence alone could tell, for a workload family not seen in training, whether a trace has zero-cost headroom ($g(0)\ge 0.005$, true for 13 of the 88 traces). Under leave-one-family-out evaluation, an 11-feature logistic model ranked traces well (AUC 0.927, PR-AUC 0.573) but classified them poorly. At threshold 0.50 it found 1 of the 13 positive traces (TP = 1, FP = 2, FN = 12, TN = 73; $F_1 = 0.125$, balanced accuracy 0.525). Its accuracy was below the 0.852 obtained by always predicting "no headroom". When the real-application family was held out (2 positive, 8 negative traces), AUC was 0.625 and recall 0%. A single feature, `window_reuse_cv`, had a higher PR-AUC (0.643) than the full model. We found no way to predict switching headroom from trace features. An analyst who needs the answer has to measure it with P1–P6.

Note: the manuscript is inconsistent about H3's status (see Open items, item 1).

## 2.4 §8.2 "naive evaluation" reframed as a step ablation

I chose the ablation framing over tying each naive practice to a published paper. Attributing a practice to a specific paper needs a citation you have verified; the ablation needs none and tests HAP's own claim that every step matters. If you later find verified examples, add them as one sentence per row (search terms below).

**OLD** (§8.2 heading and first paragraph):
> **Naive Evaluation vs. HAP (Exploratory).** The naive reading below is a composite of common practices that we constructed for contrast, not a reconstruction of any single published study. A naive evaluation---treating independent-replay DP as a universal bound, omitting noise-floor calibration, attributing all gains over $p_{\text{glob}}^*$ to switching, and using i.i.d. confidence intervals---would overstate switching opportunity. Under HAP: (i) … (iii) …

The OLD Table 5 had the columns "Naive step / Naive reading / HAP reading / Source file". The OLD §8.3 "Component Ablation (P3, P4, P5)" bullets are merged into the new subsection.

**NEW:**
> **What Each Step Changes: a Step Ablation (Exploratory).** To check that every HAP step is needed, we remove one step at a time and record the conclusion an analyst would reach on the same data without it. This is an ablation of HAP's own steps, not a reconstruction of any published evaluation. Table 5 gives one row per step.
> - Removing P2 or P6 changes the sign or the size of the switching conclusion.
> - Removing P4 changes what the gain is attributed to.
> - Removing P5 changes the inferential verdict on all 17 pre-specified controllers.
> - Removing P3 barely changes the case-study estimate (0.0025 to 0.0023), but it matters elsewhere. On planted negative controls at $W = 5{,}000$, P1 exceeds 0.02 on 6 of 12 traces with no phase change. On Redis, a pool that holds the same policy twice shows an apparent gain of 0.0012, against the replay oracle's 0.0016.
>
> One step therefore does little on one corpus and much on another, which is why HAP keeps all of them.

**NEW Table 5: "Conclusion reached with and without each HAP step (same data; no new runs)."**

| Step removed | Conclusion without the step | Conclusion with the step | Decision changes? |
|---|---|---|---|
| P2 (live audit) | Zero-cost replay schedule reaches 0.5100 (case study, controller6) / 0.5394 (held-out) | Live execution gives 0.5110 / 0.5478, worse than the per-pair best static policy (0.5107 / 0.5422); live worse on 89/264 / 130/159 pairs | Yes: switching appears to gain, but its schedule loses to static |
| P6 (state-aware search) | Within-trace switching headroom is 0.0008 (controller6, Table 6); held-out, 1 pair ≥ 0.02; planted (A,B), K ≥ 3: P1 < 0.02 on all 18 | Achievable 0.0033 [0.0010, 0.0064]; held-out 9 pairs ≥ 0.02; planted 0.079–0.127 | Yes: replay understates achievable gain |
| P3 (noise floor) | Case study: 0.0025 is signal. Planted negatives at W = 5k: 6/12 "detect" gain. Redis: oracle gain 0.0016 | Corrected 0.0023 / 0.0022; P3 flags small windows; same-policy pool gives 0.0012 | Case study: no. Small windows and Redis: yes |
| P4 (decomposition) | Gap over global best static, 0.0089 (all21) / 0.0090 (held-out), is all switching gain | Within-trace switching is 0.00168 (18.8%) / 0.0027 (30.2%); per-trace static choice 69.4% / 57.5% | Yes: what the gain is attributed to |
| P5 (cluster inference) | 17/17 controllers reliably worse than S3-FIFO (pair-level CI excludes 0); SIEVE beats ARC on byte MR (pair CI [−0.0186, −0.0011]) | 0/17 family-cluster CIs exclude 0; SIEVE vs. ARC not shown (trace-cluster CI [−0.0238, 0.0029]) | Yes, in both cases |

---

# STAGE 3: Statistical and methodological hardening (text only)

## 3.1 Margin sensitivity: main-text paragraph (new §7, replaces "Margins" in §16)

**OLD** (§16, "Margins." paragraph):
> **Margins.** The margin $\delta=0.02$ was fixed before any held-out, Redis or object-size data were seen; in the case study it exceeds the gap between the best and second-best static policy on 98.9% of pairs. Because observed gains lie far below it, the margin-based decisions are easy to pass, … at $\delta=0.005$, HC2 and the P6 byte gain fail, and the Redis same-policy noise reaches the margin on 5.7% of pairs, above RS4's 5% allowance.

**NEW:**
> **Margin sensitivity.** The margin $\delta = 0.02$ was fixed before any held-out, Redis or object-size data were seen, but it is lenient. In the case study it exceeds the gap between the best and second-best static policy on 98.9% of pairs, and every average achievable gain we report lies far below it. A decision that passes at $\delta = 0.02$ therefore says little by itself.
>
> Table X repeats every margin-based decision at $\delta = 0.01$ and $\delta = 0.005$, using confidence bounds already reported (exploratory; `results/exploratory_margin_sensitivity.json`).
> - At $\delta = 0.01$, every held-out, Redis and byte-capacity decision is unchanged. All 17 held-out controllers remain equivalent to static S3-FIFO (largest upper bound 0.0093).
> - At $\delta = 0.005$, three decisions fail: HC2 (upper bound 0.0074), the P6 byte gain (0.0055), and RS4 (same-policy noise reaches the margin on 5.7% of pairs, above the 5% allowance). No held-out controller is then equivalent to S3-FIFO.
> - In the case-study modern6 pool, no controller is non-superior at $\delta = 0.005$ (lower bounds −0.0067 to −0.0100), so controller improvements of that size cannot be excluded there.
>
> The held-out non-superiority decisions (smallest lower bound −0.0018) hold at all three margins. Readers who consider a 0.005 miss-ratio change material should read our "no material headroom" conclusions as not established at that margin.

**Table X plan: "Margin-based decisions at δ = 0.02, 0.01, 0.005."** R = reported in the paper; D = derived by comparing a reported bound with δ.

| Decision | Bound used | δ = 0.02 | δ = 0.01 | δ = 0.005 | R/D |
|---|---|---|---|---|---|
| HC2: held-out beam gain, upper CI < δ | 0.0074 | met | met | **not met** | R |
| HC3: held-out non-superiority, 17 controllers | smallest lower bound −0.0018 | 17/17 | 17/17 | 17/17 | D (Table 8) |
| HC3 secondary: held-out equivalence | largest upper bound 0.0093 | 17/17 | 17/17 | **0/17** | D (Table 8) |
| HC5: control pairs reaching δ | max P1 gain 0.0008 | 0/159 | 0/159 | 0/159 | D |
| RS3: Redis live-switch gain, upper CI < δ | −0.0012 | met | met | met | D |
| RS4: same-policy noise ≥ δ on ≤ 5% of pairs | max 0.0072 | 0/159 | 0/159 | **5.7%: not met** | R (0.005); D (0.01) |
| BH2 (P6, fallback): byte gain upper CI < δ | 0.0055 | met | met | **not met** | R |
| BH2 (raw beam, as registered) | 0.0045 | met | met | met | D |
| Case study controller6: non-superiority (family-macro) | largest compatible improvement 0.0027 | 17/17 | 17/17 | 17/17 | D |
| Case study modern6: non-superiority (family-macro) | lower bounds −0.0067 to −0.0100 | 17/17 | 16/17 + 1 at boundary (ContShadow −0.0100) | **0/17** | D (Table 8) |
| Case study modern6: equivalence | uppers ≤ 0.0054; lowers ≥ −0.0100 | 17/17 | 16/17 + 1 at boundary | **0/17** | D (Table 8) |
| libCacheSim-S3-FIFO baseline, held-out non-superiority | — | 17/17 | 17/17 | 17/17 | R (exploratory) |
| Pairs with achievable gain ≥ δ (held-out) | — | 9/159 | TODO | TODO | Count not reported |
| H1 groups clearing δ (case study) | — | 0/90 (c = C) | TODO | TODO | Count not reported |

## 3.2 "All hypotheses held": rewording

**OLD** (§13): "**Results.** All five confirmatory hypotheses are supported (Table 10)."

**NEW:**
> **Results.** The outcomes met all five pre-specified decision rules (Table 10). This confirms less than the count suggests, for three reasons.
> 1. The held-out traces were drawn from the same public collection (the CMU PDL cacheDatasets collection distributed with libCacheSim) as the 12 FIU and 6 PDL traces of the case study, and from some of the same sources (MSR, Twitter). No file was reused, but the study tests whether the case-study findings replicate on new traces from that collection, not on an independent population.
> 2. The direction of every hypothesis was known from the exploratory case study before HC1–HC5 were written. They are replications of observed effects, not new predictions.
> 3. Three of the five rules (HC2, HC3, HC5) compare against $\delta = 0.02$, which is lenient. HC2 is not met at $\delta = 0.005$ (Table X).

**OLD** (Table 10 and Table 11, column "Outcome", every row): `Supported`
**NEW:** `Rule met`. Add to both captions: "'Rule met' means the pre-specified decision rule was satisfied; see Table X for stricter margins."

**OLD** (§14.1): "**Results.** All four pre-specified hypotheses are supported (Table 11)."
**NEW:** "**Results.** The outcomes met all four pre-specified decision rules (Table 11). These analyses were pre-specified after the corpus had been used, and RS4's rule is not met at $\delta = 0.005$."

**OLD** (§14.2): "**Results.** Both hypotheses are supported (Table 11)."
**NEW:** "**Results.** Both pre-specified decision rules were met (Table 11). BH2 is met for the P6 value only at margins of 0.01 or more."

**OLD** (Stage 1 contribution 4): "had outcomes consistent with their decision rules"
**NEW:** "met all five pre-specified decision rules; the traces come from the same public collection as 18 case-study traces, and the expected directions were known from the case study (Section 13)".

**OLD** (§13, opening): "To test the fixed protocol on data it had not touched, …"
**NEW:** "To test the fixed protocol on traces it had not touched (though from the same public collection as 18 of the case-study traces), …"

## 3.3 Corpus description: kernel disclosure

The abstract already contains it (Stage 1).

**OLD** (§1, paragraph 3):
> Because HAP was assembled while analysing a first corpus, we test it twice more on data it had not seen: on synthetic traces with known phase structure, and in a study pre-specified in a public commit before its 53 production traces were downloaded.

**NEW:**
> HAP was assembled while analysing an exploratory corpus of 88 traces. Of these, 60 are page traces of instrumented program kernels that we generated ourselves; only 28 come from real applications or public storage traces. We therefore test HAP twice more on data it had not seen: on synthetic traces with known phase structure, and in a study pre-specified in a public commit before its 53 production traces, none of them self-generated, were downloaded.

**OLD** (§6, first sentence):
> We evaluate 88 traces spanning 30 workload families and four sources (Table 2): (i) 10 real-application page traces captured via LD_PRELOAD (…); (ii) 60 instrumented-program page traces across 15 kernels (…); (iii) 12 public FIU block-I/O traces (…); and (iv) 6 public PDL storage/cache traces (…).

**NEW:**
> The exploratory case study uses 88 traces from 30 workload families (Table 2). Most are not production traces. Sixty (68.2%) are page traces of 15 instrumented program kernels that we wrote and ran ourselves: 0.30M references each, median WSS 3,907, and only 2–5 windows at $W$ = 50k–100k. The remaining 28 are:
> - 10 real-application page traces captured with LD_PRELOAD (SQLite, git, Python ETL; 0.31M–2.29M references);
> - 12 public FIU block-I/O traces;
> - 6 public PDL storage/cache traces.
>
> Both public sets come from the CMU PDL cacheDatasets collection. Because the kernels dominate, the case-study magnitudes are not representative of production workloads, and the kernels attenuate measured headroom (Supplement Table S-corpus-skew). All confirmatory claims rest on the held-out production corpus (Section 13), which contains no kernel traces.

**OLD** (Table 2 caption): "Trace Corpus Summary (88 Traces, 30 Families)"
**NEW:** "Exploratory case-study corpus (88 traces, 30 families; 60 traces are self-generated kernel traces)"

## 3.4 Threats to validity as a table (replaces §16 numbered list)

**OLD:** §16 "Threats to validity & limitations": eight numbered items (Corpus; Policy implementations; Pre-specification; Controller pool; Generality; System impact; Bounds; Statistical power).

**NEW** (heading: "**Threats to validity.** Table 14 lists each threat, the evidence in this paper that addresses it, and what remains."):

| Threat | Evidence in the paper | Residual risk |
|---|---|---|
| Case-study corpus dominated by self-generated kernels (60/88; 2–5 windows each) | Held-out corpus has no kernels; corpus-skew split (kernels attenuate: oracle 0.0002 vs. 0.0020, beam 0.0015 vs. 0.0072) | Case-study magnitudes are not representative; they support only exploratory claims |
| Held-out corpus not independent of case study | File-level exclusion; seeded draw from a snapshot listing | Same collection and partly the same sources as 18 case-study traces; tests replication within one collection |
| Effect directions known before confirmation | Hypotheses and decision rules pushed publicly before download (SWH-archived) | Replication of observed effects, not new predictions |
| Pre-specification, not pre-registration | Public pushes archived in Software Heritage; deviations logged in DEVIATIONS.md | Git history can be rewritten; addendum analyses not blind to the corpus; case-study hypotheses recorded only locally |
| Protocol assembled after seeing case-study data | Commit dates of every exploratory analysis; held-out test of the fixed protocol | Thresholds (δ, the 5% noise allowance) were chosen with knowledge of case-study outcomes |
| Lenient margin δ = 0.02 | Upper CI bounds reported; Table X at 0.01 and 0.005 | At δ = 0.005, HC2, P6 byte gain and RS4 fail; case-study modern6 non-superiority fails |
| Policy implementation fidelity | libCacheSim matched-span check: 7 policies 18/18, S3-FIFO 13/18 (diagnosed); modern5 rerun without CAR | CAR (2/18) in modern6 and LFU-A in controller6 disagree; CACHEUS = LRU; all21 has 7 failing and 5 uncheckable policies |
| Lower bound only; one lossy migration | Prop. 4.3; B = 1 vs. 4 barely differ (0.0030 vs. 0.0033) | Ghost-list-preserving migration, wider search or finer switch points may find more; no upper bound exists |
| Controller class | 17 pre-specified + 4 post-hoc epoch-based controllers; shadow ranking picks the window winner in 45.1% / 52.8% of windows | Tuned or continuously adapting controllers not tested; controllers untuned |
| Unit-size simulation | Redis 8 (P1–P3); size-aware simulator, 5 policies (P1, P2, P6) | Redis policies are sampled approximations; one machine; no end-to-end latency; size fixed at first appearance |
| Statistical dependence and power | Family/trace-cluster bootstrap; Holm; case-study MDE ≈ 0.023; 53 held-out clusters | Within-source dependence remains; the 9-stratum sensitivity is below P5's 20–30 clusters; P4 components not noise-corrected |
| Planted controls are our own designs | v1 failure reported; v2 PV1 and PV3 met | PV2 not evaluable; detection rests on 18 (A,D) traces; ground truth weaker than the achievable optimum |
| Offline reference | Belady MIN gap 0.0868 below per-pair best static (MIN fewer misses on 235/264) | MIN is not a switching bound; reported as a reference only |

---

# STAGE 4: Experiments still needed (planning only; no results)

Ordered by expected effect on acceptance per unit of effort. Effort figures are my estimates, not measurements.

### E1. Pool hygiene: fix or remove CAR, LFU-A and CACHEUS (highest priority, lowest effort)
- **Purpose.** Remove the most visible credibility problem: each six-policy pool contains a policy that fails the third-party check, and the held-out HC4 global best static policy is the failing CAR.
- **Design.** Pre-specify (public commit) three revised pools:
  - modern6′: replace our CAR by a CAR that follows the published pseudocode (the third model in `tests/external_validation/car_diff_diagnosis.py`), or by libCacheSim's;
  - controller6′: replace LFU-A by a policy that passes all 18 configurations (e.g., CLOCK or SIEVE), or fix LFU-A until it passes;
  - all21′: drop CACHEUS or fix its weight updates so the three experts receive different updates, and re-check against libCacheSim.
- **Rerun.** HC1–HC5 on the held-out corpus and the case-study P2/P4/P6 rows. Report the old and new values side by side.
- **Data and code.** Existing traces, simulator, `run_published_claims` pipeline, libCacheSim at commit 9fb64ef.
- **Effort.** 2–4 days, plus compute similar to the original held-out run.
- **What would change the conclusions.**
  - HC4 losing significance in modern6′ (it already fails in held-out controller6).
  - Any controller's lower CI bound dropping below −0.02.
  - The beam's upper CI reaching 0.02.

### E2. Metadata-preserving migration to tighten the lower bound
- **Purpose.** P6's achievable gain is a lower bound for a migration that drops ghost lists. Reviewers will say the bound is loose by construction.
- **Design.** Add migration mechanisms and run P2 and P6 (B = 4, β ∈ {0, 1}) on the held-out corpus:
  - M0: current (resident IDs + coarse counts);
  - M1: M0 plus ghost IDs, transferred as a recency-ordered list into the target policy's ghost structure (S3-FIFO ghost; ARC B1, split by the source policy's recency/frequency class where one exists, else all to B1; 2Q A1out). Pre-specify the mapping per policy pair;
  - M2: full shadow state (every policy kept warm on every reference; switching only changes which policy serves). The paper's idealized parallel-state experiment is a counterfactual with separate resident sets; M2 must instead keep one resident set of size C and use shadow metadata only for ranking and eviction order. Define it precisely before running.
- **Hypothesis to pre-specify.** The M1 or M2 beam gain upper CI stays < δ.
- **Data and code.** `switchTo()`/`load()` extensions in `src/pathA_sim.cpp`; held-out traces.
- **Effort.** 1–2 weeks (per-pair ghost mappings and tests), plus compute about 3× the original P6 run.
- **What would change the conclusions.** M1/M2 gain ≥ δ on average, or many more pairs ≥ δ than the 9/159. Then the "small achievable gain" finding would be an artefact of lossy migration, and the paper's design implication (favour per-workload static selection) would have to be withdrawn or qualified.

### E3. Apply HAP to a real published switching or adaptive system
- **Purpose.** All controllers so far are our own. A reviewer will ask whether HAP changes a conclusion about someone else's switching system.
- **Design.**
  1. Choose one system that switches between or weights whole policies at run time, with public code (candidates to verify via the search terms below).
  2. Run it unmodified, in its own framework, on the held-out corpus.
  3. Apply P2 (compare any replay-based estimate the authors report with live execution), P4, P5 (trace-cluster vs. pair-level CIs) and P6 (achievable gain within its policy pool). Compare against its published claim.
- **Data and code.** The system's public code; held-out traces; possibly a port to libCacheSim.
- **Effort.** 2–4 weeks, depending on the code base.
- **What would change the conclusions.** If the system beats static S3-FIFO by more than δ with a cluster CI below 0, HAP's controller conclusion is class-specific to our controllers and must be restated. If HAP reverses or narrows its published claim, that is the strongest demonstration of HAP's value.
- **Search terms to verify candidates:**
  - "adaptive cache policy switching eBPF page cache"
  - "runtime eviction policy selection Linux kernel"
  - "cache_ext eBPF custom eviction policies"
  - "multi-expert cache replacement open source implementation"
  - "online policy selection shadow cache production CDN"
  - "MGLRU vs LRU switching evaluation"
  - "Darwin CDN cache admission eviction selection"
  - "adaptive policy switching key-value cache evaluation"

### E4. P6 on Redis (both directions on a real system)
- **Purpose.** "Replay understates achievable gain" is shown only in simulation (held-out beam vs. replay; planted v2). Byte capacities show no understatement (raw beam 0.5869 vs. replay 0.5863).
- **Design.**
  1. Run a state-aware beam on Redis by snapshotting server state at window boundaries (RDB dump/restore or forked servers), for allkeys-lru/lfu/random, B = 2–4, β = 0, on a pre-specified subset (e.g., all MSR and Alibaba pairs, where simulated gain concentrates).
  2. Compare the beam's live value with $R_A$ and $S_B$.
- **Hypothesis to pre-specify.** The beam's live miss ratio is below $R_A$ on a pre-stated share of pairs.
- **Effort.** 1–2 weeks (snapshot tooling, run-time cost).
- **What would change the conclusions.** If the beam never beats $R_A$ on Redis, "both directions" must be restricted to simulation in the abstract. If it does, the claim gains its strongest support.

### E5. Exact state-carrying optimum on short traces
- **Purpose.** Quantify how much the beam prunes; this partially answers "no upper bound".
- **Design.** For pairs with $P^T$ small (the case-study kernels have only 2–5 windows; with P = 6, $6^5 = 7{,}776$ schedules), enumerate all window-boundary schedules under mechanism M and compute $G^*_{\mathcal{M}}$ exactly. Report the gap $G^*_{\mathcal{M}} - \hat g$ for B = 1 and 4. Optionally use B ∈ {16, 64} on held-out MSR pairs.
- **Effort.** 2–3 days.
- **What would change the conclusions.** A large gap would mean P6 values are very loose and would force a much weaker reading of HC2. A near-zero gap lets you state that, for mechanism M on these pairs, the beam is close to the exact optimum.

---

# STAGE 5: Mock review and submission package

## 5.1 Mock referee report

**Summary.** The authors propose HAP, a seven-step protocol for deciding whether discrete policy switching in page/cache replacement beats the best static policy. The evidence comes from:
- an exploratory 88-trace study;
- two planted synthetic controls (one failed);
- a study on 53 production traces, pre-specified in a public git commit;
- follow-ups on Redis 8 and with byte capacities.

The central empirical finding is that independently replaying each policy and taking the best hindsight schedule misjudges what a single state-carrying cache achieves. The protocol is carefully documented, the artifact appears complete, and the honesty about negative and failed results is unusual and welcome.

**Major concerns.**
1. **Novelty.** Each component is standard: offline tracking-the-best-expert DP, cluster bootstrap, Holm, margin-based non-superiority, null controls. That replay ignoring state transfer is optimistic will surprise few cache researchers. The authors must show that the combination yields conclusions practitioners would otherwise get wrong on systems other than their own.
2. **Strength of confirmation.** The held-out traces come from the same collection as part of the case study. The hypotheses' directions were known in advance. Three rules test against δ = 0.02, which the authors' own data show is lenient (it exceeds the best/second-best static gap on 98.9% of pairs). "All hypotheses held" overstates what was tested. A stricter margin or an independent collection is needed.
3. **The lower bound may be loose by construction.** The migration drops ghost lists. The conclusion that achievable switching gain is small may reflect this mechanism rather than switching. A metadata-preserving migration, or an exact optimum on small instances, is needed.
4. **Implementation fidelity of headline pools.** Each six-policy pool contains a policy that fails the third-party check (CAR, LFU-A). The held-out HC4 global best static policy is the failing CAR. CACHEUS reproduces LRU. The authors' mitigation (modern5) addresses CAR for HC4 only.
5. **External validity of the case study and controllers.** 60 of 88 case-study traces are self-generated kernel traces with 2–5 windows. All controllers are the authors' own, untuned and epoch-based. No published switching system is audited with HAP.
6. **"Both directions" is shown only in simulation.** On Redis and byte capacities only overstatement is shown; with byte capacities the beam does not beat the replay value.
7. **Length and focus.** The main text (≈29 pp.) mixes protocol, many exploratory analyses and controller diagnostics. The protocol contribution is hard to find.

**Minor concerns.**
- The abstract rounds 0.0084 and 0.0039 to 0.008 and 0.004.
- H3 is called both exploratory and confirmatory.
- Props. 4.2 and 4.3 are elementary; present them as properties, not results.
- §8.2 "naive evaluation" reads as a straw man without citations.
- Explain why the case-study controller6 and modern6 controller results have opposite signs.
- The 9-stratum sensitivity uses too few clusters to be informative; say so where it is reported, not only in the threats section.
- P4 components are not noise-corrected; label them so in every table.
- The MDE ≈ 0.023 at n = 30 should be stated wherever case-study non-significance is reported.
- Verify the 2026 and arXiv references (EACLOCK, Clock2Q+, S4FIFO, msched, gpu_ext), and the venue/page metadata for each.
- ACM rights fields are placeholders.
- Define "pre-specified" once, early, and use it consistently.

**Recommendation.** Major revision. The protocol is useful and the reporting is exemplary, but the novelty claim must be narrowed. The confirmation must be described accurately or strengthened (stricter margin, independent corpus). The lower-bound concern must be addressed experimentally (metadata-preserving migration or exact optimum on small instances).

## 5.2 Response-to-reviewers template

> **R1.1 (Novelty).** We agree that HAP's components are standard and now say so in the abstract and contributions (§1, §2 "Novelty and positioning"). We no longer claim the DP or Propositions 4.2/4.3 as contributions. The contribution is now stated as (a) evidence that independent replay misjudges achievable headroom in both directions, and (b) a protocol whose validity conditions and decision rules prevent those errors. The new step-ablation table (Table 5) shows that removing P2, P4, P5 or P6 changes a conclusion on the same data. [TODO E3: result of applying HAP to <published system>; state whether HAP changed its published conclusion.]
>
> **R1.2 (Strength of confirmation).** We have replaced "all hypotheses held" with "met all pre-specified decision rules" and state three limits in §13: same collection, known directions, lenient margin. New Table X reports every margin decision at δ = 0.02, 0.01 and 0.005. At 0.005, HC2, the P6 byte gain and RS4 fail, and we say so. [TODO, optional: counts of pairs ≥ 0.01 and ≥ 0.005 for HC2 and H1. TODO, optional: a held-out corpus from a different collection, if one is run.]
>
> **R1.3 (Lower bound loose by construction).** We agree that P6 is a lower bound for one lossy mechanism (Prop. 4.3; threats table). [TODO E2: P2/P6 results under ghost-preserving migration M1 and shared-resident full-shadow M2, with CIs; state whether any upper CI reaches δ.] [TODO E5: exact state-carrying optimum on <n> short pairs; beam gap = <value>.]
>
> **R1.4 (Implementation fidelity).** [TODO E1: reran with CAR following the published pseudocode/libCacheSim, LFU-A replaced by <policy>, CACHEUS <fixed/removed>. Old vs. new values for HC1–HC5 in Table <n>. State any decision that changed.] Until then: the modern5 rerun (no CAR) leaves HC4 supported, and CACHEUS appears only in the all21 sensitivity pool.
>
> **R1.5 (External validity).** The kernel share is now disclosed in the abstract, introduction and Table 2 caption. Confirmatory claims rest only on the held-out production corpus, which has no kernels. [TODO E3 for a published controller.] The controller conclusion is now restricted to "epoch-based controllers with this migration mechanism".
>
> **R1.6 ("Both directions").** The abstract and contributions now claim both directions only for the held-out simulation and planted control. For Redis and byte capacities they claim overstatement only. We also report that the byte-capacity beam does not beat the replay value. [TODO E4: P6 on Redis.]
>
> **R1.7 (Length).** The main text was cut from ≈29 to ≈<n> pages. Calibrated costs, idealized parallel state, drift metrics, corpus skew, controller failure modes, cost/window sweeps and the implementation diagnoses moved to the supplement (list in the cover note). The failed H3 screen moved into the main text.
>
> **Minor.** [One line per item: done / where.]

## 5.3 Cover letter (250 words including salutation and sign-off, counted with `wc -w`)

> Dear Editor,
>
> We submit "Auditing Policy-Switching Headroom in Page Replacement: A Reproducible Evaluation Protocol" for consideration as a methodology article in [JOURNAL].
>
> The gain from switching between cache replacement policies can be estimated by replaying a trace under each policy independently. We show that this estimate can be wrong in both directions: on 53 held-out production traces, executing the replay oracle's schedule in one live cache was worse than replay by 0.0084 miss ratio, while a state-aware search beat the replay value. We propose the Headroom Audit Protocol (HAP), seven steps with validity conditions and decision rules, and release all code, data and analysis scripts.
>
> We want to be precise about the strength of the evidence. The held-out study was pre-specified in a public git commit before its traces were downloaded; it was not registered with an external registry, and its traces come from the same public collection as 18 traces of our exploratory corpus. Follow-up analyses on Redis and with object sizes were pre-specified after that corpus had been used. Our first planted control failed its primary criterion, and one criterion of the second could not be evaluated; both are reported. HAP's achievable gain is a lower bound for one lossy migration mechanism, not an upper bound. Two policies in our pools (CAR, LFU-A) disagree with an independent implementation; we disclose this and report a check without CAR.
>
> The manuscript is not under consideration elsewhere. [Generative-AI disclosure per journal policy.] The authors declare no competing interests.
>
> Sincerely,
> [Corresponding author]

If E1 is done, replace the last sentence of paragraph 3 with the E1 outcome.

## 5.4 Venue-fit checklist (for you to verify; I have not checked any of these)

The source header targets ACM TOS (acmsmall). For each candidate journal:
- [ ] **Quartile.** SJR quartile in the relevant category (Hardware and Architecture / Information Systems / Computer Networks and Communications) and JCR quartile for the current year; note which category you claim.
- [ ] **Scope.** Does the journal publish evaluation-methodology papers, or only new systems? Find two recent methodology or reproducibility papers in it.
- [ ] **Article type.** Is there a "methodology", "experience", or "reproducibility" track, and does it have different length or review rules?
- [ ] **Page or word limit.** Main text and supplement limits, and whether references count. Does ≈14 pp. acmsmall fit?
- [ ] **Supplement policy.** Allowed? Reviewed? Size limit? May the main text cross-reference supplement labels (the `xr` S- labels)?
- [ ] **Blinding.** Single or double blind. If double, anonymize the repository URL, SWH IDs, author-identifying commit messages and the affiliation "Anoneurx Research Lab".
- [ ] **Artifact policy.** Artifact evaluation or ACM badges available? Required format (Zenodo DOI vs. SWH vs. GitHub)? Are there licence constraints on the third-party traces (README notes "Non-commercial research only" for FIU)?
- [ ] **Data availability statement.** Required wording and placement.
- [ ] **Generative-AI policy.** Is disclosure required, where (acknowledgements, methods, cover letter), and what may AI be used for (text, code, analysis)? Is there a disclosure form?
- [ ] **Pre-registration language.** Does the journal define "pre-registered"? Keep "pre-specified" in any case.
- [ ] **Prior dissemination.** Preprint policy (arXiv) and whether the public GitHub/SWH record counts as prior publication.
- [ ] **Rights and APC.** Open-access fees, rights form, ORCID requirements; replace the ACM placeholder fields (DOI, volume, number).
- [ ] **Reference style.** ACM reference format via BibTeX rather than the hand-written `thebibliography`.
- [ ] **Turnaround and reviewer pool.** Recent median time to first decision; whether the editorial board covers storage-systems evaluation.
- [ ] **Suggested and opposed reviewers.** Required? Avoid authors of the audited published claims (LeCaR, CACHEUS, S3-FIFO, SIEVE) as suggested reviewers, or disclose.

---

# Open items for the authors (all stages)

**Stage 1**
1. Section references: apply the correction at the top of this file.
2. Verify literature wording (Stage 1 search terms) before keeping any claim about common practice.
3. Confirm the rounding fix (0.0084, 0.0039) everywhere.

**Stage 2**
1. **H3 status is inconsistent in the manuscript.** §8 lists "H3 (exploratory)", but the next paragraph says the protocol file fixed H3 and "we treat only these as confirmatory". Check `ab5841c` / PATH_A_STUDY_PROTOCOL.md and use one label everywhere. My H3 paragraph deliberately avoids the label.
2. The page targets are estimates. Rebuild and check after cutting.
3. Decide whether Table 3 (oracle counterexamples) stays. My outline keeps only the C=2 example in the main text.

**Stage 3**
1. **Counts not reported in the paper:** pairs with held-out achievable gain ≥ 0.01 and ≥ 0.005, and case-study H1 groups at 0.01 and 0.005. Marked TODO in Table X. They are probably computable from existing outputs (`results/holdout/summary.json`, `results/exploratory_margin_sensitivity.json`) without new simulation, but I did not compute them, per your rule.
2. **RS4 at δ = 0.01** is marked "D" because max 0.0072 < 0.01 implies 0/159. Check that this matches the JSON.
3. **ContShadow's case-study modern6 lower bound is −0.0100** (4 decimals), exactly at δ = 0.01. Report more decimals or state "at the boundary".
4. The "same collection" statement relies on REPRODUCIBILITY.md (FIU and PDL traces sourced from CMU PDL cacheDatasets). The manuscript should cite this explicitly in §6.

**Stage 4**
1. E1–E5 are unrun. Pre-specify each in a public commit before running, and keep the "pre-specified, not blind" label for anything on the held-out corpus.
2. E3 needs a verified candidate system (search terms given).

**Stage 5**
1. The mock review's minor point on 2026 and arXiv references: verify each entry's metadata.
2. The cover letter's last paragraph needs your journal name and AI-disclosure text.
3. The venue checklist is unverified by me.
