# Revision plan — Q1 audit fixes (2026-12-09)

Source: Q1 reviewer audit given in session on 2026-12-09 (issues #1-#8 + venue/structure items).
User instruction (2026-12-09): "create a plan and todo list and solve all of them" while user is away.
Rules followed: tos-paper-completion Golden Rules (no invented numbers; decide tests before looking;
report bad results; keep paper trail; never delete user data).

## Design decisions (made before any new run; logged here so they are auditable)
- D1 Primary pool. controller6 (pre-specified for controllers) is NOT silently replaced. On the existing
  88-trace corpus both pools are reported side by side; modern6 is labelled the implementation-validated
  pool, and the paper states that this label was assigned after both results were known.
  modern6 becomes the *pre-registered primary* pool only on the new held-out corpus (D2).
- D2 Held-out confirmation. A new corpus of public production traces, disjoint from the 88-trace corpus,
  selected by a seeded rule, with hypotheses/decision rules in PREREGISTRATION_HOLDOUT.md. That file is
  committed AND pushed to the public GitHub repo (public timestamp) BEFORE any held-out trace is downloaded.
- D3 Planted control v2. The failed v1 control stays reported unchanged. v2 is a pre-stated power curve
  (detection rate vs number of phase changes and vs ground-truth gain), specified before running.
- D4 Controller count. Protocol commit ab5841c lists 17 controllers. Primary Holm family becomes m=17;
  Bandit-UCB/EpsGreedy move to the post-hoc block. All text saying "19 pre-specified" is corrected.
- D5 GitHub. Work is pushed to branch fix/audit-p0 and a PR to main is opened. Merging to main (which the
  paper links to) is left to the authors. Zenodo DOI requires the authors' account: instructions only.

## TODO
| # | Task | Audit issue | Status |
|---|---|---|---|
| T0 | Commit pending T8 text edits after consistency check | #5 | todo |
| T1 | 17 vs 19 controllers: Holm m=17, bandits to post-hoc block, regenerate Table h2 + TOST, fix all text | #6 | todo |
| T2 | libCacheSim cross-check of the 7 core policies (incl. S3-FIFO baseline); report as-is | #3 | todo |
| T3 | Add modern6 to state-aware beam search; rerun; report both pools side by side | #2, #7 | todo |
| T4 | Write PREREGISTRATION_HOLDOUT.md (corpus rule, hypotheses, decision rules, planted v2); commit + push | #1, #4, #8 | todo |
| T5 | Download held-out corpus by the rule; run P1-P6 + controllers; analyze exactly as pre-registered | #4, #8 | todo |
| T6 | Planted control v2 (power curve) as pre-stated | #1 | todo |
| T7 | HAP applied to a published adaptive-policy claim (libCacheSim LeCaR/Cacheus vs ARC/LRU), as pre-registered secondary | impact | todo |
| T8 | Restructure paper: HAP -> Sec 3 with per-step table (input/output/validity/decision rule); conclusion about HAP; move stray experiments; integrate T1-T7; abstract | methodology framing | todo |
| T9 | Rebuild main + supplement, make verify, check_paper_numbers, claims_to_sources, CHANGELOG, ISSUE_BOARD; commit; push; PR | #5 | todo |

## Needs the authors (cannot be done by the agent)
- Merge the PR into main (paper links to main).
- Zenodo: enable GitHub integration and create a release -> DOI; put DOI in Data availability.
- Optional: mirror PREREGISTRATION_HOLDOUT.md to OSF (git push timestamp is the registration record used).
