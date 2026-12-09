# WORKLOG

## 2026-12-08 - Orient (no paper edits yet)
- Loaded available skills (opencode, report); `tos-paper-completion` skill not found in environment and no SKILL.md/references files in repo. Proceeding by user's stated Golden Rules.
- Read STATUS.md, README.md, claims_to_sources.csv (175 rows), REVIEW_Q1_AUDIT.md, ISSUE_BOARD.md, main_template.tex (article, canonical), main_acmart_template.tex (acmart/TOS).
- Git working tree has user/uncommitted changes (templates, noise_floor_results.tex, check_paper_numbers.py, supplement pdf, etc.). Will not revert/overwrite.
- Key finding: acmart template already contains partial HAP/P1-P7 framing ("six-step... P1-P6 + optional P7"); article template (canonical per STATUS) is still "Reproducible Headroom Study" framing with no P1-P7 labels.
- Key finding: title/contribution reframing (Phase 1 tasks 1-2) requires changing title/contributions => rule 10 requires STOP+ask before doing.
- Next: ask user for decision on title/contribution reframing scope (article template vs acmart vs both) and confirm TOS target formatting; then execute Phase 1 task 1.

## 2026-12-09 - Session: T1-T11 task list (methodology framing, HAP P1-P7)
Skill read: /home/kashie/Sem 5/AGENT SKILLS/tos-paper-completion/SKILL.md + references/ (found outside repo).

### T1 plan - equivalence analysis fix (box 30-45 min; no new experiments) [PRE-STATED before running]
1. New script reproduction/pathA_study/tost_controllers.py (replaces untracked /tmp-era output; old CSV backed up to .bak-20261209).
2. Inputs: results/raw/controllers.csv, results/raw/oracle_policy.csv (policy == S3-FIFO). Merge keys: trace, cap_frac, window. Assert 264 merged rows per controller.
3. delta = MR_controller - MR_S3FIFO (negative = controller better). Margin m = 0.02 (existing pre-stated materiality threshold).
4. Unit: workload family (30). Two statistics, both labelled: (i) family-macro mean (mean of 30 family means); (ii) pair-weighted mean (mean of 264 pairs; same estimand as Table 12 / audit_headroom.py).
5. CI: 95% percentile family-cluster bootstrap, B = 10,000, RNG = default_rng([20261201, controller_index]), controller_index = position in fixed list PRIMARY(19) + POSTHOC(2) + V2(3) (alphabetical inside each group as in audit_headroom.py). S3-FIFO self row removed.
6. Decision rules (pre-stated): pass_non_superiority = ci95_low > -m; pass_non_inferiority = ci95_high < m; pass_equivalence = both.
   NOTE: this uses 95% two-sided CI bounds, i.e. each one-sided test at alpha = 0.025 (conservative vs. 90%-CI TOST at alpha = 0.05). Stated as such.
7. Print pass counts for the 19 primary and the 5 post-hoc/V2 rows separately. Headline = primary 19, family-macro statistic.
