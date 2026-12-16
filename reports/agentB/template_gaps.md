# Task 3: ACM Template Gap Report

Diff between `main_acmart_template.tex` (ACM TOS version) and `main_template.tex` (journal version). Below are every unfilled or placeholder field, categorized by whether the author fills it or ACM assigns it after acceptance.

## DOI

| Field | Current Value | Status | Assigned by |
|-------|--------------|--------|-------------|
| `\acmDOI{XXXXXXX.XXXXXXX}` | `XXXXXXX.XXXXXXX` (placeholder) | **ACM assigns** after acceptance. The author must obtain the DOI from the ACM editor/publisher upon acceptance. |
| Reference: `main_acmart_template.tex:27` |

## Volume, Number, Article, and Month

| Field | Current Value | Status | Assigned by |
|-------|--------------|--------|-------------|
| `\acmVolume{0}` | `0` (placeholder) | **ACM assigns** |
| `\acmNumber{0}` | `0` (placeholder) | **ACM assigns** |
| `\acmArticle{0}` | `0` (placeholder) | **ACM assigns** |
| `\acmMonth{0}` | `0` (placeholder) | **ACM assigns** |
| Reference: `main_acmart_template.tex:28-32` |

## Copyright Block

| Field | Current Value | Status | Assigned by |
|-------|--------------|--------|-------------|
| `\setcopyright{acmlicensed}` | `acmlicensed` (sample placeholder) | **ACM assigns** after the rights form is completed. The author should not modify this without ACM guidance. |
| Reference: `main_acmart_template.tex:24` |

## Journal- vs. Conference-Specific Fields

| Field | Template Value | Status |
|-------|---------------|--------|
| Document class | `\documentclass[acmsmall]{acmart}` (ACM small format) | **Author chooses** based on TOS instructions (before submission) or ACM assignment (after submission). The journal version uses `\documentclass[10pt,twocolumn]{article}`. |
| Rights text | See copyright block above | **ACM assigns** |
| Review blindness | Not specified in template | **NOT VERIFIED**: The review type (single- or double-blind) must be confirmed by the author in the ScholarOne portal or on the TOS author page. The template does not declare `\acmReviewStatus` or similar. |
| Reference: `main_acmart_template.tex:10,24` |

## CCS XML

| Field | Current Value | Status |
|-------|--------------|--------|
| `\begin{CCSXML}...` ` \end{CCSXML}` | Fully populated with 3 concept entries (storage management, memory management, evaluation) | **Author fills** (these are descriptive categories for the paper). |
| `\ccsdesc` entries | 3 entries populated (Information systems~Storage management, Software and its engineering~Memory management, General and reference~Evaluation) | **Author fills** |
| Reference: `main_acmart_template.tex:76-98` |

## Received/Accepted Dates

| Field | Current Value | Status |
|-------|--------------|--------|
| No `\acmReceived` or `\acmAccepted` fields in template | Not present | **ACM assigns** after submission. These are typically added by the ACM editorial system. |
| Reference: `main_acmart_template.tex` (scanned) | N/A | |

## Author-Fillable Fields (present and populated)

| Field | Current Value | Notes |
|-------|--------------|-------|
| `\title{}` | `Auditing Policy-Switching Headroom in Page Replacement: A Reproducible Evaluation Protocol` | Filled by author |
| `\author{}` | 4 author names filled | Filled by author |
| `\email{}` | `itskashie@anoneurx.com` | Filled by author |
| `\affiliation{}` | 4 affiliations filled (UMT, Anoneurx Research Lab) | Filled by author |
| `\keywords{}` | `page replacement, cache replacement, evaluation protocol, policy switching, independent-replay oracle, family-cluster inference` | Filled by author |
| `\begin{abstract}...` `\end{abstract}` | Full abstract text filled | Filled by author |
| `\maketitle` | Executes normally | — |
| Reference: throughout `main_acmart_template.tex` |

## Unfilled / Missing in Template (would need author input)

| Missing Field | Location | Notes |
|--------------|----------|-------|
| `\description` for accessible image text | `main_acmart_template.tex:77` | `\providecommand{\Description}[2][]{}` is provided; the comment says "the article build ignores it." |
| `\acmReviewStatus` | Not present | ACM assigns review status (e.g., "revised version," "accepted"). |
| Dedication page elements | Not present | Optional, per author choice. |
| Reference: `main_acmart_template.tex:77,` (scanned) | | |

## Optional/Conditional Fields

| Field | Needed? | Notes |
|-------|---------|-------|
| `\acmSubmissionID` | Only if submitting to a conference track with a submission ID | Not required for journal-style TOS submission. |
| `\acmGroup` | Only for grouped conference submissions | Not applicable. |
| Reference: `acmart.cls` documentation | | |

## Summary

| Category | Fields | Author fills | ACM assigns | Not verified |
|----------|--------|--------------|-------------|--------------|
| Bibliographic placeholders | 6 (`\acmDOI`, `\acmVolume`, `\acmNumber`, `\acmArticle`, `\acmMonth`, `\setcopyright`) | — | All | — |
| Document class & format | 1 | Choice of `acmsmall` vs journal template | — | — |
| CCS XML & keywords | 6 | All populated | — | — |
| Review blindness | 1 | NOT VERIFIED | — | **YES** — author must confirm in ScholarOne portal or on TOS author page |
| Received/accepted dates | 2 | — | All | — |
| Copyright | 1 | — | All (acmlicensed placeholder) | — |

**Note**: The review blindness (single- vs. double-blind) is explicitly marked NOT VERIFIED until the author confirms it in the ScholarOne portal or on the TOS author page. The template contains no markers for this.
