# Q1 Readiness Audit — Independent Verification

**Paper:** "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study"
**Auditor role:** PHD supervisor / independent reviewer
**Method:** Every headline number in the abstract/results was recomputed from `results/raw/*.csv`; full test suite and cross-validation executed.

---

## Verdict

**Verdict (updated):** Part-1 cleanup for the current paper is complete. Fig 1/Fig 2 redrawn, references corrected, title unified, declarations completed, stale duplicates removed, controller-count caveat added. Remaining open items are (i) an archival DOI (Zenodo) and (ii) the Part-2 research program.

**Earlier verdict (superseded):** "The science is sound and Q1-calibre — but the package is NOT yet submission-ready." Every headline claim reproduces exactly, and all 21 tests pass. However there are several **concrete, verifiable metadata/hygiene defects** (stale line count, title mismatch, legacy files, DOCX duplicates) that a reproducibility reviewer *will* notice and that undermine an otherwise excellent artifact.

**Estimated fix time: ~half a day. None of the fixes change any result.**

---

## A. Reproduction audit — all headline claims reproduce EXACTLY

| Claim in paper | Expected | Independently recomputed | Status |
|---|---|---|---|
| Corpus | 88 traces / 30 families (60/12/10/6) | 88 / 30 (60/12/10/6) | ✅ |
| Global best static = CAR | 0.5151 | 0.5151 | ✅ |
| S3-FIFO baseline | 0.5167 | 0.5167 | ✅ |
| Zero-cost oracle | 0.5062 | 0.5062 | ✅ |
| Per-pair best static | 0.5078 | 0.5078 | ✅ |
| **Headroom split** | 69.4% / 11.8% / 18.8% (gap 0.0089) | per-trace 0.00620 (69.4%), per-pair 0.00105 (11.8%), within 0.00168 (18.8%), gap 0.00894 | ✅ exact |
| Live state-carrying (c=0) MR | 0.5120; >indep 151, tie 104, <indep 9 | 0.5120; 151 / 104 / 9 | ✅ exact |
| 0/440 at c=C (1–50% WSS) | 0/440 | 0/440 | ✅ |
| 18/264 at c=0, W=5k | 18/264 | 18/264 | ✅ |
| 13/264 at 0.02C–0.10C, W=5k | 13/264 | 13/264 **at each of c=0.02/0.05/0.10** | ✅ (see D4) |
| 7/264 at 0.25C, W=5k | 7/264 | 7/264 | ✅ |
| 0/264 at c≥0.5C | 0/528 | 0/528 | ✅ |
| c=C trace-weighted mean / max | 0.0000 / 0.0021 | 3.8e-5 / 0.0021 | ✅ |
| 0/90 family–capacity groups | 0/90 | 0/90 | ✅ |
| Belady MIN mean MR | 0.4211 | 0.4211 | ✅ |
| Belady fewer/tie/worse | 235/29/0 | 235/29/0 (eval-window comparison) | ✅ exact |
| W=100k sensitivity | 0/264 at c=C (max 0.0014); 1/264 at c=0 (max 0.0445) | identical | ✅ |
| 17 controllers, Holm | p_fam,Holm = 1.000; Δ +0.0109…+0.0165 | 17; max p=1.0; range 0.0109–0.0165 | ✅ |
| External validation | 6 policies 0-diff; S3-FIFO +463 worst (bfs_s101 C=11) | identical | ✅ |

**Test suite:** `make test` → **15/15 passed**; oracle non-additivity validators → **6/6**; independent cross-validation reproduces Table II bit-for-bit.

*Note:* I initially computed Belady as "173 fewer / 91 worse" — that was **my** error (I compared `belady_total_misses`, which includes warmup, against eval-only policy misses). Using the correct eval-window metric (`belady_misses`) gives exactly 235/29/0. The paper is right.

---

## B. BLOCKING issues (must fix before submission)

### B1. Stale simulator line count — verifiable mismatch
- Paper (Sec. V) and README say `src/pathA_sim.cpp` is **1,913 lines**.
- Actual file is **2,040 lines** (grew after the S3-FIFO strict-capacity fix).
- Fix: change "1,913 lines" → "2,040 lines" (or "~2,000 lines") in `main_template.tex` and `README.md`.

