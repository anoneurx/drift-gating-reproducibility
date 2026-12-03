# OpenCode Multi-Agent Research Execution Plan (v2)

**Status:** 2026-12-03. Supersedes v1.
**Base:** `dev` = `58b8b47`. `main` untouched.
**Read first:** `agent_prompts/AGENT_SKILLS_AND_RULES.md` (mandatory for all).

---

## 1. What changed from v1 (and why)

v1 produced seven workstreams that each "passed" but **never merged**. All agent
worktrees remained at `58b8b47`, so the shipped artifact still contained
`TODO:` text, a stale PDF, a 405-word abstract against a 200-word limit, and an
uncorrected 18.8% headline. v2 fixes the process failure, not just the tasks:

1. **New Agent 8 — Integration and Release Manager.** Owns the `dev` merge
   queue, the dependency order, the consistency gate, and the release tag.
2. **Dev-only commit policy.** `main` is frozen; `dev` is the only shared
   branch; no force-push; serialized pushes.
3. **Findings-driven tasks.** Each prompt now references the supervisor
   findings (C1–C5, M1–M6, P1–P2) it must close.
4. **Fail-closed gates.** `make test`, `make verify`, provenance, TODO grep,
   PDF/source consistency, abstract word count.
5. **One canonical review report per gate.** No contradictory Agent 4 reports.

---

## 2. Roles

| Agent | Role | Owns | Prompt |
|---|---|---|---|
| 1 | Provenance & reproducibility | Phase 6 hashes, `make reproduce`, manifest | `AGENT_1_PROMPT_UPDATED.md` |
| 2 | Policy validation & corpus | simulator fix, raw CSVs, external validation, corpus audit | `AGENT_2_PROMPT_UPDATED.md` |
| 3 | Statistics & manuscript | Phase 8 stats, reconciliation, abstract, TOS format | `AGENT_3_PROMPT_UPDATED.md` |
| 4 | Independent reviewer (read-only) | verdicts per committed SHA | `AGENT_4_PROMPT_UPDATED.md` |
| 5 | Reference verification | 41 citations, `[REF-TODO]` | `AGENT_5_PROMPT_UPDATED.md` |
| 6 | Build & artifact integrity | LaTeX/PDF/DOCX, escaping, anonymization | `AGENT_6_PROMPT_UPDATED.md` |
| 7 | ACM TOS policy | U1–U4, `acmart`, checklist | `AGENT_7_PROMPT_UPDATED.md` |
| 8 | Integration & release (new) | `dev` merge queue, tag, package | `AGENT_8_INTEGRATION_RELEASE.md` |

Agent 4 is read-only. Agents 1, 2, 3, 5, 6 edit their scoped files. Agent 8
merges and pushes `dev`. Agent 7 edits only its report.

---

## 3. Git topology (dev-only)

```
main        frozen, never touched
  └─ dev    only shared branch; all accepted work lands here
       ├─ agent1/provenance            (ephemeral)
       ├─ agent2/validation-corpus     (ephemeral)
       ├─ agent3/statistics-manuscript (ephemeral)
       ├─ agent4/independent-review    (read-only)
       ├─ agent5/reference-verification(ephemeral)
       ├─ agent6/phase6-pdf-build      (ephemeral)
       ├─ agent7/acm-tos-policy        (ephemeral)
       └─ agent8/integration           (owns dev pushes)
```

Rules:
- Never checkout, commit, merge, rebase, or push `main`.
- Feature branches are ephemeral; accepted work must reach `dev`.
- Only one agent pushes `origin/dev` at a time (Agent 8 lock).
- No force-push, ever.
- On rejected push: `git pull --rebase origin dev`, re-run gate, retry once,
  then hand to Agent 8.

---

## 4. Dependency order (do not reorder)

