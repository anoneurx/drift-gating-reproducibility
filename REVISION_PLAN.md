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

## Working rules (apply to every remaining task)
1. No invented numbers: every number in the paper comes from a file in `results/` produced by a script in the repo.
2. Pre-registered analyses run exactly as written in PREREGISTRATION_HOLDOUT.md / PLANTED_CONTROL_V2_SPEC.md. Any change is a logged deviation (WORKLOG.md + results/holdout/DEVIATIONS.md), never a silent edit.
3. Every result is reported whichever way it falls, including failed hypotheses.
4. Exploratory vs confirmatory is labelled in the text for every analysis.
5. Never delete or overwrite user data; back up before regenerating a file by hand.
6. Long jobs run as systemd user services (systemd-run --user; setsid nohup was not enough: session teardown killed them twice); never rebuild the simulator while simulations run.
7. One task at a time: finish, verify (build, make verify, check_paper_numbers.py), record (WORKLOG, CHANGELOG_AGENT, claims_to_sources), commit.
8. Pushing only to branch fix/audit-p0; merging to main is the authors' decision.

## TODO (status as of 2026-12-10 12:40)
| # | Task | Audit issue | Status |
|---|---|---|---|
| T0 | Commit pending T8 text edits | #5 | done (9e2dbbd) |
| T1 | 17 vs 19 controllers; Holm m=17; text | #6 | done (2b8a296) |
| T3 | modern6 state-aware beam; side-by-side | #2, #7 | done (861b947) |
| T4 | Pre-registration (held-out + planted v2), pushed before data | #1, #4, #8 | done (625925b) |
| T8a | HAP to Sec 3 + per-step table; 17/4 wording | framing | done (861b947) |
| T2 | Matched-span libCacheSim cross-check of 21 policies | #3 | done |
| T5a | Fetch held-out corpus (53 traces by seeded rule) | #4 | done |
| T5b | Run held-out P1-P6 + controllers (run_holdout.py) | #4 | done |
| T5c | Pre-registered analysis (analyze_holdout.py) | #4 | done |
| T6 | Planted control v2 run + summary | #1 | done |
| T7 | Published-claim audit, libCacheSim LeCaR/Cacheus vs ARC/LRU (S3) | impact | done |
| T8b | Paper: Validation section (T2), Planted v2 section, Held-out section, Published-claim section | all | done |
| T8c | Paper: abstract, intro contributions, discussion/limitations, conclusion rewritten around HAP + confirmatory result | framing | done |
| T8d | Supplement: matched libCacheSim table, planted v2 power curve, held-out per-stratum tables | all | done |
| T9a | README title/results, REPRODUCIBILITY, STATUS, CHANGELOG_AGENT, claims_to_sources | #5 | done |
| T9b | Rebuild main + supplement; make verify; check_paper_numbers; 0 undefined refs; page count | gate | done |
| T9c | Commit, push, open PR to main; final readiness verdict + checklist | #5 | done (this commit) |

## Needs the authors (cannot be done by the agent)
- Merge the PR into main (paper links to main).
- Zenodo: enable GitHub integration and create a release -> DOI; put DOI in Data availability.
- Optional: mirror PREREGISTRATION_HOLDOUT.md to OSF (git push timestamp is the registration record used).

## Phase 2 (2026-12-10): toward 9+ — rules unchanged (no invented numbers; pre-specify before running; report negatives; backups; paper trail)
| # | Task | Status |
|---|---|---|
| R0 | Redis replay client (pipelined SET NX GET, paced, live CONFIG SET switching) + engineering pilot (capacity calibration only) | done (value byte 'x', calibration prefix fix: DEVIATIONS 2026-12-10) |
| R1 | PREREG_ADDENDUM_REALSYSTEM.md committed + pushed before any Redis outcome is computed | done (d541f67) |
| R2 | Redis study: static x2 repeats + live replay-oracle schedule, 53 traces x 3 caps; overhead microbenchmark | done: RS1-RS4 supported (results/redis_study/) |
| B1 | Re-fetch held-out prefixes with object sizes; size-aware simulator (LRU, CLOCK, SIEVE, S3-FIFO, 2Q) P1/P2/P6 byte-capacity | done (53/53 sized prefixes; unit-size check vs pathA_sim) |
| B2 | Byte study run + analysis (pre-specified in same addendum) | done: BH1, BH2 supported (results/bytesim/) |
| C1 | Second published-claim audit (S3-FIFO SOSP'23, SIEVE NSDI'24 headline comparisons) via libCacheSim, P5 inference; sized secondary | done: P5 changes one verdict (SIEVE-ARC byte MR) |
| U1 | Upper-bound attempt for state-carrying switching (theory; reported only if proven) | not attempted: no tractable bound found; paper keeps Belady MIN as offline reference only |
| W1 | Paper: real-system + byte sections, trim to <=28 pp, final gate, push, PR update | done: 30 pp after moving drift metrics, H1 table, cost-sweep table and Pareto figure to the supplement |
