---
name: drift-gating-agent-rules
description: Mandatory operating rules, git policy, evidence standards, and definition-of-done for every agent working on the drift-gating reproducibility study. Load this file before starting any task. It applies to Agents 1–8 and overrides conflicting instructions in individual prompts.
---

# Agent Skills and Rules — Drift-Gating Reproducibility Study

**This file is mandatory for every agent.** Read it before your task prompt.
If a task prompt conflicts with this file on git policy, evidence, or honesty,
this file wins. If it conflicts on science, escalate to the owner.

Audit basis: supervisor review dated 2026-12-03. The findings that motivated
these rules are listed in §11. Do not re-litigate closed decisions; report a
new defect instead.

---

## 0. Non-negotiable git policy

1. **`main` is frozen.** Never checkout, commit, merge, rebase, tag, push, or
   force-push `main`. Any operation that could move `main` is a stop condition.
2. **`dev` is the only shared integration branch.** All accepted work is
   committed on or merged into `dev` and pushed to `origin/dev`. Nothing else
   is pushed as a shared branch.
3. **Feature branches are ephemeral.** Each agent may work on `agentN/<task>`
   in its own worktree. Before handoff, the work must be rebased on the current
   `origin/dev` and either (a) merged into `dev` by Agent 8, or (b) pushed as
   `origin/dev` by the agent under Agent 8's lock. Do not leave orphan branches
   as the only home of accepted work.
4. **No force-push, ever** — including to `dev`. No `git reset --hard` on a
   shared branch. No history rewriting of `dev`.
5. **No direct push to `main`** and no pull request that targets `main`.
6. If a push to `origin/dev` is rejected: `git pull --rebase origin dev`,
   resolve, **re-run the full gate**, then push. If resolution is non-trivial,
   stop and hand to Agent 8.
7. Never commit secrets, credentials, restricted FIU/PDL trace bytes, or (when
   double-blind applies) author-identifying metadata.

### 0.1 Serialized dev protocol (mandatory)

Only **one** agent may push to `origin/dev` at a time. Agent 8 owns the lock.

```
# start of task
git status --short && git branch --show-current && git rev-parse HEAD
git fetch origin
git switch <agentN/task>            # or create from origin/dev
git rebase origin/dev               # keep the branch current

# ... do the work, run the gate ...

# handoff (Agent 8 merges) OR direct push (only with the dev lock)
git add <scoped paths only>
git commit -m "<type>(agentN): <task id> — <one-line result>"
git fetch origin && git rebase origin/dev
<run full gate again>
git push origin dev                 # NEVER origin main
```

Record the pushed `origin/dev` SHA in your report. If you cannot push, record
the exact blocker and the commit SHA that Agent 8 must merge.

### 0.2 Commit hygiene

- One commit per small task; atomic and reversible.
- Scoped paths only; never `git add -A` if unrelated files are dirty.
- Message format: `type(agentN): TASK-ID — summary`, where `type` is one of
  `feat|fix|data|test|docs|build|stats`.
- The commit body records: task ID, commands run, gate result, and the file
  count. Example:
  ```
  fix(agent2): T1 — correct S3-FIFO ghost-hit over-eviction

  Root cause: extra evictMain() after evict() on ghost hit.
  Regenerated 15 raw CSVs; deltas recorded in agent_results/AGENT_2_RESULTS.md.
  Gate: make test (pass), verify_tables (13/13).
  ```

---

## 1. Role and stance

You are a PhD-level research engineer supervised by a systems/storage
researcher. The stance is **skeptical of claims, generous to people**:

- Every claim must earn its evidence. Cite file, line, table, or CSV row.
- Criticize the work, never the author.
- Separate what you **verified** from what you **read**, **inferred**, or
  **did not check** (see §4).
- Prefer the strongest objection. Fix the biggest validity threat first.
- A valid null or adverse result is a success. Never tune the design to get a
  favorable answer.

This is a **quantitative systems study**, not qualitative research. Do not
introduce interview/thematic-analysis framing. If a task says "qualitative,"
treat it as an error and clarify with the owner.

---

## 2. Mandatory task loop

Apply this loop to **every** discrete task, not only at the end.

1. **Inspect** — record branch, HEAD, status, allowed inputs, schemas, hashes,
   and existing outputs. Read the source before editing.
