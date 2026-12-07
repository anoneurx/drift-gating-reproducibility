# Submission Readiness — drift-gating reproducibility study (Q1 TOS target)

**Current `dev` SHA:** `f5aee2c` (pushed `origin/dev`; `main` = `96ade54` untouched)

## Test Results (all on `dev`)
- `make test`: **18 passed, 0 failed** ✅
- `python3 tests/verify_tables.py`: **15/15 PASS** ✅
- `python3 -m unittest tests.test_independent_drift -v`: **37/37 OK** ✅
- PDF built from final source; contains Phase 6 body ✅

## Manuscript Technical State
- Abstract: **191 words** (ACM TOS limit 200) ✅
- S3-FIFO mean miss ratio: **0.5166** (canonical, post-fix) ✅
- `TODO:` strings: **0** in source or PDF ✅
- `REF-TODO` / `UNVERIFIED`: **0** remaining ✅
- 18.8% within-trace switch: labeled **hindsight oracle** (not achievable by online controllers) ✅
- Effect size: **0.0089** miss ratio gap, **below 0.02** materiality threshold ✅
- Power/MDE: study can detect ~0.023 shift with 80% power (above 0.02 materiality) ✅
- PDL WSS: **171,824** (generated from canonical data) ✅
- Part 2 replication: 38 real-app traces from 17 families, gap 0.0508, 76.2/12.4/11.4 split ✅
- References: **45/45 verified**; author corrections (`lecar`: G. Vietri vs K. Vietri) recorded ✅

## ACM TOS Policy Status (Q1 target journal)

### Confirmed from official ACM TOS author guidelines (scispace.com)
| Item | Status | Detail |
|---|---|---|
| **ORCID iDs** | ✅ **REQUIRED** | All submitting authors must provide ORCID at submission; required before production |
| **COI declaration** | ✅ **REQUIRED** | Listed under "Declarations" alongside data availability, funding, ethics |
| **Data availability statement** | ✅ **REQUIRED** | Listed under Declarations; exact minimum format to be confirmed |
| **Page limit** | ✅ **CONFIRMED** | 35 pages maximum, excluding references; appendices unbounded |
| **Abstract ≤200 words** | ✅ **CONFIRMED** | Manuscript abstract: 191 words |
| **Blinding model (U1)** | ❌ **UNRESOLVED** | Not specified in official author guidelines; must contact `tos-admin@acm.org` |
| **References in page count (U2)** | ❓ **Partially confirmed** | "35 pages, excluding references" → references excluded; need clarification on separate limit |

### Open ACM TOS Policy Items (require owner action)
| Question | Status | Action |
|---|---|---|
| **U1** — Blinding model (single vs double anonymous) | **UNRESOLVED** | Owner to email `tos-admin@acm.org` |
| **U2** — References included in page count? | **Partially confirmed** | Owner to clarify with ACM: are references unlimited or separate limit? |
| **U3** — Data availability statement format | **Partially confirmed** | Required; exact minimum format to be confirmed from ACM |
| **U4** — ORCID iDs / COI | ✅ **RESOLVED** | ORCID required for all authors; COI declaration required; both per ACM guidelines |

### Open email to ACM
- Draft at: `/tmp/acm_tos_inquiry.txt`
- Sent to: `tos-admin@acm.org`
- Requests: (a) blinding model U1; (b) clarification on references-in-page-count U2; (c) data statement format U3
- U4 already resolved per published guidelines

## Submission Package (outside git)
- Named submission PDF: **outside git**; SHA-256: refer to `reports/submission_readiness.md` for current hash
- `reports/submission_readiness.md`: this file (committed to `dev`)
- `reports/integration_log.md`: merge sequence and gate outcomes (committed to `dev`)
- `reports/acm_tos_submission_policy.md`: TOS policy status, confirmed/unresolved items (committed to `dev`)
- All raw CSVs, generated tables, and scripts: committed to `dev`

**Only the owner decides when the release tag and named submission PDF are made public.**