### B2. Title mismatch between paper and artifact metadata
- **Paper title:** "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study"
- **README.md + CITATION.cff title:** "Bounding the Headroom of Discrete Policy Switching in Cache Replacement"
- Fix: pick one canonical title and apply it everywhere (README, CITATION.cff, repo description).

### B3. Legacy study material shipped in the artifact
- `reproduction/NOT_DONE.md` is **committed** and literally titled "NOT DONE (leave out of paper body)", listing 5 incomplete items — all from a *different* (detection/DA/ContShadow) study that is **not in this paper**.
- 61 top-level `reproduction/*.py` files are **not referenced** by the Makefile (which uses only `reproduction/pathA_study/`).
- For a Q1 artifact this reads as "incomplete" and "off-topic". Fix: move legacy material to `legacy/` (or delete) and remove `NOT_DONE.md` from the shipped artifact.

### B4. Duplicate/untracked deliverable copies
- `Drift_Gating_Final_IEEE.docx`, `Drift_Gating_Final_IEEE.pdf`, `full_pdf.txt` exist on disk as **untracked** files, yet commit `31041af` says "Remove duplicated DOCX/PDF copies; keep original LaTeX-built files."
- The canonical deliverable is now `drift_gating_latex_source/main.pdf`.
- Fix: delete the untracked duplicates (or restore them consistently and reference them). Don't ship both.

### B5. Author anonymity inconsistency
- Paper carries real names (Qasim, Tahir, Ahmad, Ghouri) and an email; README declares "Anonymous for review".
- Fix: for double-blind venues, strip author block + PDF metadata (`pdfauthor`) in the review build; keep the named build for camera-ready.

---

## C. SHOULD-FIX (improves reviewer confidence; not fatal)

- **C1. README mislabels the +1,211 figure.** README §10 attributes "+1,211 extra misses per switched window" to "(c=0 schedule on FIU homes)". But 1,211 is the **global** aggregate (`Σ extra_misses_after_switch / Σ switched_windows = 1211.2`); FIU-homes alone is 1,213 (extra-total) or 1,163 (after-switch). The **paper body is correct** (states it globally) — only the README parenthetical is wrong. Fix the README.
- **C2. "13/264 at 0.02C ≤ c ≤ 0.10C" is ambiguous.** It is 13/264 at **each** of c∈{0.02C, 0.05C, 0.10C} (39/792 union). Rephrase to "13/264 at each of c ∈ {0.02C, 0.05C, 0.10C}".
- **C3. Committed figures differ from fresh generation.** Numbers match (verify passes), but bytes differ (likely matplotlib version). Consider regenerating and committing once with the pinned `environment.md` versions so the artifact is byte-stable.
- **C4. DOI/release still "pending".** For a reproducibility badge, mint a Zenodo DOI; until then keep the "no DOI minted" disclaimer (currently honest and acceptable).

---

## D. Strengths (keep these — they are what makes it Q1)

- 7 limitations disclosed explicitly and in the right places (independent-replay caveat, trace-corpus skew, 14/21 unvalidated policies, controller-pool exclusion of CAR/SIEVE, assumed cost model, non-equivalence interpretation, no external preregistration).
- Negative/null result framed correctly (Holm p=1.000 "does **not** establish equivalence"; PersistentShadow p=0.055 → 0.218 → 1.000 reported honestly).
- Cluster-aware inference (n=30 families, not n=264) + rank-biserial + bootstrap CIs.
- Constructive counterexample proving independent replay is *not* a universal bound (two-sided non-additivity validated in C++).
- `make verify` + `make test` + external cross-validation give strong reproducibility evidence.

---

## E. Bottom line

| Dimension | Rating | Note |
|---|---|---|
| Scientific contribution | 9/10 | Clean, honest, well-scoped negative result |
| Reproducibility | 9/10 | Every number reproduces; tests pass |
| Statistical rigor | 8.5/10 | Threat: only 7/21 policies externally validated (disclosed) |
| Artifact hygiene | **5/10** | Stale line count, title mismatch, NOT_DONE.md, dupes |
| Submission readiness | **NOT YET** | Fix B1–B5 (~half day); then **submit** |

**Recommendation:** Address B1–B5, then this is a credible Q1 submission. The core result — "69.4% of headroom comes from per-trace static selection, only 18.8% from within-trace switching, and live execution erases it" — is solid, novel, and defensible.
