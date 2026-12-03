# Agent 2 — Policy Validation and Trace-Corpus Results

**Agent:** Agent 2
**Worktree:** `/home/kashie/Sem 5/research-agent2`
**Branch:** `agent2/validation-corpus`
**Base and final HEAD:** `58b8b47` (no new commits)
**Date:** 2026-12-03

**Isolation:** `main` was not checked out, modified, merged, or pushed.
Nothing was committed or pushed. No manuscript, no study config, and no file
owned by Agent 1/Agent 3 was edited. Per Owner Gate A Decision 1
("S3-FIFO raw refresh — PROMOTE"), `results/raw/*.csv` were regenerated in
place from the fixed simulator (15 tracked CSVs changed; see Section 2);
**Agent 1 must re-run Phase 6 provenance** on the promoted outputs.

Detailed technical reports:

- `reports/policy_validation_report.md` (Tasks 1, 2, 4)
- `reports/trace_corpus_report.md` (Task 3)

---

## 1. Task status

| Task | Status | Basis |
|---|---|---|
| 1. Reproduce/explain S3-FIFO | **PASS** | Reproduced +93/+463/+68; event-level cause; minimal fix; regression test; 77/77 with explicit `lround` reference |
| 2. Expand/narrow external validation | **BLOCKED** | libCacheSim not installed; installing without owner approval forbidden; blocked-path artifacts only |
| 3. Audit trace corpus | **PASS** | 88/88 manifest rows match trace bytes; 88-row metadata table; tested; >=40-window claim evaluated honestly |
| 4. Audit calibrated transition cost | **PASS** | Estimator and causal scope audited; 9/9 interpretation tests; no physical/causal overclaim |

Task 2 is intentionally reported as blocked, not passed: the task states that a
missing external oracle is a documented limitation, not validation.

---

## 2. Task 1 — S3-FIFO discrepancy

### Reproduction

Pre-fix discrepancies (same traces, capacities, warm-up, evaluation region):

