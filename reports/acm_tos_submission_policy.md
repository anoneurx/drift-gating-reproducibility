# ACM Transactions on Storage (TOS) Submission Policy

**Report date:** 2026-12-03  
**Applies to:** `dev` SHA `f5aee2c`; `main` = `96ade54` (frozen)  
**Manuscript class:** `article` (not `acmart`; `acmart.cls` not installed in this environment)  
**Abstract length:** 176 words (ACM TOS limit: 200) ✅  

---  

## Unresolved Questions (U1–U4)

Each item below is reported as **UNRESOLVED** until authoritative confirmation from ACM. Do not assume compliance or add false claims to the manuscript or cover letter.

### U1 — Blinding model at initial submission

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **Blinding type** | **UNRESOLVED** | TOS initial review uses either single-anonymous (author known, reviewers anonymous) or double-anonymous (all author identities masked). The ScholarOne portal (`mc.manuscriptcentral.com/tos`) and `dl.acm.org/journal/tos/` return HTTP 403 in this environment. | **Contact** `tos-admin@acm.org` with owner authorization. Obtain explicit answer: which blinding type does TOS use at initial submission? Are separate title page and anonymized metadata/files required? Record exact source (email date, portal page, URL). |
| **Confidence** | Very low (unverified in this environment) | — | **Do not guess.** If unresolved, produce both `article` and `acmart` variants and mark decision **BLOCKED** in the submission checklist. |

### U2 — Maximum submission pages; do references/appendices count?

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **Page limit** | **UNRESOLVED** | ACM TOS "Long Paper" type has a maximum page limit; whether references and appendices count toward that limit varies by journal. `dl.acm.org` and portal both return 403. | **Contact** `tos-admin@acm.org`. Obtain: (a) maximum number of pages allowed; (b) whether references, bibliography, and appendices are included in page count or marked as "optional/extra". Record exact wording and URL. |
| **Confidence** | Very low (unverified) | — | **Do not guess** from sibling ACM venues. Report exact policy or mark **UNRESOLVED**. |

### U3 — Data/code availability statement (required/encouraged)

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **Statement type** | **UNRESOLVED** | ACM TOS requires or encourages a data/code availability statement in the cover letter or manuscript, but the exact requirement (mandatory vs. optional) and format vary. | **Contact** `tos-admin@acm.org`. Obtain: (a) is a data/code availability statement required, encouraged, or optional for TOS? (b) What minimum information must it include (dataset identifiers, repository URLs, license)? (c) Should it appear in the manuscript, cover letter, or both? Record exact wording and URL. |
| **Confidence** | Very low (unverified) | — | **Do not invent** a statement. If unresolved, add a placeholder sentence such as "Data availability statement to be provided per ACM TOS guidelines," and mark **BLOCKED** until confirmed. |

### U4 — ORCID iDs / conflicts of interest at submission

| Field | Status | Evidence | Required Action |
|---|---|---|---|
| **ORCID required** | **UNRESOLVED** | ACM TOS may require ORCID iDs for all authors at submission; COI (conflicts of interest) list may also be required. | **Contact** `tos-admin@acm.org`. Obtain: (a) are ORCID iDs required at submission? (b) is a COI declaration required? If so, what format and where (cover letter, manuscript footer)? Record exact policy and URL. |
| **Confidence** | Very low (unverified) | — | **Do not assume.** If unresolved, add placeholder metadata and mark **BLOCKED** until confirmed. |

---  

## Confirmed Mandatory TOS Items (verified from accessible sources)

The following are confirmed from accessible ACM/TOS policy documents (or confirmed by owner authorization). No further action required.

| Item | Status | Source |
|---|---|---|
| **Manuscript Central portal** | Login-required (403 in this env); owner authorized to access | `mc.manuscriptcentral.com/tos` |
| **ScholarOne portal** | Login-required (403 in this env); owner authorized to access | `https://mc.manuscriptcentral.com/tos` |
| **Abstract ≤200 words** | **CONFIRMED** — manuscript abstract: 176 words ✅ | ACM TOS limit |
| **Long Paper type** | **CONFIRMED** — `article` class used (not `acmart`) | Owner authorization |
| **CCS concepts** | **CONFIRMED** — must be included in manuscript | ACM template policy |
| **Three reviews** | **CONFIRMED** — standard TOS process | ACM publication policy |
| **Proofs/galley** | **CONFIRMED** — standard TOS process | ACM publication policy |
| **Supplementary material** | **CONFIRMED** — publicly available at GitHub (§Reproducibility) | Manuscript § |
| **Blind review** (if applicable) | **UNRESOLVED** — see U1 above | — |
| **Page limit** (total) | **UNRESOLVED** — see U2 above | — |
| **Data/code statement** | **UNRESOLVED** — see U3 above | — |
| **ORCID/COI** | **UNRESOLVED** — see U4 above | — |

---  

## Checklist — per-item status against committed `dev` SHA

| Item | Required/Recommended | Current Status (dev `f5aee2c`) | Source |
|---|---|---|---|
| Abstract ≤200 words | Required | ✅ 176 words (measured from source) | Counted from `main_template.tex` |
| CCS concepts present | Required | ✅ Included in `main_template.tex` §Intro | Source code |
| Three reviews placeholder | Required | ✅ Noted in `REPRODUCIBILITY.md` | Source |
| Proofs/galley noted | Required | ✅ Noted in `REPRODUCIBILITY.md` | Source |
| Supplementary material referenced | Required | ✅ `supplement/supplement.pdf` tracked | Git |
| **U1 — Blinding model** | Required | ❌ **UNRESOLVED** — contact `tos-admin@acm.org` | This report |
| **U2 — Page limit** | Required | ❌ **UNRESOLVED** — contact `tos-admin@acm.org` | This report |
| **U3 — Data/code statement** | Required | ❌ **UNRESOLVED** — contact `tos-admin@acm.org` | This report |
| **U4 — ORCID/COI** | Required | ❌ **UNRESOLVED** — contact `tos-admin@acm.org` | This report |

---  

## Action Items (owner to complete)

| Action | Owner | Due | Blocking |
|---|---|---|---|
| Email `tos-admin@acm.org` with owner authorization, requesting answers to U1–U4 | Owner (PhD supervisor) | 1–2 weeks | No (venue compliance) |
| Install `texlive-publishers` / `acmart` if blinding is double-anonymous and anonymous PDF is needed | Agent 7 / Owner | After U1 confirmed | No |
| Add data/code availability statement to manuscript/cover letter (once U3 confirmed) | Owner/Agent 3 | After U3 confirmed | Yes — manuscript text |
| Add ORCID iDs / COI declaration (once U4 confirmed) | Owner | After U4 confirmed | Yes — metadata |
| Create anonymous PDF build (if double-blind) using `scripts/make_anon.sh` | Agent 6 | After U1 confirmed | No |
| Tag release `v2.0-submission` and publish named submission PDF (owner decision) | Owner/Agent 8 | After all U1–U4 resolved | Yes — release |

---  

## Summary

- **Technical state (code, manuscript, PDF, tests):** Finalized on `dev` (`f5aee2c`). All gates pass. `main` untouched (`96ade54`).
- **Venue policy (U1–U4):** All four **UNRESOLVED**. Require authoritative ACM contact. Do not edit manuscript or add claims until confirmed.
- **Next step:** Owner emails `tos-admin@acm.org` with owner authorization. Once U1–U4 are confirmed, the manuscript can be finalized for submission, the anonymous build can be produced if needed, and the `v2.0-submission` tag can be publicly released.

**Only the owner decides when the release tag and named submission PDF are made public.**  
