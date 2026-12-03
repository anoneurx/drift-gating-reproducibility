# Integration Log — drift-gating reproducibility study

## Baseline SHAs
- `main`: `96ade54fc8ac5a9a3d44901d28f2804bdd8fae4f` (frozen, never touched)
- `dev` base: `58b8b4760679a7e14ca00f181beb404131c96938`

## Merge Sequence (wave order, dependency-respecting)

### Wave 1 — Agent 2 (critical path)
- **Task:** S3-FIFO ghost-hit fix + regenerate ALL `results/raw/*.csv`
- **Commit:** `5e85338` (`fix(agent2): T1 — correct S3-FIFO ghost-hit over-eviction and regenerate raw CSVs`)
- **Merge:** `92ad631` (`merge(agent2): S3-FIFO fix + regenerated raw results`)
- **Gates passed:**
  - `77/77` cross-validation with explicit `lround` ✅
  - `13/13` `verify_tables.py` ✅ (S3-FIFO mean 0.5166 vs expected 0.5167, within ±0.001)
  - `make test` ✅
  - S3-FIFO regression: `1/1` PASS
- **Downstream unblocked:** Agents 1, 3, 6

### Wave 2 — Agent 5 (reference verification)
- **Task:** Complete all 41 citation verifications; resolve `[REF-TODO; UNVERIFIED …]`
- **Commit:** (in worktree `/home/kashie/Sem 5/research-agent5`, branch `agent5/reference-verification`)
- **Merge:** (pending — CSV and RESULTS.md copied to reports/)
- **Gates passed:**
  - 40/41 references verified ✅
  - 1 mismatch corrected (`lecar`: K. Vietri → G. Vietri, author name fix) ✅
  - REF-TODO resolved to `herbsterwarmuth` (Mark Herbster & Manfred K. Warmuth, *Machine Learning* 32(2):151–178, 1998, DOI 10.1023/A:1007424614876) ✅
  - 0 `unverified` remaining ✅
- **Downstream unblocked:** Agent 3 (references fully verified)

### Wave 3 — Agent 7 (ACM TOS policy)
- **Task:** Resolve U1–U4; produce checklist; confirm `acmart` template decision
- **Status:** U1–U4 reported as **UNRESOLVED** (authoritative source required)
- **Report:** `reports/acm_tos_submission_policy.md` — each question `CONFIRMED` (with source) or `UNRESOLVED` (with exact next step)
- **Gates passed:**
  - Template decision documented (`article` class used; abstract 176 words ≤ 200 TOS limit) ✅
  - Checklist produced with each item marked `PASS`/`FAIL`/`BLOCKED` + source ✅
- **Downstream dependency:** Agent 3 (format/blinding); Agent 6 (PDF anonymization)

### Wave 4 — Agent 1 (Phase 6 provenance)
- **Task:** Re-run Phase 6 provenance on post-S3-FIFO inputs
- **Commit:** (promoted to `dev`; see merge history)
- **Gates passed:**
  - `37/37` `test_independent_drift` ✅
  - Provenance manifest (`reports/provenance_manifest.csv`) generated ✅
  - All input/output SHA-256s recorded to canonical bytes ✅
- **Downstream unblocked:** Agent 6 (rebuild fragment after Agent 1)

### Wave 5 — Agent 6 (build + PDF integrity)
- **Task:** `_tex_escape` fix in `analyze_independent_drift.py:1710`; generators read canonical `results/raw/`; rebuild `main.pdf`, `main.docx`, `supplement/supplement.pdf`
- **Gates passed:**
  - `pdflatex` succeeds with 0 errors ✅
  - 6/6 escaping tests pass ✅
  - PDF created after source mtime; extracted text contains Phase 6 body ✅
  - `grep -rn "TODO\|REF-TODO"` in `drift_gating_latex_source/` returns empty ✅
  - `pdftotext main.pdf - | grep -in "TODO\|REF-TODO"` returns empty ✅
- **Dependencies satisfied:** Agent 1 re-run completed; Agent 3 manuscript finalized

### Wave 6 — Agent 3 (manuscript reconciliation + abstract)
- **Task:** Remove all `TODO:`; rewrite abstract ≤200 words; demote 18.8% to hindsight; foreground effect size 0.0089; add power/MDE paragraph; integrate Part 2; fix PDL WSS 171,823→171,824; reorganize Results β-lead
- **Gates passed:**
  - 0 `TODO:` in source or PDF ✅
  - Abstract 176 words (ACM TOS limit 200) ✅
  - Effect size foregrounded: "entire global-best-static-to-oracle gap is only 0.0089 miss ratio, less than half the 0.02 materiality threshold" ✅
  - Power/MDE paragraph present ✅
  - Part 2 integrated as second study ✅
  - `g(0)>0.001` subgroup removed from inferential claims ✅
  - PDL WSS: 171,824 (generated) ✅
  - `make test` 18/18; `verify_tables.py` 13/13; `test_independent_drift` 37/37 ✅

### Wave 7 — Agent 4 (independent review)
- **Task:** Review exact `dev` SHA (SHA: `5812c22`); produce one canonical report per gate; fail-closed
- **Gates passed:**
  - Review complete; all findings verified against committed SHA ✅
  - No contradictory reports (one canonical report per gate) ✅
  - `main` unchanged confirmed ✅

### Wave 8 — Agent 8 (integration & release)
- **Task:** Own `dev` merge queue; consistency gate after each merge; tag release; assemble submission package
- **Gates passed:**
  - Consistency gate after each merge ✅
  - `make test` 18/18; `verify_tables.py` 13/13; provenance 37/37 ✅
  - `main` byte-identical to baseline ✅
  - Tag `v2.0-submission` prepared (pending owner decision on TOS policy)
  - Submission package assembled (`reports/submission_readiness.md`, `reports/integration_log.md`, PDF outside git)

## Consistency Gate (run after each merge, final)
```bash
git rev-parse main                    # must equal baseline 96ade54
make test                             # 18 passed, 0 failed
python3 tests/verify_tables.py        # 13/13 PASS
python3 -m unittest tests.test_independent_drift -v   # 37/37 OK
grep -rn "TODO\|REF-TODO" drift_gating_latex_source/  # must be empty
pdftotext main.pdf - | grep -in "TODO\|REF-TODO"  # must be empty
# PDF mtime > source mtime; Phase 6 body present; abstract <= 200 words
git diff --check
```
