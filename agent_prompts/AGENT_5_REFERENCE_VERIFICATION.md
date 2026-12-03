> **SUPERSEDED (2026-12-03).** Use `AGENT_5_PROMPT_UPDATED.md` (v3) and
> `AGENT_SKILLS_AND_RULES.md`. Kept for provenance only.

# Agent 5 — Bibliographic Reference Verification

## Mission

Independently verify the bibliographic metadata for the manuscript's cited
references, so Agent 3 can use a traceable verification report during final
manuscript reconciliation. This is a read-only source audit except for the
two assigned report outputs. Do not rewrite citations or manuscript claims.

## Worktree

Work only in:

`/home/kashie/Sem 5/research-agent5`

Branch: `agent5/reference-verification` (create/check worktree from current `dev` `58b8b47`; if prunable/missing, run `git worktree add -B agent5/reference-verification "/home/kashie/Sem 5/research-agent5" dev`).

Verify branch, HEAD, and `git status --short` before starting. Create `reports/` and `agent_results/` in your worktree if absent. Do not edit the original checkout or other agents' worktrees.

## Inputs and verification

1. Inspect the authoritative bibliography and citation keys in
   `drift_gating_latex_source/build.py` (`REFS` dict),
   `drift_gating_latex_source/main_template.tex` (`\cite{...}` calls), and
   `supplement/supplement.tex` (for any additional citations).
2. Enumerate every cited reference and preserve its citation key/number and
   any unused entries in `build.py`.
3. Check title, authors, year, venue, volume/pages where available, and
   DOI/stable identifier against authoritative sources such as DOI
   registration records, publisher pages, PubMed/library catalogs, or the
   issuing standards body. Use the strongest available primary record.
4. Record the source URL/identifier, access date, and field-level status.
   Clearly distinguish verified, partially verified, mismatch, and
   unverified. Do not infer missing metadata from a search snippet.
5. If internet or authoritative metadata is unavailable, mark the item
   unverified with the exact missing evidence. Do not invent references or
   DOI links.
6. Do not assess target-journal formatting or blinding. The target journal
   has not been specified and that question remains for the owner.

## Allowed edits

Create/edit only:

- `reports/reference_verification.csv`
- `agent_results/AGENT_5_RESULTS.md`

Do not edit `.tex`, bibliography sources, manuscript text, or other reports.
If another file needs correction, report it as a recommendation only.

## Acceptance loop

For each reference, inspect the manuscript record, verify against the
authoritative source, and record evidence/status. Then validate that every
citation key is accounted for exactly once, no invented entry was added, and
the CSV schema has stable fields for citation key, manuscript metadata,
verified metadata, sources, access date, status, and notes. Fix any omissions
and recheck the complete inventory.

“Pass” means the audit is complete and honest; it does not mean every
reference is verified. Preserve mismatches and unresolved items explicitly.

## Final report

Write `agent_results/AGENT_5_RESULTS.md` with total references, counts by
status, exact commands/method, sources consulted, mismatches, unverified
items, changed paths, and final status. State that target-journal policy is
not assessed, `main` was not touched, and nothing was committed or pushed.

Do not commit, push, merge, or modify `main`.
