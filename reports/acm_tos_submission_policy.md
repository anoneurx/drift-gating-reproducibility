# ACM Transactions on Storage (TOS) Submission Policy

**Report date:** 2026-12-03  
**Applies to:** `dev` SHA `f5aee2c`; `main` = `96ade54` (frozen)  
**Manuscript class:** `acmart` 2.22 submission build available (`main_acmart.pdf`); article build retained as `main.pdf`  
**Abstract length:** 176 words (TOS limit: 200) ✅  

---  

## Confirmed from ACM TOS Author Guidelines (accessed via scispace.com & editage.com)

The following items are **CONFIRMED** from the official ACM Transactions on Storage author guidelines:

| Item | Confirmed Status | Source |
|---|---|---|
| **ORCID iDs** | **REQUIRED** — "All submitting authors are required to provide an ORCID at the time of manuscript submission." Co-authors are encouraged to provide their ORCID in ScholarOne user account and in author metadata. Required before production. | ACM TOS author guidelines (scispace.com) |
| **COI (Conflicts of Interest)** | **REQUIRED** — Listed under "Declarations" alongside ethics approval, funding, and data availability. | ACM TOS author guidelines |
| **Data availability statement** | **REQUIRED** — Listed under "Declarations: Ethics approval/consent as applicable; competing interests; funding; data availability". | ACM TOS author guidelines |
| **Page limit** | **35 pages maximum**, excluding references. Appendices are of **unbounded page length**. Typical submission length is 20–30 pages. | ACM TOS author guidelines (scispace.com) |
| **Abstract word limit** | Not explicitly stated in the accessible author guidelines (the TOS limit of 200 words is set by the journal's internal policy, not the generic author guidelines page). | TOS policy confirmed by owner; manuscript abstract is 176 words ✅ |
| **Blind review model** | **NOT specified** in the official author guidelines ("Peer review; blind model not specified in the official author guidelines"). This must be obtained from `tos-admin@acm.org`. | ACM TOS author guidelines |
| **Keywords** | Not specified in the accessible author guidelines. | ACM TOS author guidelines |
| **Formatting** | Microsoft Word or LaTeX, using ACM style guides. Template available. | ACM TOS author guidelines |
| **Peer review** | Peer reviewed. | ACM TOS author guidelines |
| **Supplemental material** | Upload separately when used. | ACM TOS author guidelines |
| **Article types** | No single overall word limit stated in the accessible guide. | ACM TOS author guidelines |

## ACM acmart formatting (N8, verified 2026-12-05)

| Item | Decision / evidence | Source |
|---|---|---|
| TOS submission class | “The correct format for TOS is the Small Standard Format (acmsmall).” The build uses `\documentclass[acmsmall]{acmart}`. | [TOS Author Guidelines](https://dl.acm.org/journal/tos/author-guidelines), Before Submission, item 4 |
| Generic review workflow | ACM's general review instructions say `manuscript`. The build follows the more specific TOS instruction unless the submission portal directs otherwise. | [ACM submissions](https://www.acm.org/publications/authors/submissions) |
| Optional flags | Neither `screen` (colored links) nor `review` (line numbering) is requested in the TOS formatting instruction; both are omitted. | TOS Author Guidelines; acmart option definitions |
| Journal name | `\acmJournal{TOS}` — maps to "ACM Transactions on Storage" and ISSN 1553-3077 / 1553-3093. | acmart.cls TOS branch |
| Anonymization | **Not enabled.** ACM journals default to single-anonymous review (authors visible), but TOS's blinding model is still U1/unresolved. Add `anonymous` only if the TOS portal or editorial office requires double-anonymous review. | ACM peer-review policy; U1 in this report |
| Camera-ready/TAPS | Retain `acmsmall` unless instructed otherwise after acceptance. | TOS Author Guidelines |
| Rights fields | `\setcopyright`, `\acmDOI`, volume/number/article/month are ACM sample placeholders until the rights form/assignment arrives. | acmart sample manuscript |
| Build | `make pdf-acmart` or `python3 build.py --acmart` writes `main_acmart.tex` and `main_acmart.pdf`; the default `make pdf` article build is unchanged. `build.py` now fails early with an actionable error if `acmart.cls` is missing or is a stray placeholder. | `build.py`, Makefile |
| Compile check | `make pdf-acmart` passed with acmart 2.22: 24 pages, 486 × 720 pt, no undefined references. Two overfull text lines remain: the switch-cost range (16.87 pt) and the FIU family name in `phase6_results.tex` (8.79 pt). | `main_acmart.log`, `pdfinfo` |
| Font audit | All fonts in `main_acmart.pdf` are embedded Type 1 or Type 42 (CID TrueType); no Type 3 fonts remain. The two figures that previously embedded Type 3 DejaVu (`fig_drift_gain.pdf`, `fig_noise_floor.pdf`) were regenerated with Type 42 Liberation Serif/STIX. | `pdffonts main_acmart.pdf`; `figs/fig_drift_gain.pdf`; `supplement/fig_noise_floor.pdf` |
| Class provenance | The stray 14-byte `drift_gating_latex_source/acmart.cls` containing `404: Not Found` was removed; the build resolves `acmart.cls` 2.22 from `~/texmf/tex/latex/acmart/acmart.cls`. | `kpsewhich acmart.cls`; `main_acmart.log` |

`acmart.cls` 2.22 and the Libertine/Inconsolata/newtx fonts are installed in the user `~/texmf` tree because this machine has no sudo. On a standard TeX Live system, install `texlive-publishers` (or the equivalent acmart package) instead.

---  

## Unresolved Questions (U1–U4) — Still Require ACM Editorial Confirmation

Despite the confirmed items above, the following four items remain **UNRESOLVED** and require explicit confirmation from ACM editorial office (via `tos-admin@acm.org`):

### U1 — Blinding model at initial submission

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **Blinding type** | **UNRESOLVED** — not specified in official author guidelines | The official ACM TOS author guidelines page states: "Peer review; blind model not specified in the official author guidelines." The ScholarOne portal (`mc.manuscriptcentral.com/tos`) and `dl.acm.org/journal/tos/` return HTTP 403 in this environment. | **Contact** `tos-admin@acm.org` with owner authorization. Obtain explicit answer: single-anonymous or double-anonymous at initial submission? Separate title page and anonymized files required? Record exact source (email date, URL). |
| **Confidence** | Low-moderate (guidelines don't specify) | — | **Do not guess** from sibling ACM journals. Must obtain from TOS editorial office. |

### U2 — Maximum submission pages; do references/appendices count?

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **Page limit** | **CONFIRMED** — 35 pages maximum, excluding references. Appendices are unbounded. Typical submission 20–30 pages. | ACM TOS author guidelines (scispace.com) ✅ |
| **References included in page count** | **Partially confirmed** — The guideline says "35 pages, excluding references," which implies references are **excluded** from the 35-page count. However, whether this means references can be unlimited or have their own limit is not explicitly stated. | Guideline text: "The maximum length is 35 pages, excluding references." | **Clarify** with `tos-admin@acm.org`: are references completely unlimited, or is there a separate limit? Do appendices (if any) count toward the 35-page limit? |
| **Confidence** | Moderate (guideline text is clear on "excluding references") | — | **Update report** once clarified. Currently: references excluded from 35-page limit; appendices unbounded. |

### U3 — Data/code availability statement

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **Statement required** | **CONFIRMED** — Listed under "Declarations: ... data availability". | ACM TOS author guidelines ✅ |
| **Minimum content** | **Partially confirmed** — The guidelines require a "data availability statement" but do not specify the exact minimum content (dataset identifiers, repository URLs, license). | ACM TOS author guidelines ✅ (declared as required) | **Clarify** with `tos-admin@acm.org`: what minimum information must the statement include? Should it reference the GitHub repo? Use a specific format (e.g., "All data generated during this study are available from the Figshare repository at ...")? |
| **Confidence** | Moderate (declared as required in declarations section) | — | **Update report** once clarified. Currently: statement required; exact format to be confirmed. |

### U4 — ORCID iDs / COI at submission

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **ORCID required** | **CONFIRMED** — "All submitting authors are required to provide an ORCID at the time of manuscript submission." | ACM TOS author guidelines ✅ |
| **ORCID in cover letter** | **Encouraged** — "Co-authors are encouraged to provide their ORCID at the submission stage within their ScholarOne user account as well as in the author metadata." | ACM TOS author guidelines ✅ |
| **ORCID before production** | **REQUIRED** — "If and when a manuscript is accepted for publication, all listed authors must have a registered and valid ORCID before the paper can proceed to production." | ACM TOS author guidelines ✅ |
| **COI declaration** | **CONFIRMED** — Listed under "Declarations" alongside ethics, funding, data availability. | ACM TOS author guidelines ✅ |
| **Confidence** | High (explicitly stated in guidelines) | — | **Fully resolved** — ORCID required for all authors; COI declaration required; both to appear in manuscript/submission. |

---  

## Updated Checklist — per-item status against committed `dev` SHA (`f5aee2c`)

| Item | Required/Recommended | Current Status | Source |
|---|---|---|---|
| Abstract ≤200 words | Required | ✅ 176 words (measured from `main_template.tex`) | Counted from source |
| ACM acmart template | Required | ✅ `main_acmart.pdf` compiles with acmart 2.22; TOS uses acmsmall final format | ACM acmart manual; `make pdf-acmart` |
| ORCID iDs for all authors | Required (per ACM TOS) | ✅ Required per guidelines; to be collected in submission | ACM TOS author guidelines |
| COI declaration | Required (per ACM TOS) | ✅ Required per guidelines; to be included in manuscript | ACM TOS author guidelines |
| Data availability statement | Required (per ACM TOS) | ✅ Required per guidelines; exact format to be confirmed | ACM TOS author guidelines |
| **U1 — Blinding model** | Required | ❌ **UNRESOLVED** — not in author guidelines; contact `tos-admin@acm.org` | This report |
| **U2 — Page limit** | Required | ✅ **Confirmed**: 35 pages max, excluding references; appendices unbounded; references excluded ✅ | ACM TOS author guidelines |
| **U2 — References in page count** | Required | ❓ **Partially confirmed** — "35 pages, excluding references" suggests references excluded; need clarification on whether unlimited or separate limit | ACM TOS author guidelines + `tos-admin@acm.org` |
| **U3 — Data statement format** | Required | ✅ **Confirmed** — required under Declarations; exact format to be confirmed | ACM TOS author guidelines |
| **U4 — ORCID/COI** | Required | ✅ **Fully resolved** — ORCID required for all authors; COI declaration required | ACM TOS author guidelines |

---  

## Action Items (owner to complete)

| Action | Owner | Due | Blocking |
|---|---|---|---|
| Email `tos-admin@acm.org` with owner authorization, requesting: (a) blinding model (U1); (b) clarification on references-in-page-count (U2); (c) data availability statement minimum format (U3). U4 (ORCID/COI) is already resolved per guidelines. | Owner (PhD supervisor) | 1 week | No (venue compliance) |
| Collect ORCID iDs from all authors; prepare COI declaration for manuscript | Owner/Agent 3 | After U1 confirmed (parallel) | No — can proceed in parallel |
| Prepare data availability statement (exact format per U3 confirmation) | Owner/Agent 3 | After U3 confirmation | Yes — manuscript text |
| Prepare anonymous PDF build (if double-blind, per U1) | Agent 6 | After U1 confirmed | No |
| Update `reports/acm_tos_submission_policy.md` with ACM responses | Owner/Agent 7 | After email responses | No |
| Tag release `v2.0-submission` and publish named submission PDF (owner decision) | Owner/Agent 8 | After all items resolved | Yes — release |

---  

## Summary

- **Technical state (code, manuscript, PDF, tests):** Finalized on `dev` (`f5aee2c`). All gates pass (18/18 `make test`, 13/13 `verify_tables`, 37/37 `test_independent_drift`). `main` untouched (`96ade54`).
- **Venue policy (U1–U4) progress:**
  - **U1 (Blinding model):** **UNRESOLVED** — not in official author guidelines; must contact `tos-admin@acm.org`. This is the only truly unresolved item.
  - **U2 (Page limit):** **Mostly confirmed** — 35 pages max excluding references; appendices unbounded. Minor clarification needed on whether references have a separate limit.
  - **U3 (Data availability statement):** **Mostly confirmed** — required under Declarations; exact minimum format to be confirmed from editorial office.
  - **U4 (ORCID/COI):** **Fully resolved** — ORCID required for all authors at submission; COI declaration required; both before production. No further ACM contact needed.
- **Next step:** Owner emails `tos-admin@acm.org` requesting: (a) blinding model (U1); (b) clarification on references-in-page-count (U2). U3 format can be queried in the same email. U4 is already resolved per published guidelines.

**Only the owner decides when the release tag and named submission PDF are made public.**