| Trace | C | Pre-fix C++ | Reference | Difference |
|---|---:|---:|---:|---:|
| `synth_zipf` | 10 | 2136 | 2043 | +93 (+4.55%) |
| `bfs_s101` | 11 | 62847 | 62384 | +463 |
| `btree_s101` | 565 | 86879 | 86811 (banker's `round`) | +68 |

### Cause (proved with event trace)

1. **Bug:** on a ghost hit, pre-fix C++ called `evictMain()` after `evict()`.
   `evict()` had already made room, so the extra eviction left
   `|S| + |M| = C - 1` after re-inserting the ghost hit. Event evidence:
   `bfs_s101`, `C=11`, first divergence at index 176/page 9; old total 10,
   fixed total 11; first miss divergence at index 263/page 14; final old 62847
   vs fixed/reference 62384. Full trace:
   `tests/external_validation/s3fifo_divergence_evidence.txt`.
2. **Convention:** `S_cap = 10% of C` tie-break. C++ `lround` (half away from
   zero) vs Python `round` (banker's). Affects only `C % 10 == 5`; in the 11
   validation configs only `C=565` (57 vs 56). The available project and
   reference documentation does not specify this tie-break.

### Fix

Removed the ghost-hit extra `evictMain()` in `src/pathA_sim.cpp`; copied
byte-identically to `reproduction/pathA_study/pathA_sim.cpp`. Added an explicit
`small_cap_mode="lround"` option to the Python reference for bit-for-bit
comparison without silently changing its default.

### After-fix evidence

- `tests/external_validation/independent_reference_validation.csv`: 77 rows.
  Under Python default `round`, 76/77 match; only `btree_s101`, `C=565`,
  S3-FIFO is +42 (86853 vs 86811), fully explained by the tie-break.
- `run_cross_validation.py --check` (explicit `lround`): **77/77 match**.
- `tests/external_validation/test_cross_validation_zero_diff.py` (2/2 pass,
  ~85 s) asserts the same result through the real binaries: exactly 77
  comparisons across exactly the 7 validated policies, with **0** miss-count
  difference on every row.
- Rounding-only controlled experiment at `C=565` with the fixed ghost rule:
  `lround` -> `S_cap=57`, 86,853 misses; `round` -> `S_cap=56`, 86,811 misses
  (`+42`); both modes agree at `C=10` and `C=11`. This isolates cause (b) from
  cause (a) in `s3fifo_divergence_evidence.txt`. The pre-fix `btree_s101`
  `+68` decomposes as `+26` from the ghost bug (measured under the `lround`
  reference) plus `+42` from the tie-break convention.
- Corpus impact over 264 trace-capacity pairs:
  mean S3-FIFO miss ratio `0.516655170 -> 0.516589650`
  (delta `-0.000065520`); 153 pairs changed (100 lower, 53 higher),
  111 unchanged; max `|delta| = 0.0025`
  (`prog_bfs_s202`, `C=11`: 0.229376 -> 0.226876).
- Regression test `S3-FIFO ghost hit keeps cache full (C=50)` passes post-fix
  (18/18); the recorded pre-fix run failed with
  `ghost_full=104 violations=59`.

### Committed raw-result hashes and affected reruns

All 25 tracked `results/raw/*.csv` files were hashed from `HEAD` before the
fix. The full pre-fix table is in `reports/policy_validation_report.md` and
`/home/kashie/agent2_scratch/pre_fix_raw_csv_sha256.txt`. Pre-promotion
snapshot and hashes are preserved at
`/home/kashie/agent2_scratch/results_raw_pre_promote/` and
`/home/kashie/agent2_scratch/pre_promote_raw_csv_sha256.txt`.

**Promotion (Owner Gate A Decision 1):** per Owner decision, the post-fix
rerun was promoted into `results/raw/`. The repo script
`reproduction/pathA_study/run_downstream_reruns.sh` was created and run with
`PATH_A_TMP=/home/kashie/agent2_scratch`, building `src/pathA_sim` from the
fixed source and regenerating, in dependency order: `oracle_policy.csv`,
`oracle_summary.csv`, `oracle_summary_w100000.csv`, `policy_pool_static.csv`,
`policy_pool_oracle.csv`, `cost_sweep.csv`, `ctrl_diag.csv`, `finesweep.csv`,
`shadow_ranking.csv`, `pool21.csv`, `controllers.csv`, `live_oracle.csv`,
`live_oracle_calibration.csv` (W=5k..100k), `switch_cost_calibration.csv`, and
`calibrated_oracle.csv`, plus `results/reproduced_statistics/switch_cost_model.json`.
Exact command:

```bash
PATH_A_TMP=/home/kashie/agent2_scratch reproduction/pathA_study/run_downstream_reruns.sh
```

**15 tracked `results/raw/*.csv` changed; all other `results/raw/*.csv` are
byte-identical.** **`src/pathA_sim.cpp` is NOT rebuilt into the committed
`reproduction/pathA_study/pathA_sim` binary and no push occurred.** **Agent 1
MUST re-run Phase 6 provenance** on the promoted `results/raw/` outputs. The
regeneration also rewrites pure timing columns where present
(`ns_per_ref`, `shadow_cpu_ns`, `us_per_eval`, `migration_us_*`); those are
run-to-run noise, not a S3-FIFO effect.

### New SHA-256 hashes for all affected files

| File | New SHA-256 |
|---|---|
| `results/raw/calibrated_oracle.csv` | `b602f82c2dd3dd39f3ae8865af47fe0d51d59097a55411c9f93f0fe2fe4cd5ab` |
| `results/raw/controllers.csv` | `1b14ca834d89fdf0a3ba03213e448399fe43e7a635f0c66a9191912d1c87865e` |
| `results/raw/cost_sweep.csv` | `ac3e55b2681e348120729732f0d378f2de4a637ab1a09da141df3003d245db11` |
| `results/raw/ctrl_diag.csv` | `1ded4b57c3c91fa28d360c00f33284b14c75f1bc3554ddf0cd47d8b32d9005c0` |
| `results/raw/finesweep.csv` | `70c0e76eb37d6bb8e0932fa0eb458891174332232b8579cb6981eb5eaac17d53` |
| `results/raw/live_oracle.csv` | `5e3a26d967f3b700b07557b3dd4094998a68bc1519bbbcf7a60018e66f87c14d` |
| `results/raw/live_oracle_calibration.csv` | `d4336e8f0399a5a7fd43e45de33aa98ef031ae95b0817a4991de15370cc946db` |
| `results/raw/oracle_policy.csv` | `b0913fac4b3fa6e94f1ce65b00c4606a7f7c6bf64159b4d199ffcdee2b41c0b3` |
| `results/raw/oracle_summary.csv` | `4cb1c0d0bb513964a8bcf801fecd45e27685ac986d9fe3c9960ab5106e214e17` |
| `results/raw/oracle_summary_w100000.csv` | `568b1a0f4889a7178a677e908cc9b408c3e199aa865f7068226117ab14cbd992` |
| `results/raw/policy_pool_oracle.csv` | `e7dc1b3f3c3086de0214263da34bdc77afb69ea98c76b9940bca4407dc219292` |
| `results/raw/policy_pool_static.csv` | `2eb656ea4a9f2d95052c35522e121ddddea71e53f1620e4b73cbed6cbf4bb800` |
| `results/raw/pool21.csv` | `14c3b89991a9eae7121734f11335f5eff1f8f5cdd64ba6677c1bb560c0552877` |
| `results/raw/shadow_ranking.csv` | `f17e7eb7542bb263b63d85e7b071ffc252bf38eb842a81a3d9dbd55a37ad7515` |
| `results/raw/switch_cost_calibration.csv` | `750157dccd4c8b7b01f269b125f43a062ced22a03ef84bd5fcf7ea402db9fca5` |
| `results/reproduced_statistics/switch_cost_model.json` | `2df279ea0c0bf22bf5bd6c5b7a96069efe7011513dc5b02906af17515d454ee7` |

Oracle study rerun
(`run_study.py --mode oracle`, W=50k and W=100k, 264 trace-capacity pairs,
manifest byte-identical at `411f2a6e...`):

- `oracle_policy.csv`: 5,544 rows, keyset unchanged. S3-FIFO changed on
  153/264 rows (100 lower, 53 higher, 111 equal); all non-S3-FIFO rows
  unchanged. `total_miss` delta min `-625`, median `0`, mean `-16.70`,
  max `+216`; miss-ratio delta min `-0.002500`, mean `-6.552e-5`,
  max `+0.000480`.
- `oracle_summary.csv` (W=50k): `s3fifo_miss_ratio` changed on 306 rows;
  `best_static` changed on 0; `oracle_switches` changed on 3 (`pdl_alibaba`
  0.01 7->8, `prog_hashmap_s101` 0.05 4->3, `sqlite_oltp_scan_s202` 0.01
  8->7); `oracle_miss_ratio` changed on 34 rows (min `-0.000148`, max
  `+0.0000467`); `net_gain_vs_s3fifo` changed on 293 rows.
- `oracle_summary_w100000.csv`: `s3fifo_miss_ratio` changed on 298 rows;
  `best_static` changed on 2 rows (`prog_unionfind` 5% WSS, S3-FIFO -> 2Q at
  cost 0 and 205); `oracle_switches` changed on 1 row (`python_etl_s202`
  0.05: 1->2).

The scratch rerun paths and row-by-row comparison are recorded in
`reports/policy_validation_report.md`. These deltas are small but real; per
Owner decision the regenerated outputs are now promoted into `results/raw/`
(see Section 2 promotion block and new hashes above). **Agent 1 must re-run
Phase 6 provenance.** Manuscript numbers remain stale.

Policy-pool and sensitivity reruns (pre-promote vs regenerated comparison;
now promoted into `results/raw`):

- `policy_pool_static.csv`: 8,712 rows, keyset unchanged; only S3-FIFO rows
  change (459 rows: min `-625`, median `-5`, total `-13,230`, max `+216`).
  All 20 other policies are unchanged, confirming the fix is isolated.
- `policy_pool_oracle.csv`: 4,752 rows, keyset unchanged; `oracle_miss_ratio`
  changes on 741 rows (min `-0.000984`, mean `-6.27e-5`, max `+0.000272`);
  `oracle_switches` changes on 68 rows.
- `cost_sweep.csv`: 3,960 rows, keyset unchanged; `oracle_miss_ratio` changes
  on 453 rows (min `-0.000459`, mean `-1.355e-5`, max `+0.000492`);
  `oracle_switches` on 54; `net_gain_vs_s3fifo` on 2,212.
- `ctrl_diag.csv`: 792 rows, keyset unchanged; controller `miss_ratio` changes
  on 195 rows (min `-0.028211`, mean `-0.000159`, max `+0.00758`);
  `switches` on 37; `s3fifo_frac` on 50.
- `controllers.csv` (clean pre-fix-binary vs fixed-binary, 21 controllers):
  5,544 rows, keyset unchanged; `total_miss` changes on 1,124 (min `-76,199`,
  median `-6`, mean `-422.27`, max `+4,276`); `miss_ratio` on 1,124
  (min `-0.169331`, max `+0.009502`); `switches` on 108; `eval_refs` on 0.
  The committed CSV had only 18 controllers, so it was not used as the
  baseline.
- `finesweep.csv`: 11,088 rows, keyset unchanged; `best_static` changes on 0
  rows, `best_static_miss_ratio` on 324, `s3fifo_miss_ratio` on 6,309,
  `oracle_miss_ratio` on 1,406 (min `-0.000459`, max `+0.000492`).
- `shadow_ranking.csv`: 528 rows; `evals` unchanged, `top1_agree` changes on
  50, `shadow_picks_s3` on 46, `true_best_s3` on 44.
- `pool21.csv`: 264 rows; controller `miss_ratio` changes on 48 (min
  `-0.003032`, max `+0.001112`), `switches` on 17. `ns_per_ref` is timing
  noise on every row and is not interpreted.
- `calibrated_oracle.csv`: 2,640 rows; `oracle_miss_ratio` changes on 183
  (min `-0.001948`, max `+0.000267`), `oracle_switches` on 19, `best_static`
  on 2 (`prog_unionfind` 5% WSS, W=100k, S3-FIFO -> 2Q).
- `live_oracle.csv` (W=50k): 528 rows; `extra_misses_total` changes on 19
  (min `-53`, max `+335`), `extra_misses_after_switch` on 19 (min `-53`,
  max `+521`), `switched_windows` on 3.

The full metric-by-metric table is in
`reports/policy_validation_report.md`. The canonical `switch_cost_calibration.csv`,
`live_oracle_calibration.csv`, `live_oracle.csv`, and `calibrated_oracle.csv`
were regenerated with the full W=5k..100k live sweep and recalibration (see
promotion block); new hashes are listed above. **Agent 1 must re-run Phase 6
provenance.**

### Commands

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/trace_s3fifo_divergence.py

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/run_cross_validation.py --check

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/run_cross_validation.py \
  --csv tests/external_validation/independent_reference_validation.csv

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/test_s3fifo_regression.py
```

### Scientific conclusion

The gap was an over-eviction implementation bug plus one unspecified rounding
convention. The fix is correctness-preserving. Per Owner Gate A Decision 1,
the `results/raw/*.csv` outputs were regenerated in place (see promotion block
above); manuscript numbers remain stale and **Agent 1 must re-run Phase 6
provenance**.

---

## 3. Task 2 — External validation

### Status: BLOCKED

Probe (re-run 2026-12-03): Python 3.14.7; no importable `libcachesim` module,
no `cachesim` / `libCacheSim` / `CacheSim` executable, and
`pip show libcachesim` reports not found. Installing dependencies without
owner approval is forbidden, so none was attempted.

Artifacts:

- `configs/libcachesim_validation.json` — frozen traces, capacities, warm-up,
  measured interval, reference semantics, status `blocked`, exact unblock
  requirement (owner-supplied pinned libCacheSim + matched adapter).
- `reproduction/pathA_study/run_libcachesim_validation.py` — probe + blocked
  path; writes no numbers and exits 2.
- `results/raw/libcachesim_validation.csv` — one blocked-status row with empty
  numeric fields.
- `tests/external_validation/test_libcachesim_validation.py` — 4/4 pass.

Commands:

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/run_libcachesim_validation.py --check
# CONFIG OK

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/run_libcachesim_validation.py
# BLOCKED, exit 2, blocked-status CSV only

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/test_libcachesim_validation.py -v
# 4 tests OK
```

### Validated vs unvalidated policies

- Independently validated (7): **LRU, FIFO, ARC, S3-FIFO, SIEVE, 2Q, CAR**.
- Not externally validated (14): **CLOCK, LFU-A, MRU, LeCaR, LPR-style,
  W-TinyLFU, LHD, LIRS, CLOCK-Pro, CACHEUS, 3L-style, MGLRU-style,
  DIP-set-duel, LRB-style.**
- Four unvalidated entries (`LPR-style`, `3L-style`, `MGLRU-style`,
  `LRB-style`) are style approximations, not canonical implementations.
- Recommended smallest defensible headline pool: **`modern6` = {LRU, 2Q,
  S3-FIFO, ARC, CAR, SIEVE}**. `controller6` still includes unvalidated LFU-A
  and MRU, so controller6 claims must be labeled conditional.

### Scientific conclusion

No external-oracle claim can be made. The repository now states the blocker
and the validated/unvalidated boundary honestly.

---

## 4. Task 3 — Trace-corpus audit

### Status: PASS

Outputs:

- `configs/trace_corpus_audit.json`
- `reproduction/pathA_study/audit_trace_corpus.py`
- `results/raw/trace_corpus_audit.csv` (88 rows)
- `results/reproduced_statistics/trace_corpus_audit.json`
- `tests/test_trace_corpus_audit.py` (9/9 pass)

Commands:

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/audit_trace_corpus.py

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/audit_trace_corpus.py --check

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/test_trace_corpus_audit.py -v
```

### Key results

- **88 traces / 30 families**, **37,897,896 references** total.
- Sources: 60 `instrumented_program`, 12 `fiu_public`, 6 `pdl_public`,
  10 `real_app_pageref`.
- **88/88 manifest rows match actual trace bytes** for references, WSS,
  max page id, and `np = max_id + 1`.
- Per-trace references: min 300,000; median 300,000; max 2,290,995.
- Compulsory miss fraction (distinct/references): min 0.000383, median 0.013657,
  max 0.731385 (`pdl_cloudphysics`).
- Evaluation windows at W=50k: **only `git_repo_s202` reaches 43**; coverage is
  `>=40: 1`, `10-39: 7`, `5-9: 80`, `1-4: 0`, `0: 0`.
- Family structure: 15 instrumented families x 4 seeds; 6 FIU families x
  train/test; 6 PDL singletons; 3 real-app families (git 2, python 2,
  sqlite 6).
- Every row carries a trace SHA-256, so the table traces back to exact bytes.

### License constraints

- `instrumented_program` and `real_app_pageref`: CC-BY-4.0, locally generated,
  redistributable.
- `fiu_public` and `pdl_public`: upstream-only in this worktree; do not
  redistribute.
- No new production traces were fetched. No converter was invented; the owner
  must supply source paths or approve exact public sources and licensing.

### Scientific conclusion

The corpus supports corpus-descriptive statements and window-feasibility
claims, not a general >=40-window claim at W=50k. Only one real-application
trace meets that requirement; 80/88 traces provide 5-9 windows. The corpus is
kernel-heavy (60/88 traces) and its family-level observations are correlated
seed variants, not 60 independent workloads. Long-trace coverage is a
limitation, not filled with synthetic estimates.

---

## 5. Task 4 — Calibrated transition-cost interpretation

### Status: PASS (audit)

Audit test: `tests/external_validation/test_switch_cost_interpretation.py`
(9/9 pass).

### What the estimator is

For each `(trace, capacity, window)` pair-window, the zero-cost DP schedule is
run in a live state-carrying cache; at each switch, resident pages and coarse
access counts are migrated with `load()`. With `L_w` = live misses and `D_w` =
independent-replay misses of the chosen policy in window `w`:

```text
extra_after = sum over switch windows w>0 of (L_w - D_w)
signed = extra_after / switched_windows
empirical_cost = max(0, signed)   if switched_windows > 0, else 0
```

The window-p90 scenario is the per-window 90th percentile of positive
`empirical_cost` values.

### Verified facts

- 1,320 pair-windows; 865 with an observed switch; 849 positive; 13 negative;
  3 zero; 455 no-switch rows assigned 0 with status
  `no_switch_at_zero_cost`.
- `empirical_cost == max(0, signed)` in all 865 switched rows.
- Positive part is applied to the net mean: negative window differences cancel
  first. 239 rows have `abs_extra > signed`; most negative signed value
  `-4306.5` misses/switch.
- p90 is **not** an upper bound: 88/849 positives exceed their window p90;
  global p90 1,353 vs max 11,481.
- **In-sample reuse:** `run_calibrated_oracle.py` passes each pair-window's own
  cost back to the DP on the same pair-window. All 2,640 calibrated-oracle rows
  reproduce the source value exactly.
- **Endogeneity:** with zero switch cost, `solveDPOracle` reduces to a
  per-window argmin with ties favoring staying. A switch therefore implies the
  new policy had strictly fewer independent-replay misses in that window. The
  measured divergence is conditioned on DP-selected switch windows.
- **Physical cost is separate:** `switchTo()` medians are 9.22, 23.68, 241.82,
  and 648.90 microseconds at `C = 64, 512, 4096, 16384`; the miss model has no
  conversion from them.
- All empirical costs are below their window length, so
  `switching_impossible_by_window` is 0 everywhere. The separate `beta=1`
  full-refill charge exceeds the window for 33/19/6/2/0 pairs at
  `W=5k/10k/25k/50k/100k`.

### Precise statement

> The calibrated miss penalty is the positive part of the mean signed
> difference between live state-carrying execution and independent-replay
> misses in the window immediately following a switch, over switch points
> selected by the zero-cost hindsight DP. It is an observational, in-sample,
> post-switch schedule/replay divergence proxy.

### Claims it cannot support

- Not an isolated causal effect of metadata migration.
- Not the cost of an arbitrary or exogenous switch.
- Does not include ghost/auxiliary policy state not transferred by `load()`.
- Not a physical time, bandwidth, or energy cost.
- Not a long-run steady-state cost after the first post-switch window.
- The p90 is not a worst-case or per-pair upper bound.

The manuscript, `REPRODUCIBILITY.md`, and `RESEARCH_ROADMAP.md` already use the
correct "observational proxy / not isolated causal cost" language. The
`run_live_oracle.py` docstring and the `live` branch comment in
`src/pathA_sim.cpp` say "measured state-transfer penalty"; those code comments
should eventually be aligned, but they are outside this task's allowed edit
set and were not changed.

---

## 6. Files changed

No commits were made. Status at final check: 20 modified tracked files and
21 untracked files (git prints 20 untracked entries because `reports/` and
`agent_results/` are directories). Per Owner Gate A Decision 1, 15
`results/raw/*.csv` plus `results/reproduced_statistics/switch_cost_model.json`
were regenerated; see Section 11 for the exact `git status --short`.

### Modified

| File | Purpose |
|---|---|
| `src/pathA_sim.cpp` | Remove ghost-hit over-eviction; document invariant |
| `reproduction/pathA_study/pathA_sim.cpp` | Byte-identical copy |
| `tests/external_validation/ref_policies.py` | Explicit `small_cap_mode` tie-break |
| `tests/external_validation/run_cross_validation.py` | `--check`/`--csv`, `PATH_A_TMP` |
| `tests/validate_simulator.cpp` | Ghost-hit capacity regression test |

Source-level edits above; additionally **15 tracked `results/raw/*.csv`**
(`calibrated_oracle`, `controllers`, `cost_sweep`, `ctrl_diag`, `finesweep`,
`live_oracle`, `live_oracle_calibration`, `oracle_policy`, `oracle_summary`,
`oracle_summary_w100000`, `policy_pool_oracle`, `policy_pool_static`, `pool21`,
`shadow_ranking`, `switch_cost_calibration`) and
`results/reproduced_statistics/switch_cost_model.json` were regenerated per
Owner Gate A Decision 1 (exact `git status` in Section 11).

### New

| File | Purpose |
|---|---|
| `configs/libcachesim_validation.json` | Frozen Task 2 config, status blocked |
| `reproduction/pathA_study/run_libcachesim_validation.py` | Blocked-path runner |
| `reproduction/pathA_study/run_downstream_reruns.sh` | Promote post-fix rerun into `results/raw/` |
| `results/raw/libcachesim_validation.csv` | Blocked-status row, no numbers |
| `tests/external_validation/independent_reference_validation.csv` | 77-row after-fix comparison |
| `tests/external_validation/measure_s3fifo_corpus.cpp` | 264-pair before/after runner |
| `tests/external_validation/s3fifo_corpus_impact.csv` | 264-pair corpus impact |
| `tests/external_validation/s3fifo_divergence_evidence.txt` | Event-level proof of both causes |
| `tests/external_validation/trace_s3fifo_divergence.py` | Event-trace and rounding-case generator |
| `tests/external_validation/test_cross_validation_zero_diff.py` | 7-policy / 77-comparison zero-diff regression |
| `tests/external_validation/test_s3fifo_regression.py` | S3-FIFO regression test |
| `tests/external_validation/test_libcachesim_validation.py` | Task 2 sanity test |
| `tests/external_validation/test_switch_cost_interpretation.py` | Task 4 audit test |
| `configs/trace_corpus_audit.json` | Frozen Task 3 config |
| `reproduction/pathA_study/audit_trace_corpus.py` | Trace-corpus audit runner |
| `results/raw/trace_corpus_audit.csv` | 88-row metadata table |
| `results/reproduced_statistics/trace_corpus_audit.json` | Trace-corpus summary |
| `tests/test_trace_corpus_audit.py` | Task 3 tests |
| `reports/policy_validation_report.md` | Task 1/2/4 report |
| `reports/trace_corpus_report.md` | Task 3 report |
| `agent_results/AGENT_2_RESULTS.md` | This report |

---

## 7. Checksums (SHA-256)

| Artifact | SHA-256 |
|---|---|
| `src/pathA_sim.cpp` | `4f582f682b610c8d3a534ed3743c11401470ad4d7612162d094e7a5aaa10c776` |
| `reproduction/pathA_study/pathA_sim.cpp` | `4f582f682b610c8d3a534ed3743c11401470ad4d7612162d094e7a5aaa10c776` |
| `tests/external_validation/ref_policies.py` | `9797f62b649395149726134989a4a3c5b777af8001885dd2240e1bc4b4d4986b` |
| `tests/external_validation/run_cross_validation.py` | `2cf310b10b522239b41818ce7839ccc0b45c90090ec7da7af8a1582a57c819aa` |
| `tests/validate_simulator.cpp` | `e673ebf0599c16cec4c0c844a1fd5f92989c88cbd51bdfc8c4d0936941f1f878` |
| `configs/libcachesim_validation.json` | `2f5a064f4dd5f28c5aafdff6b03da070d3bdb30883556e11f7837a3004a0a4ae` |
| `reproduction/pathA_study/run_libcachesim_validation.py` | `80c70c903eb79225103a26aabb769c479dbf4d3bccdf3162697fed938cc84fcb` |
| `results/raw/libcachesim_validation.csv` | `e84f382f8c0833ee2f77e460951a2611912cf7635685b4b815efddbcd6bb9321` |
| `tests/external_validation/independent_reference_validation.csv` | `39285f98cbac49d3abfbace65696100b4a1a7a4fa7606d64d0ec5b1ee695c235` |
| `tests/external_validation/measure_s3fifo_corpus.cpp` | `09ca58922e7b208a7d3f41d7a5bbb45fe34ecff8c45912bc70484b9cdf2d8b09` |
| `tests/external_validation/s3fifo_corpus_impact.csv` | `22a8018f4a9abc0fe618543bd5593fb2a545e80b41faa48371a253e6a69f40d8` |
| `tests/external_validation/s3fifo_divergence_evidence.txt` | `549f5e62b96fcbd8512d6634ec8ba4f1b84b561aa4cccbd771768e9298370b33` |
| `tests/external_validation/trace_s3fifo_divergence.py` | `08b6b7efdf4e48fcd3744ccb0059334a33b25fb2ad6c257f249522e06aca3b7f` |
| `tests/external_validation/test_cross_validation_zero_diff.py` | `d7a71ecbbc56b536608ff1c9610d8484fce800dd81480753486ecda67d68351a` |
| `tests/external_validation/test_s3fifo_regression.py` | `a92b9ddcbb7bc3109cf97c7be2e4d9b7e67e17e3cd2a0f5daf33448e6d10defc` |
| `tests/external_validation/test_libcachesim_validation.py` | `d63255548ec123783b86531e679761931f40ea11d40f0b9536b47ece8850aec4` |
| `tests/external_validation/test_switch_cost_interpretation.py` | `88fecef7b8318cfaa24e0cf97f3eb79e06f124651a255c8fd51e9a97399c681b` |
| `configs/trace_corpus_audit.json` | `46dda66cc80a0295324aa51d157038f2dd40f80d8868b998e2e574927cbfb120` |
| `reproduction/pathA_study/audit_trace_corpus.py` | `0478034cb789594fbcca49c9d223d33b55e131adbef9bc8d8d7294313b4989a8` |
| `results/raw/trace_corpus_audit.csv` | `e847e06aaa378007aea71729f8312abbafcdec5604a21e27ecbfee8bce0fc18d` |
| `results/reproduced_statistics/trace_corpus_audit.json` | `2bfcc6690f54e9a41e5cbe5ae7a96bf08ab7871be93f9833f13f0dfecc684814` |
| `tests/test_trace_corpus_audit.py` | `97e702426ce5bd8115f80bc77f6a484ea7ee8e4a7db6352a3b0808de61b52242` |
| `reports/policy_validation_report.md` | `18ecffe50ae69b7f33819c4191a83596c5a4f264bd50215f6576af5adc0d7d58` |
| `reports/trace_corpus_report.md` | `2dd820e012867f77d1e5353f54aaf05740fb62b5f469a9a2be2da2d6c3665e1d` |
| `results/raw/manifest.csv` (input) | `411f2a6e4584715b2e902c5dc65f7529c54b00580a8c8ad93f5508ee3abbf435` |

This final report is not self-hashed.

---

## 8. Tests run

All commands used `PATH_A_TMP=/home/kashie/agent2_scratch` and
`TMPDIR=/home/kashie/agent2_scratch`. The simulator binary was built
temporarily (`g++ -O2 -std=c++17 -o src/pathA_sim src/pathA_sim.cpp`) and
removed afterwards; it is gitignored.

| Test | Result |
|---|---|
| `tests/run_tests.py` | 5/5 pass |
| `tests/validate_simulator.cpp` | 18/18 pass (includes ghost-hit regression) |
| `tests/external_validation/run_cross_validation.py --check` | 77/77 match, `CHECK PASSED` |
| `tests/external_validation/test_cross_validation_zero_diff.py` | 2/2 pass (77 comparisons, 7 policies, 0 diff) |
| `tests/external_validation/test_s3fifo_regression.py` | 1/1 pass |
| `tests/external_validation/trace_s3fifo_divergence.py` | pass (+93/+463/+68; C=565 rounding case) |
| `tests/external_validation/test_libcachesim_validation.py` | 4/4 pass |
| `reproduction/pathA_study/run_libcachesim_validation.py --check` | `CONFIG OK` |
| `reproduction/pathA_study/run_libcachesim_validation.py` | `BLOCKED`, exit 2, no numbers |
| `tests/external_validation/test_switch_cost_interpretation.py` | 9/9 pass |
| `tests/test_trace_corpus_audit.py` | 9/9 pass |
| `reproduction/pathA_study/audit_trace_corpus.py --check` | `TRACE CORPUS OK`, 88 traces / 30 families |
| `tests/test_switch_cost_calibration.py` | 5/5 pass |
| `tests/test_noise_floor.py` | 6/6 pass |
| `tests/test_policy_pool_comparison.py` | 3/3 pass |
| `tests/test_ideal_migration.py` | smoke test passed |
| `tests/test_oracle_counterexamples.py` | 7/7 pass |
| `tests/verify_tables.py` | 13/13 pass |

### Pre-existing out-of-scope failure

`tests/test_independent_drift.py` has one failure:
`test_config_hash_matches_summary` compares a Windows-generated summary hash
(`3a0b513f...`) with the current LF checkout of
`configs/independent_drift_metrics.json` (`42638c84...`). The config and summary
are unmodified by this work and are outside the allowed edit set. All other 36
tests in that file pass. This is a pre-existing reproducibility artifact, not
an effect of the S3-FIFO fix or the new audit.

---

## 9. Scientific conclusions

1. **S3-FIFO:** the reported discrepancy was a real over-eviction bug on ghost
   hits, not a mysterious one-slot queue. The fix is small, event-proven, and
   regression-tested. The remaining `btree_s101` +42 is a documented rounding
   convention at `C % 10 == 5`, and the explicit `lround` comparison is 77/77.
   Scratch reruns put the effect at 153/264 S3-FIFO oracle-policy rows
   (mean miss-ratio delta `-6.55e-5`), 459 pool-static rows, and 1,124/5,544
   controller rows; all non-S3-FIFO pool rows are unchanged.
2. **External validation:** only 7/21 policies are independently validated.
   No external oracle is available, so no libCacheSim-based claim is made. The
   defensible headline pool is `modern6`; controller6 claims remain conditional
   on unvalidated LFU-A/MRU.
3. **Trace corpus:** the corpus is kernel-heavy and short-windowed. Only
   `git_repo_s202` supports >=40 evaluation windows at W=50k. Long-production
   coverage is a limitation, not a result.
4. **Calibrated cost:** the empirical penalty is a conditional, in-sample,
   post-switch divergence proxy. It is not a causal or physical migration cost,
   and its p90 is not an upper bound.

---

## 10. Remaining limitations

- 14/21 policies are not externally validated; 4 are style approximations.
- libCacheSim validation is blocked pending owner-supplied pinned dependency
  and adapter.
- The S3-FIFO fix changes the committed baseline. Per Owner decision,
  `results/raw/*.csv` were regenerated in place; **manuscript tables remain
  stale**, and **Agent 1 must re-run Phase 6 provenance** on the promoted
  outputs. `switch_cost_calibration.csv`, `live_oracle_calibration.csv`,
  `live_oracle.csv`, `calibrated_oracle.csv`, and
  `results/reproduced_statistics/switch_cost_model.json` were regenerated with
  the full W=5k..100k live sweep and recalibration. `controllers.csv` was
  regenerated with the fixed binary and now has 21 controllers (`V2-gradual`,
  `V2-gradual-cost`, `V2-gradual-cost-persist` added); the pre-promotion
  canonical had 18, so the clean S3-FIFO-only controller effect was measured
  separately with an explicit pre-fix binary built from `HEAD`.
- The trace corpus cannot support a general >=40-window claim at W=50k.
- FIU/PDL traces are upstream-only and must not be redistributed.
- The calibrated cost is endogenous to the zero-cost DP switch set and is
  evaluated in-sample on the same pair-windows.
- `tests/test_independent_drift.py` has one pre-existing config-hash failure
  outside this task's scope.

---



### Post-integration status (Gate A Decision 1 complete)

- Root convenience wrapper `run_downstream_reruns.sh` added; it delegates to
  `reproduction/pathA_study/run_downstream_reruns.sh`. Canonical regeneration
  was executed via `PATH_A_TMP=/home/kashie/agent2_scratch
  reproduction/pathA_study/run_downstream_reruns.sh`; this wrapper is **not**
  re-run here to avoid pure timing-noise changes to already-verified outputs.
- New SHA-256 hashes for all regenerated `results/raw/*.csv` and
  `results/reproduced_statistics/switch_cost_model.json` are listed in
  Section 2 (and re-verified). 
- **77/77** cross-validation re-confirmed post-promotion with explicit
  `lround` reference: `run_cross_validation.py --check` → `CHECK PASSED`.
- **main was not touched; nothing was committed or pushed.**
- **Agent 1 must now re-run Phase 6 provenance** on promoted `results/raw/`.
- Task 2 remains **BLOCKED** (libCacheSim not installed; no owner-approved
  install; no numbers invented).

---

## 11. Git state

- Branch: `agent2/validation-corpus`
- Base and final HEAD: `58b8b47`
- New commits: **none**
- Pushed: **no**
- `main` was not touched; `origin/main` unchanged. (`main` and `origin/main`
  both `96ade54`, not checked out, merged, or modified.)
- `main` was **not touched** and **nothing was pushed**.
- Final `git status --short`: **20 modified** tracked files and
  **22 untracked** files; git prints **21** untracked
  entries because `reports/` and `agent_results/` are directories. Per Owner
  Gate A Decision 1, `results/raw/*.csv` (15) and
  `results/reproduced_statistics/switch_cost_model.json` were regenerated in
  place; **Agent 1 must re-run Phase 6 provenance.** The temporary untracked
  `src/pathA_sim` build artifact was removed.

```
M reproduction/pathA_study/pathA_sim.cpp
 M results/raw/calibrated_oracle.csv
 M results/raw/controllers.csv
 M results/raw/cost_sweep.csv
 M results/raw/ctrl_diag.csv
 M results/raw/finesweep.csv
 M results/raw/live_oracle.csv
 M results/raw/live_oracle_calibration.csv
 M results/raw/oracle_policy.csv
 M results/raw/oracle_summary.csv
 M results/raw/oracle_summary_w100000.csv
 M results/raw/policy_pool_oracle.csv
 M results/raw/policy_pool_static.csv
 M results/raw/pool21.csv
 M results/raw/shadow_ranking.csv
 M results/raw/switch_cost_calibration.csv
 M results/reproduced_statistics/switch_cost_model.json
 M src/pathA_sim.cpp
 M tests/external_validation/ref_policies.py
 M tests/external_validation/run_cross_validation.py
 M tests/validate_simulator.cpp
?? agent_results/
?? configs/libcachesim_validation.json
?? configs/trace_corpus_audit.json
?? reports/
?? reproduction/pathA_study/audit_trace_corpus.py
?? reproduction/pathA_study/run_downstream_reruns.sh
?? reproduction/pathA_study/run_libcachesim_validation.py
?? results/raw/libcachesim_validation.csv
?? results/raw/trace_corpus_audit.csv
?? results/reproduced_statistics/trace_corpus_audit.json
?? run_downstream_reruns.sh
?? tests/external_validation/independent_reference_validation.csv
?? tests/external_validation/measure_s3fifo_corpus.cpp
?? tests/external_validation/s3fifo_corpus_impact.csv
?? tests/external_validation/s3fifo_divergence_evidence.txt
?? tests/external_validation/test_cross_validation_zero_diff.py
?? tests/external_validation/test_libcachesim_validation.py
?? tests/external_validation/test_s3fifo_regression.py
?? tests/external_validation/test_switch_cost_interpretation.py
?? tests/external_validation/trace_s3fifo_divergence.py
?? tests/test_trace_corpus_audit.py
```

`reports/` contains `policy_validation_report.md` and
`trace_corpus_report.md`; `agent_results/` contains this file.