```
Wave 0  Agent 8: baseline SHAs, integration log, main-unchanged check
Wave 1  Agent 2: S3-FIFO fix + regenerate all raw CSVs      ── unblocks 1,3,6
        Agent 5: complete 41 refs                            ── unblocks 3
        Agent 7: resolve TOS U1–U4; install acmart           ── unblocks 3,6
Wave 2  Agent 1: Phase 6 on post-fix inputs (37/37)          ── unblocks 6,3
        Agent 6: regenerate fragment + PDF (Phase 6 present) ── unblocks 3
Wave 3  Agent 3: Phase 8 stats + manuscript + abstract       ── unblocks 4,6
Wave 4  Agent 6: final PDF/DOCX/supplement
Wave 5  Agent 4: review exact dev SHA (fail-closed)
Wave 6  Agent 8: consistency gate, tag v2.0-submission, package
```

A task may be prepared early, but it may not be merged before its dependency.

---

## 5. Mandatory acceptance loop

Every agent, every task:

1. Inspect branch/HEAD/status/inputs.
2. Freeze metric, cohort, threshold, seed, exclusions.
3. Implement the smallest change + a focused test.
4. Build/run with the documented config.
5. Test: focused + `make test` + `make verify` + provenance (as applicable).
6. Evaluate against the frozen requirement; keep adverse results.
7. Retry fixable defects; do not advance with a fixable failure.
8. Stop on blockers; report exactly what is missing.
9. Report in `agent_results/AGENT_n_RESULTS.md`; commit/push to `dev`.

"Pass" means the method and implementation meet the validation criteria. It
does **not** mean the hypothesis was supported.

---

## 6. Consistency gate (Agent 8 runs after each merge)

```bash
git rev-parse main                 # must equal baseline
make test
python3 tests/verify_tables.py     # 13/13
python3 -m unittest tests.test_independent_drift -v   # 37/37
grep -rn "TODO\|REF-TODO" drift_gating_latex_source/  # must be empty
pdftotext drift_gating_latex_source/main.pdf - | grep -in "TODO\|REF-TODO"
# PDF mtime > source mtime; Phase 6 body present; abstract <= 200 words
git diff --check
```

Any failure blocks the merge and is bounced to the owning agent.

---

## 7. Current findings the program must close

| ID | Finding | Owner |
|---|---|---|
| C1 | `TODO:` in Discussion/Conclusion + PDF | Agent 3 |
| C2 | PDF stale; lacks Phase 6 body | Agent 6 + 8 |
| C3 | Abstract ~405 words vs TOS 200; wrong class | Agent 3 + 7 + 6 |
| C4 | 21/41 refs unverified; `[REF-TODO]` | Agent 5 |
| C5 | Uncorrected 18.8% leads paper | Agent 3 |
| M1 | 69.4% per-trace selection is hindsight | Agent 3 |
| M2 | Effect size 0.0089 < 0.02 not foregrounded | Agent 3 |
| M3 | Corpus 68% short kernels | Agent 2 + 3 |
| M4 | 7/21 policies validated | Agent 2 |
| M5 | No power/MDE analysis | Agent 3 |
| M6 | Part 2 real-workload study not integrated | Agent 3 |
| P1 | No commits/integration | Agent 8 |
| P2 | Agent 4 reports contradictory | Agent 4 |

---

## 8. Owner checklist

- [ ] `main` byte-identical to baseline.
- [ ] Every accepted task is on `origin/dev` with a SHA in the integration log.
- [ ] No agent pushed `main`; no force-push in `dev` history.
- [ ] `make test`, `make verify`, provenance all pass on `dev`.
- [ ] No `TODO` / `[REF-TODO]` in source or PDF.
- [ ] PDF is newer than source and contains Phase 6.
- [ ] Abstract ≤200 words; TOS format/blinding matches confirmed policy.
- [ ] References fully verified or claims removed.
- [ ] 18.8% removed or explicitly uncorrected; power statement present.
- [ ] Named submission PDF outside git; release tag pushed.
- [ ] `reports/submission_readiness.md` names the final SHA and open blockers.

Only the owner decides when the release tag is made public.
