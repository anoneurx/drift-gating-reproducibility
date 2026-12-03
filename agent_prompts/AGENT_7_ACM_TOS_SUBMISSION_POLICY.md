> **SUPERSEDED (2026-12-03).** Use `AGENT_7_PROMPT_UPDATED.md` (v3) and
> `AGENT_SKILLS_AND_RULES.md`. Kept for provenance only.

# Agent 7 — ACM Transactions on Storage Submission Policy

## Mission

Verify the current author and submission requirements for ACM Transactions
on Storage (TOS) that affect this manuscript's final package. Provide
source-backed answers for anonymization/blinding, submission files, format,
length, supplementary material, and artifact/reproducibility expectations
where applicable.

This is a read-only policy audit. Do not alter the manuscript or claim
compliance based only on generic ACM rules when a TOS-specific instruction is
available.

## Worktree

Work only in:

`/home/kashie/Sem 5/research-agent7`

Branch: `agent7/acm-tos-policy` (create/check worktree from current `dev` `58b8b47`; if prunable/missing, run `git worktree add -B agent7/acm-tos-policy "/home/kashie/Sem 5/research-agent7" dev`).

Verify branch, HEAD, and `git status --short` before starting. Create `reports/` and `agent_results/` in your worktree if absent. Do not access or modify any other agent worktree or the original checkout except for read-only inspection of the current manuscript/build baseline (`drift_gating_latex_source/main_template.tex` uses `\documentclass[10pt,twocolumn]{article}` IEEE-style formatting and `kpsewhich acmart.cls` currently returns empty on this host).

## Research requirements

1. Use authoritative, current sources: the ACM TOS journal page (`dl.acm.org/journal/tos` and linked Information for Authors), its ScholarOne/Manuscript Central portal guidance (`mc.manuscriptcentral.com/tos` if publicly accessible), and applicable ACM publication/peer-review/artifact policies. Prefer TOS-specific rules over general ACM defaults, and do **not** treat generic ACM Transactions search summaries as TOS confirmation.
2. Record each relevant requirement, exact source page/document title, verified final URL (not search-engine redirect URLs), access date, quoted or tightly paraphrased evidence, and confidence.
3. Explicitly determine whether **initial submission** to ACM TOS is single-anonymous, double-anonymous, or author-selectable. Separate mandatory requirements from recommendations and distinguish initial submission from accepted-paper production requirements (including blinding rules for repository URLs in `README.md` / `main_template.tex` / `scripts/make_anon.sh`).
4. Verify applicable template/format (`\documentclass[manuscript,review]{acmart}` / `\acmJournal{TOS}` vs. single-column/two-column PDF at initial submission), page/length limits (including whether references/supplement count), required declarations (CCS concepts, ORCID iDs, funding, competing interests, data/code/artifact availability), and supplementary material rules.
5. Note any local environment gaps affecting compliance (e.g., whether `acmart.cls` / `texlive-publishers` must be installed to compile TOS format).
6. If authoritative sources conflict or a TOS portal detail is behind login/unavailable, report the exact conflict or mark it **UNRESOLVED — requires editorial/ScholarOne portal check by owner**; never guess from another ACM venue.
7. Do not submit anything, contact editors, upload files, or change source documents.

## Allowed edits

Create/edit only:

- `reports/acm_tos_submission_policy.md`
- `agent_results/AGENT_7_RESULTS.md`

No manuscript edits, package generation, or modifications to other reports.

## Acceptance loop

For each claim, trace it to an authoritative source and verify the source
applies to ACM TOS and to the relevant submission stage. Check all URLs and
access dates, distinguish policy from advice, and ensure the final checklist
does not overstate what has been verified. Fix unsupported statements before
reporting completion.

## Final report

Write `agent_results/AGENT_7_RESULTS.md` with a concise TOS compliance
checklist and the full source-backed policy report path. Include unresolved
questions, exact source URLs/access dates, changed paths, and final status.
State explicitly that no manuscript files were changed, `main` was not
touched, and nothing was committed or pushed.

Do not commit, push, merge, or modify `main`.
