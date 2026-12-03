# Policy Validation and Calibrated-Cost Audit (Agent 2)

**Worktree:** `/home/kashie/Sem 5/research-agent2`
**Branch:** `agent2/validation-corpus`
**Base commit:** `58b8b47`
**Date:** 2026-12-03
**Scope:** audit findings A5 (policy validation / S3-FIFO) and A7 (calibrated
transition-cost interpretation). Task 3 (trace corpus) is in
`reports/trace_corpus_report.md`.

No manuscript, study config, or other agent's file was edited. `main` was not
touched and nothing was committed or pushed. Per Owner Gate A Decision 1
("S3-FIFO raw refresh — PROMOTE"), `results/raw/*.csv` were subsequently
regenerated in place (15 tracked CSVs changed; see
`agent_results/AGENT_2_RESULTS.md`); **Agent 1 must re-run Phase 6 provenance.**

---

## Task 1 — Reproduce and explain the S3-FIFO discrepancy

**Status: PASS.** The discrepancy is reproducible, the exact rule difference is
established with event-level evidence, the repository implementation was fixed,
and a regression test fails on the pre-fix rule and passes on the fixed rule.

### Implementations compared

- Repository implementation: `src/pathA_sim.cpp`, `struct S3FIFO`.
- Independent reference: `tests/external_validation/ref_policies.py`,
  `class RefS3FIFO` (strict `|S| + |M| <= C`).
- Driver: `tests/external_validation/dump_policies.cpp`.
- Compared policies: LRU, FIFO, ARC, S3-FIFO, SIEVE, 2Q, CAR.
- Compared inputs: synthetic Zipf (`seed=123`, `alpha=1.8`, `size=20000`,
  `% 500`) at `C=10, 50`; `btree_s101`, `hashjoin_s101`, `bfs_s101` at
  `C = round({0.01, 0.05, 0.10} * WSS)`; simulator warm-up
  `min(100000, floor(refs/10))`.

### Reproduced discrepancies (pre-fix)

