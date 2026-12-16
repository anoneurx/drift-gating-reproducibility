# Q1 Readiness Audit — Independent Verification

**Paper:** "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study"
**Auditor role:** PHD supervisor / independent reviewer
**Method:** Every headline number in the abstract/results was recomputed from `results/raw/*.csv`; full test suite and cross-validation executed.

---

## Verdict

**Verdict (updated):** The manuscript, canonical supplement, Word exports, and reproducibility documentation are synchronized. The build now produces named and double-blind PDF/DOCX copies, with blind-review metadata and identifying text checked. No Zenodo DOI is required; the public repository, release tag, and commit hash provide the reproducibility reference. The optional Part-2 research program remains separate.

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
| 13/264 at each of c=0.02C, 0.05C, 0.10C, W=5k | 13/264 each | 13/264 **at each cost point** | ✅ (see D4) |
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

## B. Submission-hygiene findings and disposition

### B1. Simulator line count — resolved
- The paper and README use an approximate count of **2,060 lines** to avoid a brittle exact count.

### B2. Title consistency — resolved
- The manuscript, README, and citation metadata use the canonical title: "When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study".

### B3. Legacy study material — resolved for the submission package
- `reproduction/NOT_DONE.md` was removed.
- Historical research scripts remain in the public repository for provenance; the reproducibility guide identifies the canonical `reproduction/pathA_study/` workflow.

### B4. Manuscript exports — resolved
- The canonical named manuscript is `drift_gating_latex_source/main.pdf`; its Word copy is generated from the same PDF.
- Stale alternate manuscript outputs were removed from the submission workflow. `make documents` refreshes the named and anonymized PDF/DOCX copies together.

### B5. Double-blind anonymity — resolved in the anonymous build
- `make documents` generates a separate anonymous manuscript and supplement, removes author/affiliation/contact and repository identifiers, and sets PDF/DOCX author metadata to "Anonymous Authors".
- The named build remains available separately for venues that request it; submit the anonymous files when the journal uses double-blind review.

---

## C. SHOULD-FIX (improves reviewer confidence; not fatal)

- **C1. +1,211 switched-window count — clarified.** The README now distinguishes the 264-pair global aggregate from the FIU-homes values.
- **C2. Fine-cost threshold — clarified.** The manuscript states 13/264 at each of the three costs ($0.02C$, $0.05C$, and $0.10C$), rather than implying one pooled interval.
- **C3. Figure byte stability — non-blocking.** Figure bytes can vary across Matplotlib versions; numerical table checks and simulator tests are the reproducibility gates.
- **C4. DOI — not required.** The public repository and tagged commit provide the reproducibility reference.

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
| Artifact hygiene | **9.5/10** | Unified sources, generated PDF/DOCX variants, blind-review checks, and reproducibility commands |
| Submission readiness | **READY FOR VENUE-SPECIFIC FINAL CHECK** | No repository or DOI blocker remains; apply the selected journal's requirements before upload. |

**Recommendation:** Repository and manuscript hygiene are complete. Run `make documents`, select the double-blind or named PDF/DOCX appropriate to the target journal, and perform the journal-specific formatting and portal checklist. The core result — "69.4% of headroom comes from per-trace static selection, only 18.8% from within-trace switching, and live execution erases it" — is solid, novel, and defensible.