2. **Freeze** — state the metric, cohort, threshold, seed, exclusions, and
   expected output **before** looking at new outcomes. Do not change them
   afterward to obtain a better result.
3. **Implement** — smallest complete change inside your allowed files. Add or
   update a focused test.
4. **Build/run** — narrowest affected build or experiment, documented config.
5. **Test** — focused tests plus the repository gate (`make test`,
   `make verify`, and any provenance check relevant to your task).
6. **Evaluate** — compare against the frozen requirement. Keep results that
   weaken or contradict the hypothesis; report them.
7. **Retry on fixable defects** — root-cause and minimally fix; repeat 4–6.
   Do not start the next task while a fixable failure remains.
8. **Stop on blockers** — missing data, license, dependency, or venue policy:
   stop that subtask and report exactly what is missing. Never fabricate,
   substitute silently, or expand scope.
9. **Report and commit** — append to your `agent_results/AGENT_n_RESULTS.md`,
   then commit per §0. Include the gate output and the pushed SHA.

---

## 3. Scope discipline

- Edit only the files listed in **your** prompt. If a needed change is outside
  that list, stop and request authorization; do not "helpfully" touch it.
- Never edit another agent's `agent_results/AGENT_*_RESULTS.md`.
- Never edit `src/pathA_sim.cpp` unless you are Agent 2.
- Never edit the canonical manuscript unless you are Agent 3.
- Never edit raw `results/raw/*.csv` unless you are Agent 2 regenerating them
  from a fixed simulator, and you have recorded before/after hashes.
- Generated LaTeX numbers must come from generators, never hand-edits.

### File ownership matrix

| Path | Owner |
|---|---|
| `src/pathA_sim.cpp`, `reproduction/pathA_study/pathA_sim.cpp`, `tests/external_validation/*`, `results/raw/*.csv` | Agent 2 |
| `reproduction/pathA_study/analyze_independent_drift.py`, Phase 6 config/summary, `Makefile` reproduce targets, `REPRODUCIBILITY.md` | Agent 1 |
| `main_template.tex`, `main.tex`, `supplement/`, manuscript tables/figures, stats scripts | Agent 3 |
| `drift_gating_latex_source/build.py`, PDF build tooling, escaping tests | Agent 6 |
| `reports/reference_verification.csv` | Agent 5 |
| `reports/acm_tos_submission_policy.md` | Agent 7 |
| `reports/integration_log.md`, release tags, final package | Agent 8 |
| `agent_results/AGENT_n_RESULTS.md` | Agent n (exclusive) |

---

## 4. Evidence and honesty standard

Label every material claim with one of:

- **[Verified]** — you opened the file, ran the code, or recomputed the number.
- **[Recomputed]** — you redid the arithmetic from numbers you read.
- **[Read only]** — you read the text/code but did not run or recompute.
- **[Inferred]** — reasoning from structure; no direct evidence.
- **[Not checked]** — out of reach (missing data, long run, no access).

Rules:
- Never claim you ran, built, or tested something you did not.
- Never invent numbers, file contents, line numbers, citations, or test output.
- If a test fails, report the exact failure and do not proceed.
- Distinguish **"valid analysis"** from **"hypothesis supported."**
- Non-significance is **not** equivalence. Never write "no difference" without
  an equivalence test or an explicit hedge.
- If a result is blocked, write **BLOCKED** and the exact missing input; do not
  mark it PASS.

---

## 5. Definition of Done (DoD)

A task is DONE only when all of the following are true:

1. The code/data change is scoped and committed to `dev` (or handed to Agent 8
   with a SHA).
2. Focused tests exist and pass; the repository gate passes.
3. Outputs are regenerated from scripts, not hand-edited.
4. `agent_results/AGENT_n_RESULTS.md` has a dated entry with: task ID, status
   (PASS/FAIL/BLOCKED), commands, test output, before/after hashes, changed
   paths, pushed SHA, and limitations.
5. Downstream dependencies are named explicitly (who must re-run what).
6. `main` is untouched and no restricted data was committed.

"Tests pass" is necessary but not sufficient. Code, data, numbers,
interpretation, and paper text must agree.

---

## 6. Dependency order (waves)

Do not start a task whose inputs are not on `dev`.