| Trace | C | Pre-fix C++ eval misses | Reference eval misses | Difference | Relative |
|---|---:|---:|---:|---:|---:|
| `synth_zipf` | 10 | 2136 | 2043 | +93 | +4.55% |
| `bfs_s101` | 11 | 62847 | 62384 | +463 | +0.74% |
| `btree_s101` | 565 | 86879 | 86811 (banker's `round`) | +68 | +0.08% |

The `btree_s101` `+68` decomposes into `+26` from the ghost-hit bug (measured
against the `lround` reference) and `+42` from the tie-break convention; the
two causes are independent and add exactly.

### Exact rule difference

Two independent differences were isolated. Only the first was an implementation
bug.

1. **Extra Main-queue eviction on a ghost hit (bug).** On a ghost hit, the
   pre-fix code did:

   ```cpp
   evict();                 // leaves |S| + |M| < C
   if (|M| >= M_cap) evictMain();   // BUG: removes one more entry
   s.pf(M, x);
   ```

   In the pre-fix file this redundant call was at `src/pathA_sim.cpp:365-368`
   (the `if ((int)s.sz(1) >= M) evictMain();` line inside the ghost-hit
   branch).

   `evict()` already guarantees room for the incoming page. The extra
   `evictMain()` removed a resident page and then inserted the ghost hit,
   leaving `|S| + |M| = C - 1`. The effective cache was one slot below `C`.
   The reference only evicts while `|S| + |M| >= C`, so the fix is to insert
   into `M` directly after `evict()`.

2. **`S_cap` tie-break when `C % 10 == 5` (convention difference, not a bug).**
   C++ uses `lround(0.10 * C)` (half away from zero); Python's `round` uses
   banker's rounding (half to even). This changes only capacities ending in 5.
   In the 11 validation configurations it affects only `C = 565`: `S_cap` is
   57 in C++ and 56 in the default Python reference. The available project and
   reference documentation does not specify this tie-break.

   The event-trace script now also runs a controlled rounding-only experiment
   with the fixed ghost rule. At `C=565`: `lround` gives `S_cap=57`,
   `M_cap=508`, 86,853 eval misses; `round` gives `S_cap=56`, `M_cap=509`,
   86,811 eval misses. The convention delta is `+1` Small slot and `+42`
   misses. At `C=10` and `C=11` both modes agree, so the `+93` and `+463`
   diffs are purely the ghost-hit bug. This proves cause (b) independently of
   cause (a). Evidence:
   `tests/external_validation/s3fifo_divergence_evidence.txt`.

Event-level proof is in
`tests/external_validation/s3fifo_divergence_evidence.txt`. Example
(`bfs_s101`, `C=11`, first divergence at index 176, page 9):

- Before: `|S|=3, |M|=8, |G|=10`; ghost hit for page 9.
- Old events: `S_to_G(20)`, `EXTRA_M_EVICT_ON_GHOST(9)`, `M_evict(5)`,
  `G_hit_to_M(9)`; after: `|S|=0, |M|=10, total=10`.
- Fixed events: `S_to_G(20)`, `G_hit_to_M(9)`; after:
  `|S|=0, |M|=11, total=11`.
- First miss divergence at index 263, page 14: old misses, fixed hits; page 14
  had been evicted by the extra Main-queue eviction.
- Final: old 62847, fixed 62384, reference 62384.

The event trace therefore proves the cause; it is not inferred from a one-slot
capacity story.

### Fix applied

`src/pathA_sim.cpp` (and the byte-identical
`reproduction/pathA_study/pathA_sim.cpp`) removes the ghost-hit
`evictMain()` call and documents the invariant. No other policy logic changed.

SHA-256 (both copies):
`4f582f682b610c8d3a534ed3743c11401470ad4d7612162d094e7a5aaa10c776`.

### Post-fix comparison

`tests/external_validation/independent_reference_validation.csv` (77 rows =
11 trace-capacity configurations x 7 policies):

- Under the Python default (`round`), 76/77 are bit-for-bit equal.
- The only residual is `btree_s101`, `C=565`, S3-FIFO: C++ 86853 vs reference
  86811, `+42`, entirely explained by the `S_cap` tie-break.
- Under `--check`, which uses the explicit `lround` reference mode:
  **77/77 comparisons match**.

Reproduction:

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/run_cross_validation.py --check

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/run_cross_validation.py \
  --csv tests/external_validation/independent_reference_validation.csv

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/trace_s3fifo_divergence.py

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/test_s3fifo_regression.py
```

### Corpus impact of the fix

`tests/external_validation/measure_s3fifo_corpus.cpp` re-ran S3-FIFO on all
264 manifest trace-capacity pairs with the old and fixed rule (same warm-up and
evaluation region). Raw rows:
`tests/external_validation/s3fifo_corpus_impact.csv`.

| Quantity | Before | After | Delta |
|---|---:|---:|---:|
| Mean S3-FIFO evaluation miss ratio (264 pairs) | 0.516655170 | 0.516589650 | -0.000065520 |
| Pairs changed | — | 153/264 | 100 lower, 53 higher |
| Pairs unchanged | — | 111/264 | — |
| Largest absolute change | — | — | 0.0025 (`prog_bfs_s202`, `C=11`: 0.229376 -> 0.226876) |

The fix changes the committed S3-FIFO baseline by about `6.6e-5` in mean miss
ratio, but it is a correctness fix. Per Owner Gate A Decision 1, `results/raw/`
was subsequently regenerated in place (see `agent_results/AGENT_2_RESULTS.md`
promotion block); manuscript tables remain stale and **Agent 1 must re-run
Phase 6 provenance**.

### Committed raw-result hashes recorded before the fix

All 25 tracked `results/raw/*.csv` files were hashed from `HEAD` (`58b8b47`)
before any rerun. The list is frozen at
`/home/kashie/agent2_scratch/pre_fix_raw_csv_sha256.txt`.

| File | Pre-fix SHA-256 (HEAD) |
|---|---|
| `results/raw/calibrated_oracle.csv` | `a87f804e29ae3e8384c6f4d33fd7bf553014075f18e0418b820e86b359e74357` |
| `results/raw/controllers.csv` | `feea2ef45bd084ae16f6db0b0932a5bdb1e41c7244f6b6e53550c51d52c649f8` |
| `results/raw/cost_sweep.csv` | `bb1f5c18886d9eeedbaba5bbc369bf35fe6d02b7cca1cc6171f6e1e5454fa512` |
| `results/raw/ctrl_diag.csv` | `76d0762c493a58e7ded708e1eca8788d8095728d07cd700e5bd5f67f0c51ae6f` |
| `results/raw/features.csv` | `43c68b2515dcdfd01683c571f6e8eb28858b8a65af494dda56b9f79da11f6cf5` |
| `results/raw/finesweep.csv` | `82c6498cba02c0ca20072ff1ec9a33814f1316821472a38e970cc506582c54f0` |
| `results/raw/h3_exploratory_weights.csv` | `1469beb27a06228f4a6e003029bc14a158d6e3cbfe983675958eeea9344d1ed5` |
| `results/raw/ideal_migration.csv` | `a50a39fd1ad7aff10fb52a7652c30aeefcc4455badeb8bf2836052da02ae5688` |
| `results/raw/independent_drift.csv` | `5e709b0a7095edc28e486593b1d2dd958bc8e2fa1e59cf5ad35b99916a07b245` |
| `results/raw/live_oracle.csv` | `79f4bca25165fe6a74c6688dbfeb450a653911e23c59b46405093ac01af7ed22` |
| `results/raw/live_oracle_calibration.csv` | `84c6304e53451efdb0bb0ff70b0d34acb02f80d2597174052b0cddb05b5891c2` |
| `results/raw/manifest.csv` | `411f2a6e4584715b2e902c5dc65f7529c54b00580a8c8ad93f5508ee3abbf435` |
| `results/raw/noise_floor.csv` | `1fd2567036a9de1c7421a50e890771b712d0c23fd9aaabe0c666b439a04b1f0d` |
| `results/raw/oracle_counterexamples.csv` | `385d808b2694d02a50406ef80b79da15ee37ee7e0221c3b9fa8c934c6aed49ca` |
| `results/raw/oracle_policy.csv` | `b42b66531b27b679bc2c8f9e61a6140e4806a8bea1b65f5e80a52dd1dce4a435` |
| `results/raw/oracle_summary.csv` | `9cd18aa30af9e33ff6aec2b6808c74a076fa19327b9ed3261e7db2665cf59c97` |
| `results/raw/oracle_summary_w100000.csv` | `d463faf896cfcbb9d7bfd233630ac2c62148da79d7c88fe5d5a7872530140ed2` |
| `results/raw/policy_pool_oracle.csv` | `ace5dcd1240e007f2b73fc81a4ea4ad86bea2a2d9706b1986bf9c3f5bf55825d` |
| `results/raw/policy_pool_static.csv` | `c6494dc73ac6f0d38921569b0c64bfc6fbbeee3825d0a5dc659dc882a25f9147` |
| `results/raw/pool21.csv` | `1217d579c838bbe258f545ce98ce9fa40eabcf09acb6027a195c021e7b8dc980` |
| `results/raw/real_io_bench.csv` | `42ded3091ed4d76fc5c3bb4f5f6b3d547bfddd27a2fccf367ba6f44e7b62f6d6` |
| `results/raw/shadow_ablation.csv` | `0cbc911dc5502e0e2ecf9525b0c508ae484135439bd1bbd294ca5cc6e5fd2f52` |
| `results/raw/shadow_ranking.csv` | `f6b387b4ebf45bafb0dfc4474dc99ca6161e70f8cacee6e978da7c8a9a2c4d98` |
| `results/raw/switch_cost_calibration.csv` | `24415a642518db8f95fae3edc8cf205e4f41a86022ee07a6dc8cea0911b2550a` |
| `results/raw/switchto_bench.csv` | `4716a8967f831d5046c1c657c046c684ad6fbdb7c9bd5559eaa53ad99ef01ebb` |

At the time of this validation the canonical files were still byte-identical
to their pre-fix hashes (25/25 unchanged); the reruns described below were
first written to `/home/kashie/agent2_scratch/`. Per Owner Gate A Decision 1
they were subsequently promoted into `results/raw/` (15 tracked CSVs changed;
see `agent_results/AGENT_2_RESULTS.md` promotion block and new hashes).
**Agent 1 must re-run Phase 6 provenance.**

### Affected downstream experiments (scratch rerun, later promoted)

The simulator was rebuilt from the fixed source
(`g++ -O2 -std=c++17 -o src/pathA_sim src/pathA_sim.cpp`) and the primary
S3-FIFO-consuming experiment families were rerun to scratch: oracle, policy
pool, switch-cost sensitivity, reviewer fixes, calibrated oracle, and live
oracle. The manifest input is byte-identical to the committed one
(`411f2a6e...`), so all deltas below are attributable to the fix.

Oracle study:

```bash
python3 reproduction/pathA_study/run_study.py --mode oracle \
  --results-dir /home/kashie/agent2_scratch/rerun_oracle --workers 8
```

| Output | Rows | S3-FIFO rows changed | Non-S3-FIFO rows changed |
|---|---:|---:|---:|
| `oracle_policy.csv` (W=50k) | 5,544 | 153/264 (100 lower, 53 higher, 111 equal) | 0 |
| `oracle_summary.csv` (W=50k) | 528 | `s3fifo_miss_ratio` 306 changed | 0 policy rows |
| `oracle_summary_w100000.csv` | 528 | `s3fifo_miss_ratio` 298 changed | 0 policy rows |

`oracle_policy.csv` S3-FIFO `total_miss` delta: min `-625`, median `0`, mean
`-16.70`, max `+216`. Largest absolute changes are the `bfs` variants at
`C=11`/W=50k (`-625`, `-593`, `-451`, `-429`) and
`sqlite_join_agg_s202` at `C=0.05WSS` (`+216`). The S3-FIFO miss-ratio delta is
min `-0.002500`, mean `-6.552e-5`, max `+0.000480`.

Derived oracle fields at W=50k: `best_static` changed on **0** rows;
`oracle_switches` changed on **3** rows (`pdl_alibaba` 0.01: 7->8,
`prog_hashmap_s101` 0.05: 4->3, `sqlite_oltp_scan_s202` 0.01: 8->7);
`oracle_miss_ratio` changed on 34 rows (min `-0.000148`, max `+0.0000467`);
`net_gain_vs_s3fifo` changed on 293 rows (min `-0.0025`, max `+0.00048`).
At W=100k, `best_static` changed on 2 rows: `prog_unionfind` at 5% WSS switches
from S3-FIFO to 2Q at both cost 0 and cost 205; `oracle_switches` changed on 1
row (`python_etl_s202` 0.05: 1->2).

Policy-pool comparison:

```bash
python3 reproduction/pathA_study/run_pool_comparison.py --workers 8 \
  --static-output  /home/kashie/agent2_scratch/rerun_pool/policy_pool_static.csv \
  --oracle-output  /home/kashie/agent2_scratch/rerun_pool/policy_pool_oracle.csv
```

- `policy_pool_static.csv`: 8,712 rows, keyset unchanged. Exactly one policy
  changes: S3-FIFO, on 459 rows (min `-625`, median `-5`, total `-13,230`,
  max `+216`). All 20 other policies are byte-for-byte unchanged. This confirms
  the fix is isolated to S3-FIFO.
- `policy_pool_oracle.csv`: 4,752 rows, keyset unchanged.
  `oracle_miss_ratio` changed on 741 rows (min `-0.000984`, mean
  `-6.266e-5`, max `+0.000272`); `oracle_switches` changed on 68 rows;
  `per_pair_best_static` changed on 6 rows, all `prog_unionfind_s202` at 1%
  WSS in `modern6`, where SIEVE and S3-FIFO swap order at every cost fraction.
  By pool, changed rows: `all21` 128 (mean `-1.36e-6`), `controller6` 346
  (mean `-1.22e-5`), `modern6` 267 (mean `-1.58e-5`).

Controller diagnostics (clean pre/post binary comparison):

The committed `controllers.csv` has only 18 controller configurations, while
`HEAD` registers 21 (it adds `V2-gradual`, `V2-gradual-cost`, and
`V2-gradual-cost-persist`). That drift is unrelated to the fix. To keep the
comparison clean, a pre-fix binary was compiled from
`git show HEAD:src/pathA_sim.cpp`, `--mode controllers` was run with it, the
fixed binary was restored, and the two 21-controller runs were compared.

```bash
git show HEAD:src/pathA_sim.cpp > /home/kashie/agent2_scratch/pathA_sim_prefix.cpp
g++ -O2 -std=c++17 -o /home/kashie/agent2_scratch/pathA_sim_prefix \
  /home/kashie/agent2_scratch/pathA_sim_prefix.cpp
# temporarily install the pre-fix binary, run controllers, restore the fixed one
```

- 5,544 rows in both runs, keyset unchanged. `total_miss` changes on
  1,124/5,544 (min `-76,199`, median `-6`, mean `-422.27`, max `+4,276`);
  `miss_ratio` on 1,124 (min `-0.169331`, mean `-0.000961`, max `+0.009502`);
  `switches` on 108; `eval_refs` on 0; `shadow_evals` on 14.
- S3-FIFO static rows change on 153 (min `-625`, mean `-28.8`, total `-4,410`,
  max `+216`), matching the oracle-policy rerun.
- The largest controller changes are `Random-low`/`Random-med`/`Random-high`
  on `sqlite_oltp_scan_s202` at 1% WSS (down to `-76,199` misses). These are
  trajectory-level effects: a small change in the S3-FIFO baseline changes
  where the random controller happens to switch. They are not a claim that
  S3-FIFO alone causes a 76k-miss change.

Switch-cost sensitivity and controller diagnostics:

```bash
python3 reproduction/pathA_study/run_sensitivity.py \
  --results-dir /home/kashie/agent2_scratch/rerun_sens --workers 8
```

- `cost_sweep.csv`: 3,960 rows, keyset unchanged. `oracle_miss_ratio`
  changed on 453 rows (min `-0.000459`, mean `-1.355e-5`, max `+0.000492`);
  `oracle_switches` changed on 54 rows (mean `+0.241`);
  `oracle_objective_ratio` on 453 (`-0.000215` to `+0.0000467`);
  `net_gain_vs_s3fifo` on 2,212 (`-0.0025` to `+0.00048`).
- `ctrl_diag.csv`: 792 rows, keyset unchanged. Controller `miss_ratio`
  changed on 195 rows (min `-0.028211`, mean `-0.000159`, max `+0.00758`);
  `switches` changed on 37 (mean `-0.892`); `s3fifo_frac` on 50,
  `q2_frac` on 30, `arc_frac` on 27, `lfua_frac` on 11, `mru_frac` on 10,
  `lru_frac` on 5. The larger controller-level changes are expected: a
  different S3-FIFO trajectory can change which policy the controller selects,
  not just the S3-FIFO baseline.

Reviewer-fix fine sweep:

```bash
python3 reproduction/pathA_study/run_reviewer_fixes.py \
  --results-dir /home/kashie/agent2_scratch/rerun_reviewer --workers 8
```

- `finesweep.csv`: 11,088 rows, keyset unchanged. `best_static` changes on
  **0** rows, but `best_static_miss_ratio` changes on 324 (min `-4.8e-5`,
  mean `+3.65e-6`, max `+4.67e-5`) because S3-FIFO often remains the best
  policy while its miss ratio changes. `s3fifo_miss_ratio` changes on 6,309;
  `oracle_miss_ratio` on 1,406 (min `-0.000459`, mean `-8.63e-6`, max
  `+0.000492`); `oracle_switches` on 265; `net_gain_vs_s3fifo` on 6,142.
- `shadow_ranking.csv`: 528 rows, keyset unchanged; `evals` unchanged on all
  rows (the ranking budget is independent of policy outcomes), while
  `top1_agree` changes on 50, `shadow_picks_s3` on 46, and `true_best_s3` on 44.
- `pool21.csv`: 264 rows, keyset unchanged; controller `miss_ratio` changes on
  48 (min `-0.003032`, mean `-1.44e-4`, max `+0.001112`); `switches` on 17;
  `s3fifo_miss_ratio` on 153. `ns_per_ref` differs on every row
  (min `-2,609`, max `+1,657` ns/ref); this is run-to-run timing noise, not a
  policy delta, and is not interpreted as an effect of the fix.

Calibrated-cost oracle:

```bash
python3 reproduction/pathA_study/run_calibrated_oracle.py \
  --output /home/kashie/agent2_scratch/rerun_calibrated/calibrated_oracle.csv \
  --workers 8
```

- `calibrated_oracle.csv`: 2,640 rows, keyset unchanged. This re-executes the
  **committed** calibrated cost schedule; it does not recalibrate the schedule
  (that would require a full Phase 6 live-oracle sweep). `oracle_miss_ratio`
  changes on 183 rows (min `-0.001948`, mean `-9.57e-6`, max `+0.000267`);
  `oracle_switches` on 19; `best_static` on 2 rows, both `prog_unionfind` at
  5% WSS and W=100k, S3-FIFO -> 2Q for the empirical and upper-p90 models.
  `best_static_miss_ratio` changes on 88 rows.

Live state-carrying oracle (W=50k):

```bash
python3 reproduction/pathA_study/run_live_oracle.py \
  --output /home/kashie/agent2_scratch/rerun_live/live_oracle.csv --workers 8
```

- `live_oracle.csv`: 528 rows, keyset unchanged. `independent_miss_ratio`
  changes on 34 rows (min `-0.000148`, mean `-1.35e-5`, max `+0.0000467`);
  `live_miss_ratio` on 30 (min `-0.000276`, mean `+9.65e-6`, max `+0.001336`);
  `extra_misses_total` on 19 (min `-53`, mean `+7.47`, max `+335`);
  `extra_misses_after_switch` on 19 (min `-53`, mean `+20.3`, max `+521`);
  `switched_windows` on 3. Because the post-switch proxy is computed from the
  live schedule, the canonical `switch_cost_calibration.csv` and
  `live_oracle_calibration.csv`; they have since been regenerated and promoted
  into `results/raw/` per Owner decision (see `agent_results/AGENT_2_RESULTS.md`).

All comparisons above are row-by-row with `keyset_equal=True`; all use the
committed CSV as the baseline except `controllers.csv`, which uses the
pre-fix binary run because of the unrelated 18-vs-21 controller drift.

### Zero-diff regression test (all 7 validated policies)

`tests/external_validation/test_cross_validation_zero_diff.py` executes the
actual C++ simulator and the independent Python reference on all 11
trace-capacity configurations. It asserts:

- `run_cross_validation.py --check` exits 0 and prints `CHECK PASSED`;
- exactly `11 x 7 = 77` policy/config comparisons are present;
- the covered policy set is exactly
  `{LRU, FIFO, ARC, S3-FIFO, SIEVE, 2Q, CAR}`;
- every comparison has `C++ eval misses - reference eval misses == 0`.

The test passes 2/2; the final run took about 31 seconds (about 85 seconds
when the policy driver is compiled cold). `--check` prints and records
the explicit `lround` reference values it actually asserts, so the table is no
longer a display of default-`round` values under a different assertion.

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/test_cross_validation_zero_diff.py -v
```

### Regression tests

- `tests/validate_simulator.cpp` adds
  `S3-FIFO ghost hit keeps cache full (C=50)`, which asserts that a ghost hit
  when `|S|+|M| == C` leaves `|S|+|M| == C`. Post-fix: 18/18 tests pass.
  The pre-fix run recorded 17 passed, 1 failed with
  `ghost_full=104 violations=59`.
- `tests/external_validation/test_s3fifo_regression.py` exercises the actual
  C++ policy through `dump_policies.cpp` and passes.
- `tests/run_tests.py`: 5/5 pass (after a temporary local build of
  `src/pathA_sim`; the binary is gitignored and was removed afterwards).

### Conclusion

The reported S3-FIFO gap was caused by an over-eviction bug on ghost hits,
plus one genuine tie-break convention difference at `C % 10 == 5`. The bug is
fixed; the convention is now explicit and selectable. Any S3-FIFO result
produced with the pre-fix code (including the committed baseline at
`58b8b47`) is stale by the amount above.

---

## Task 2 — Expand or narrow external validation

**Status: BLOCKED (libCacheSim unavailable); partial deliverables complete.**
The task explicitly says a missing oracle is a documented limitation, not a
validation pass.

### Probe result

`libCacheSim` is not installed (re-probed on 2026-12-03):

- Python 3.14.7; `importlib.util.find_spec("libcachesim")` returns `None`;
- no `cachesim`, `libCacheSim`, or `CacheSim` executable on `PATH`
  (`shutil.which` returns `None` for all three);
- `python3 -m pip show libcachesim` reports `Package(s) not found`;
- no Python package files or headers were altered or installed.

The task forbids installing dependencies without owner approval, so no
installation was attempted and no comparison numbers were invented.

### Frozen artifacts

- `configs/libcachesim_validation.json`: frozen traces, capacities, warm-up,
  measured interval, reference semantics, status `blocked`, and the exact
  unblock requirement (owner-supplied pinned libCacheSim version plus a
  matched-trace adapter).
- `reproduction/pathA_study/run_libcachesim_validation.py`: probes for the
  oracle; on the blocked path writes a one-row blocked-status CSV with empty
  numeric fields and exits 2.
- `results/raw/libcachesim_validation.csv`: the blocked-status row. It contains
  no fabricated misses or differences.
- `tests/external_validation/test_libcachesim_validation.py`: 4/4 pass.

Reproduction:

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/run_libcachesim_validation.py --check
# -> CONFIG OK

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/run_libcachesim_validation.py
# -> BLOCKED, exit 2, blocked-status CSV only

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/test_libcachesim_validation.py -v
# -> 4 tests OK
```

### What is actually validated

Independently cross-checked against the Python reference (7 policies):
**LRU, FIFO, ARC, S3-FIFO, SIEVE, 2Q, CAR.**

Not independently validated externally (14 policies):
**CLOCK, LFU-A, MRU, LeCaR, LPR-style, W-TinyLFU, LHD, LIRS, CLOCK-Pro,
CACHEUS, 3L-style, MGLRU-style, DIP-set-duel, LRB-style.**
Four of these (`LPR-style`, `3L-style`, `MGLRU-style`, `LRB-style`) are
explicitly style approximations rather than canonical implementations.

### Recommended smallest defensible headline pool

`modern6` = **{LRU, 2Q, S3-FIFO, ARC, CAR, SIEVE}**. All six have independent
reference coverage. The existing `controller6` pool still contains LFU-A and
MRU, which are unvalidated; any claim about that pool must be labeled
conditional. The recommendation does not edit the manuscript.

### Conclusion

Task 2 cannot pass without a canonical external oracle. The repository now
records the blocker honestly, freezes the intended matched comparison, and
states exactly which policies are and are not validated.

---

## Task 4 — Audit calibrated transition-cost interpretation

**Status: PASS (interpretation audit).** The estimator is internally
consistent with its stated definition, but its causal scope is narrower than
"migration cost". All statements below are backed by
`reproduction/pathA_study/analyze_switch_costs.py`,
`src/pathA_sim.cpp` (`live` mode and `solveDPOracle`), and the committed raw
data.

### What the estimator computes

For each `(trace, capacity, window)` pair-window observation, the zero-cost DP
schedule is executed in a single state-carrying cache. At each chosen policy
boundary, the resident set and coarse access counts are migrated with
`load()`. Let `L_w` be live misses in window `w` and `D_w` the independent-
replay miss count of the DP-chosen policy in that window. Then:

```text
extra_after = sum over switch windows w>0 of (L_w - D_w)
switched_windows = number of policy changes
signed = extra_after / switched_windows
empirical_cost = max(0, signed)          if switched_windows > 0
empirical_cost = 0                        if switched_windows == 0
```

The window-p90 scenario uses the per-window 90th percentile of the positive
`empirical_cost` values; it is not a per-pair upper bound.

### Verified properties

1. **Signed/positive handling.** `empirical_cost` equals
   `max(0, observed_signed_misses_per_switch)` in all 865 switched rows; the
   455 no-switch rows get 0. The positive part is applied to the *net* mean,
   not to each window. Negative window differences therefore cancel positive
   ones first. Evidence: 239 switched rows have
   `abs_extra_misses_after_switch > extra_misses_after_switch`, and the most
   negative signed value is `-4306.5` misses/switch.
2. **No-switch cases are assumptions, not measurements.** 455/1320 rows
   (34.5%) have no zero-cost switch and are assigned 0 with status
   `no_switch_at_zero_cost`. The nonnegative-cost optimality argument explains
   why the *decision* is unchanged, but it does not measure a cost for those
   pairs.
3. **Sample definition.** 1320 pair-windows over 30 families; 865 have an
   observed switch, 849 have positive signed divergence, 13 are negative, and
   3 are zero. The family-macro mean is over 26 families with at least one
   positive observation; the four families with no positive observation
   (`matvec`, `pdl_twitter`, `radix`, `stencil`) are excluded from that
   statistic.
4. **The p90 scenario is not an upper bound.** 88/849 positive observations
   exceed their window p90; the global maximum is 11,481 misses/switch versus a
   global p90 of 1,353. The manuscript already says this; the audit confirms it
   numerically.
5. **In-sample reuse.** `run_calibrated_oracle.py` passes each pair-window's
   own `empirical_cost_misses` (or `window_p90_cost_misses`) back to the DP on
   the *same* pair-window. All 2,640 calibrated-oracle rows reproduce the
   source calibration value exactly. This is a descriptive re-use of the same
   observations, not an out-of-sample validation of the cost model.
6. **Endogeneity of the switch set.** With `switch_cost = 0`,
   `solveDPOracle` reduces to a per-window argmin with ties favoring staying.
   A switch at window `w` therefore implies the new policy had strictly fewer
   independent-replay misses in that window than the incumbent would have had.
   The measured post-switch divergence is conditioned on exactly those
   selected windows, so it is not an exogenous or random-switch cost.
7. **Physical cost is separate.** The miss-cost model contains no conversion
   from the `switchTo()` microbenchmark. Migration latency is reported
   separately (medians 9.22, 23.68, 241.82, 648.90 microseconds at
   `C = 64, 512, 4096, 16384`). The calibrated miss penalty is not a physical
   migration cost, latency, bandwidth, or energy measurement.
8. **Full-refill stress test is distinct.** All empirical costs are below their
   window length, so `switching_impossible_by_window` is 0 everywhere. The
   separate `beta = 1` full-refill charge (`C` misses) exceeds the window for
   33/19/6/2/0 pairs at `W = 5k/10k/25k/50k/100k`.

### Precise statement of what it measures

> The calibrated miss penalty is the positive part of the mean signed
> difference between live state-carrying execution and independent-replay
> misses in the window immediately following a switch, over the switch points
> selected by the zero-cost hindsight DP. It is an observational,
> in-sample, post-switch schedule/replay divergence proxy.

### Causal claims it cannot support

- It is **not** an isolated causal effect of metadata migration.
- It is **not** the cost of an arbitrary or exogenous policy switch.
- It does **not** include ghost/auxiliary policy state that `load()` does not
  transfer.
- It is **not** a physical time, bandwidth, or energy cost.
- It does **not** estimate long-run steady-state cost after the first
  post-switch window.
- The p90 value is **not** a worst-case or per-pair upper bound.

### Documentation wording to tighten (not edited)

`reproduction/pathA_study/run_live_oracle.py` and the `live` branch of
`src/pathA_sim.cpp` call the gap a "measured state-transfer penalty". The
manuscript, `REPRODUCIBILITY.md`, and `RESEARCH_ROADMAP.md` already use the
correct "observational proxy / not isolated causal cost" language. The code
comments should eventually be aligned with that language; they are outside
this task's allowed edit set.

### Audit test

`tests/external_validation/test_switch_cost_interpretation.py` (9/9 pass)
pins the properties above: positive-part construction, 455/865/849/16 status
counts, negative-window cancellation, p90 non-upper-bound behavior, in-sample
reuse of all 2,640 calibrated rows, family-macro conditioning on 26 families,
full-refill flags, and separation of latency from miss cost.

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/external_validation/test_switch_cost_interpretation.py -v
```

---

## Unsupported policies and limitations

- 14 of 21 policies lack an independent external reference (listed above).
- libCacheSim validation is blocked; no external-oracle numbers exist.
- The S3-FIFO fix changes the committed baseline; Phase 6 outputs and
  manuscript tables are stale until the owner regenerates them.
- The calibrated cost is a conditional, in-sample proxy; see Task 4.
- One pre-existing test failure is unrelated to this work:
  `tests/test_independent_drift.py::test_config_hash_matches_summary` compares
  a Windows-generated summary hash against the current LF checkout of
  `configs/independent_drift_metrics.json`. The config and summary are outside
  this task's allowed edit set and were not modified.

---

## Verification (final run)

All commands used `PATH_A_TMP=/home/kashie/agent2_scratch` and
`TMPDIR=/home/kashie/agent2_scratch`.

| Check | Result |
|---|---|
| `python3 tests/run_tests.py` | 5/5 pass |
| `g++ ... tests/validate_simulator.cpp && ./validate_simulator` | 18/18 pass |
| `python3 tests/external_validation/run_cross_validation.py --check` | 77/77 match, `CHECK PASSED` |
| `python3 tests/external_validation/test_cross_validation_zero_diff.py -v` | 2/2 pass |
| `python3 tests/external_validation/test_s3fifo_regression.py -v` | 1/1 pass |
| `python3 tests/external_validation/trace_s3fifo_divergence.py` | pass; +93/+463/+68 and C=565 rounding case reproduced |
| `python3 tests/external_validation/test_libcachesim_validation.py -v` | 4/4 pass |
| `python3 reproduction/pathA_study/run_libcachesim_validation.py --check` | `CONFIG OK` |
| `python3 reproduction/pathA_study/run_libcachesim_validation.py` | `BLOCKED`, exit 2, no numbers |
| `python3 tests/external_validation/test_switch_cost_interpretation.py -v` | 9/9 pass |
| `python3 tests/test_trace_corpus_audit.py -v` | 9/9 pass |
| `python3 reproduction/pathA_study/audit_trace_corpus.py --check` | `TRACE CORPUS OK`, 88 traces / 30 families |
| `python3 tests/test_switch_cost_calibration.py -v` | pass |
| `python3 tests/test_noise_floor.py -v` | pass |
| `python3 tests/test_policy_pool_comparison.py -v` | pass |
| `python3 tests/test_ideal_migration.py` | smoke test pass |
| `python3 tests/test_oracle_counterexamples.py` | 7/7 pass |
| `python3 tests/verify_tables.py` | 13/13 pass |
| `python3 tests/test_independent_drift.py -v` | 36/37; one pre-existing config-hash failure (out of scope) |

Final repository state: branch `agent2/validation-corpus`, HEAD `58b8b47`,
`main` and `origin/main` both `96ade54`, no commits and no pushes. The
temporary `src/pathA_sim` binary (gitignored) was removed before the final
status check. Full file list and hashes are in
`agent_results/AGENT_2_RESULTS.md`.
