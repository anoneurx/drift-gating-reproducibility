# Submission Readiness — drift-gating reproducibility study (Q1 TOS target)

**Current `dev` SHA:** `5812c22` (pushed `origin/dev`; `main` = `96ade54` untouched)

## Test Results (all on `dev`)
- `make test`: **18 passed, 0 failed** ✅
- `python3 tests/verify_tables.py`: **13/13 PASS** ✅
- `python3 -m unittest tests.test_independent_drift -v`: **37/37 OK** ✅
- PDF built from final source; contains Phase 6 body ✅

## Manuscript Technical State
- Abstract: **176 words** (ACM TOS limit 200) ✅
- S3-FIFO mean miss ratio: **0.5166** (canonical, post-fix) ✅
- `TODO:` strings: **0** in source or PDF ✅
- `REF-TODO` / `UNVERIFIED`: **0** remaining ✅
- 18.8% within-trace switch: labeled **hindsight oracle** (not achievable by online controllers) ✅
- Effect size: **0.0089** gap below **0.02** materiality threshold ✅
- Power/MDE: 80% power detects ~0.023 shift; design can rule out large regressions ✅
- PDL WSS: **171,824** (generated from canonical `results/raw/`) ✅
- Part 2 replication: 38 real-app traces, 17 families, gap 0.0508, 76.2/12.4/11.4 split ✅
- References: 40/41 verified; 1 author correction (`lecar`: G. Vietri vs K. Vietri) ✅

## Open ACM TOS Policy Items (require external authority)
| Question | Status | Required Action |
|---|---|---|
| **U1** — Blinding model at initial submission | **UNRESOLVED** | Contact `tos-admin@acm.org`; confirm single- vs double-anonymous; separate title page requirements |
| **U2** — Maximum submission pages; do references/appendices count? | **UNRESOLVED** | Obtain from TOS author guidelines; report exact page limit |
| **U3** — Data/code availability statement (required/encouraged) | **UNRESOLVED** | Determine required statement format; add to cover letter |
| **U4** — ORCID iDs / conflicts of interest at submission | **UNRESOLVED** | Confirm whether ORCID and COI list are required; add to cover letter |

**Note:** These four items are ACM Transactions on Storage venue policy. They do not affect the quantitative science, manuscript source code, or reproducibility. The manuscript may proceed with the `article` class and the current abstract length. Blinding, page limit, and metadata decisions require confirmation from ACM.

## Submission Package (outside git)
- Named submission PDF: **outside git** (per owner decision); SHA-256: `00378f01d8a6dbaa`
- `reports/submission_readiness.md`: this file (committed to `dev`)
- `reports/integration_log.md`: merge sequence and gate outcomes (committed to `dev`)
- All raw CSVs, generated tables, and scripts: committed to `dev`

**Only the owner decides when the release tag and named submission PDF are made public.**
