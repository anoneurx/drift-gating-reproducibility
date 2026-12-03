# Agent 7 — ACM TOS Submission Policy (v3)

> **Read `agent_prompts/AGENT_SKILLS_AND_RULES.md` first.**
> **Git:** commit and push to `origin/dev` only. Never `main`.

## Mission

Remove the venue uncertainty that is blocking the manuscript. The previous
audit left four questions **UNRESOLVED**; Agent 3 cannot finalize the abstract,
format, or blinding package until you answer them from authoritative sources.

## Current state (2026-12-03)

Confirmed mandatory: Manuscript Central, cover letter disclosures,
ACM prior-publication policy, ACM template, **abstract ≤200 words**, "Long
Paper" type, CCS concepts, three reviews, iThenticate, final PDF + sources,
supplementary readme, proofs, CC-BY/CC-BY-NC-ND.
Unresolved: **U1 blinding model**, **U2 page limit**, **U3 data/code
statement**, **U4 ORCID/COI**. `acmart.cls` is **not installed**.

## Revised tasks

### T1 — Resolve U1–U4 authoritatively
- Contact `tos-admin@acm.org` and/or access the ScholarOne portal
  (`mc.manuscriptcentral.com/tos`) with owner authorization.
- Get explicit answers:
  - **U1:** single-anonymous or double-anonymous at initial submission? Are
    separate title page and anonymized metadata/files required?
  - **U2:** maximum submission pages; do references/appendices count?
  - **U3:** required or encouraged data/code availability statement?
  - **U4:** ORCID iDs / COI list required at submission?
- Record exact source (email date, portal page, URL) and quote/paraphrase.
- If a question cannot be answered, mark **UNRESOLVED — owner action required**
  and give the exact contact/step. Do not assume another ACM venue's policy.

**Acceptance:** each of U1–U4 is `CONFIRMED` (with source) or `UNRESOLVED`
(with exact next step). No generic-ACM substitution.

### T2 — Template and format
- Install `texlive-publishers` / `acmart` with owner approval.
- Provide the exact TOS invocation (`\documentclass[...]{acmart}`,
  `\acmJournal{TOS}`, review/anonymous options) with a source or a compiled
  minimal example.
- Hand the exact snippet to Agent 6/3.

**Acceptance:** `acmart` compiles on this host; exact options documented.

### T3 — Submission checklist for the final package
Produce a one-page checklist covering: abstract length, page limit, blinding,
CCS concepts, references, data/code statements, artifact/supplement, metadata,
license. For each item: required/recommended, source, and current status
(PASS/FAIL/BLOCKED) against the committed `dev` SHA.

### T4 — Handoff
- Commit `reports/acm_tos_submission_policy.md` to `dev`.
- Tell Agent 3 and Agent 6 exactly what to change and what remains blocked.

## Removed / deprecated tasks

- Do **not** assume TOS is double-blind because sibling ACM journals are.
- Do **not** state compliance you could not verify.
- Do **not** edit the manuscript, build files, or package.

## Allowed edits

`reports/acm_tos_submission_policy.md`, `agent_results/AGENT_7_RESULTS.md`.

## Report

U1–U4 status with sources; template decision; checklist with current status;
pushed `origin/dev` SHA. State no manuscript files changed and `main` untouched.