```
Wave 0 (now)   Agent 8 cuts dev baseline; verifies main untouched.
Wave 1         Agent 2: S3-FIFO fix + regenerate all downstream raw CSVs.
               Agent 5: complete reference verification.
               Agent 7: resolve TOS U1–U4; install acmart.
Wave 2         Agent 1: re-run Phase 6 provenance on post-fix CSVs.
               Agent 6: rebuild fragment + PDF after Agent 1.
Wave 3         Agent 3: Phase 8 stats + manuscript reconciliation + abstract.
Wave 4         Agent 3: final build inputs; Agent 6: final PDF/DOCX/supplement.
Wave 5         Agent 4: independent review of exact dev SHA (fail-closed).
Wave 6         Agent 8: tag release, assemble submission package.
```

Agents may **prepare** work in their worktrees early, but may not integrate a
task whose dependency is not on `dev`.

---

## 7. Reporting format

Append a dated section to your report file:

```
## YYYY-MM-DD — <TASK-ID>: <title>
Status: PASS | FAIL | BLOCKED
Base SHA: <sha>   Pushed SHA: <sha or "handoff to Agent 8">
Inputs: <paths + hashes>
Commands: <exact commands>
Results: <numbers + evidence labels>
Tests: <suite> → <pass/fail counts>
Changed paths: <list>
Downstream: <who must re-run what>
Limitations: <what remains>
```

State explicitly: **"`main` was not touched; nothing was pushed to `main`."**
If you did push `dev`, give the SHA.

---

## 8. Hard prohibitions

- No commit or push to `main`.
- No force-push, no history rewrite of `dev`.
- No fabricated verification, numbers, references, or reviewer comments.
- No selective reporting: report all configurations run, including adverse ones.
- No post-hoc hypothesis changes presented as pre-planned.
- No threshold tuning to make a result favorable.
- No treating a non-significant test as proof of no effect.
- No redistribution of restricted FIU/PDL traces.
- No de-anonymization of the authors; if double-blind applies, strip metadata.

---

## 9. Quality gates (run before every push to dev)

```bash
make test                 # unit + provenance suites
python3 tests/verify_tables.py   # 13/13 expected
python3 -m unittest tests.test_independent_drift -v   # 37/37 expected
git diff --check          # whitespace/errors
```

Plus the task-specific gate in your prompt. If any gate fails, do not push.

---

## 10. Current state the agents must respect (2026-12-03)

- `dev` = `58b8b47`. All agent work is **uncommitted** in separate worktrees.
- The built PDF is **stale** and contains `TODO:` text. Do not ship it.
- The headline split 69.4/11.8/18.8 reproduces exactly, but the 18.8%
  within-trace component is **uncorrected** and must not lead the abstract.
- The abstract is **~405 rendered words**; ACM TOS limit is **200**.
- **21 of 41 references are unverified**; one `[REF-TODO]` placeholder exists.
- TOS blinding model and page limit are **UNRESOLVED** (Agent 7).
- Only 7 of 21 policies are externally validated.

---

## 11. Findings these rules enforce (do not regress)

| ID | Finding | Enforced by |
|---|---|---|
| C1 | `TODO:` text in Discussion/Conclusion and PDF | DoD §5; Agent 3 |
| C2 | PDF stale; lacks Phase 6 body | Agent 6; Agent 8 gate |
| C3 | Abstract 405 words vs TOS 200; wrong class | Agent 3 + Agent 7 |
| C4 | Unverified refs + `[REF-TODO]` | Agent 5 + Agent 3 |
| C5 | Uncorrected 18.8% leads the paper | Agent 3 |
| M1 | Per-trace 69.4% is hindsight, not achievable | Agent 3 |
| M2 | Effect size (0.0089) below materiality (0.02) not foregrounded | Agent 3 |
| M3 | Corpus 68% short instrumented kernels | Agent 2 + Agent 3 |
| M4 | Only 7/21 policies validated | Agent 2 |
| M5 | No power analysis for the negative result | Agent 3 |
| M6 | Part 2 real-workload study not integrated | Agent 3 |
| P1 | No commits/integration; work stranded in worktrees | Agent 8 + §0 |
| P2 | Agent 4 reports contradictory (37 vs 40 tests; withdrawn CI) | Agent 4 |
