- run failure ('twitter__cluster39', 0.05): Not enough free space to write 20000000 bytes after offset 0
- run failure ('twitter__cluster48', 0.01): Not enough free space to write 20000000 bytes after offset 0
- run failure ('twitter__cluster48', 0.1): Not enough free space to write 20000000 bytes after offset 0
- run failure ('alibabaBlock__alibabaBlock_197', 0.01): Not enough free space to write 20000000 bytes after offset 0
- run failure ('alibabaBlock__alibabaBlock_197', 0.1): Not enough free space to write 20000000 bytes after offset 0
- run failure ('alibabaBlock__alibabaBlock_52', 0.01): Not enough free space to write 20000000 bytes after offset 0
- run failure ('alibabaBlock__alibabaBlock_784', 0.05): Not enough free space to write 20000000 bytes after offset 0
- run failure ('alibabaBlock__alibabaBlock_1', 0.01): Not enough free space to write 20000000 bytes after offset 0
- run failure ('tencentBlock__tencentBlock_6182', 0.05): Not enough free space to write 20000000 bytes after offset 0
- run failure ('tencentBlock__tencentBlock_5372', 0.1): Not enough free space to write 20000000 bytes after offset 0
- run failure ('tencentBlock__tencentBlock_8077', 0.05): Not enough free space to write 20000000 bytes after offset 0
- run failure ('tencentBlock__tencentBlock_13198', 0.01): Not enough free space to write 20000000 bytes after offset 0
- NOTE 2026-12-09 21:05: the run failures above were infrastructure failures (the /tmp partition, 437 MB, filled up). No result was written for those pairs; they were rerun with temporary files on /home. No setting changed.
- 2026-12-10 02:50 PKT: integrity check (reproduction/holdout/validate_pairs.py) found 6 primary pairs with empty outputs written during the /tmp-full window (simulator exited 0). Quarantined (results/holdout/raw/quarantine/) and recomputed. No setting changed. The first analysis run (all HC supported) used these incomplete inputs and is superseded.

## 2026-12-10 — object-size study (PREREG_ADDENDUM_REALSYSTEM.md B): policy parameters aligned with the validated simulator
Before any byte-study outcome was computed, `src/bytesim.cpp` was tested with all sizes set to 1 against `src/pathA_sim.cpp` (whose policies pass the matched libCacheSim check). Three details of the addendum's S3-FIFO/2Q description differed from the validated implementations and were changed to match them:
- S3-FIFO: promotion from S to M on freq > 0 (addendum said > 1).
- S3-FIFO: ghost limit is 90% of the resident object count (addendum said |M|).
- 2Q: A1out limit is 50% of the resident object count (addendum said 50% of |Am|).
After the change, unit-size miss ratios match pathA_sim to <= 0.0003 (msr_prxy_1, 3 capacities) and exactly on twitter cluster25 at 0.05, for all 5 policies.

## 2026-12-10 13:15 — Redis study (PREREG_ADDENDUM_REALSYSTEM.md A): value byte and pacing
- **Value byte "1" -> "x".** The first 5 completed pairs (msr, f=0.01; kept in results/redis_study/superseded_shared_int/, not analysed) showed allkeys-random holding 1.17-1.34x C keys at the same maxmemory, while lru/lfu held 0.99-1.00x C. Redis encodes the value "1" as a shared integer object except under LRU/LFU policies (which need a per-object access field), so random eviction got ~1/3 more keys per byte. That breaks the pre-registered capacity definition (C keys for every policy). The value was changed to the non-integer byte "x"; a check on msr_proj_0 then gave DBSIZE 2882-2883 for C = 2862 under all three policies. All 159 pairs are rerun with "x". (An earlier 2-pair partial run without per-window timing is kept in superseded_no_elapsed/.)
- **Pacing target not always reached.** On high-miss pairs, a single redis-server thread sustains about 70-75k requests/s (each miss evicts), below the 100k/s target. The client still caps at 100k/s; the achieved duration of every run is recorded (elapsed_s) and reported. The replay rate therefore varies a little between runs; repeat-to-repeat noise (RS4) includes this.

## 2026-12-10 14:37 PKT — Redis study: capacity calibration prefix (deviation 2026-12-10c)
A code check of the 64 completed pairs (run on a scratch copy of the locked analysis script, testing only the descriptive DBSIZE/C column) found 4 pairs where DBSIZE rose to 1.4-3.1x C. Cause: `calibrate_live` replays only warm-up + 2 windows (<= 200k requests). When that prefix holds fewer than C distinct keys, the cache never fills, DBSIZE stays below C at any maxmemory, and the 6-step search keeps raising maxmemory (msr_usr_1 at f=0.05: 72 MB vs 21.9 MB needed). The capacity was then not the pre-registered C. Within-pair comparisons were not biased (all runs of a pair share one maxmemory), but the capacity was wrong.
Fix (implementation only; the analysis is unchanged): the calibration prefix is extended, when needed, to the shortest prefix holding >= 1.25*C distinct keys, so the cache fills and evicts during calibration. Check: msr_usr_1 at f=0.05 converges in one step (DBSIZE 238113 for C = 238281). The rule triggers for 71 of 159 pairs. 5 had finished; they were moved to results/redis_study/superseded_calib_prefix/ (not analysed) and rerun. The other 66 had not run yet. Pairs where the rule does not trigger are unchanged and kept.
Small pairs show DBSIZE = C + ~309 at the end of the first evaluation window only (e.g. msr_proj_0 at 0.01: 3191, then 2882-2883 for C = 2862). This is reported in the descriptive DBSIZE/C and not corrected.

## 2026-12-10 14:42 PKT — addendum C secondary (sized libCacheSim): implementation choices, fixed before running
The addendum names this run but no settings, so they were fixed here before it ran (`reproduction/holdout/run_published_claims2_sized.py`). Object sizes are fixed at first appearance, and the capacity is round(f x byte-WSS) bytes; both match section B. LRU and ARC are rerun with sizes, so the S3 values are not reused. Both object and byte miss ratio are reported. The byte matched span uses request-byte totals of the warm-up and full prefixes. The seeds are [20261210, 9, k, 10+j] for object MR and [20261210, 9, k, 20+j] for byte MR. The decision rule is that of C (trace-cluster upper bound < 0). Test: one configuration (msr_prxy_1, f = 0.05; s3fifo, wtinyLFU) was run to check parsing. Its values are not used beyond the full run.

## 2026-12-10 17:05 PKT — Redis study: calibration prefix rounded to a full window (deviation 2026-12-10d)
After the run, a check of the calibration result (`calib_dbsize`) against C found 158/159 pairs within the registered tolerance (1% or 5 keys). The exception was cloudphysics__w51 at f = 0.05: `calib_dbsize` 79329 for C = 83443, and mean DBSIZE/C 1.43. Cause: the extended prefix of deviation 2026-12-10c (236890 requests) ends inside a window, and the client reports full windows only. The last reported window therefore ended at request 200000, before the cache had filled. Fix: the extended prefix is rounded up to a window boundary. Only this pair was rerun; its earlier file is in results/redis_study/superseded_calib_window/. The other 158 pairs met the registered calibration criterion and are kept. Hypothesis outcomes computed before this rerun (all four supported, 159 pairs incl. the unconverged one) are superseded by the analysis after it.

## 2026-12-10 night — after supervisor review: P6 definition in the object-size study; exploratory additions
- **P6 fallback.** HAP's P6 (paper Table 1, and src/pathA_sim.cpp, which reports `final_source = no-switch-best-static`) falls back to the best static schedule when the beam ends worse. src/bytesim.cpp did not, and the registered BH2 scored the raw beam (0.0021 [0.0002, 0.0045]; beam worse than static on 50 pairs). The paper now reports both. The registered BH2 is unchanged. The P6-consistent value 0.0034 [0.0018, 0.0055] (results/bytesim/exploratory_floor.json) is identical to flooring each pair's gain at 0. Both are below delta.
- **Exploratory, added after outcomes were known (labelled as such in the paper):**
  - HC3 with libCacheSim's S3-FIFO as the baseline (reproduction/holdout/exploratory_lcs_s3fifo_baseline.py);
  - margin sensitivity at delta 0.01 / 0.005 (reproduction/exploratory_margin_sensitivity.py);
  - S3-FIFO difference diagnosis (tests/external_validation/s3fifo_diff_diagnosis.py);
  - two-pool controller table (reproduction/make_pool_controller_table.py).
- **Disclosure.** The all21 `CACHEUS` in src/pathA_sim.cpp is degenerate: identical weight updates make it always pick the LRU victim, so it equals LRU on all 264 pairs. It is not fixed, because it is used only in the all21 sensitivity pool; the paper discloses it.
- **Supplement.** It had been reading stale local copies of table_policies.tex and table_all_families.tex (from 2026-11-29). These were replaced by the current generated files (old copies kept as *.bak-20261210-stale).
- **Clean-clone reproduction (2026-12-10 night).** The documented asset sequence was run in a fresh shallow clone of the public branch (commit 523ea63). All steps succeeded: make verify 15/15, check_paper_numbers OVERALL OK. Problems found and fixed:
  - The committed noise-floor table and two beta=1 values in noise_floor_results.tex were stale relative to results/raw/noise_floor.csv. The beta=1 stationary-corrected gains were -0.000047 / -0.000040 and are now -0.000053 / -0.000047; several table entries changed in the 4th decimal. They were regenerated, and the paper uses the regenerated values.
  - run_noise_floor.py emitted older wording with an unescaped % and _ and no \Description. It now emits the manuscript's text, so regeneration is idempotent.
  - analyze_independent_drift.py recorded absolute machine paths; it now records repo-relative paths.

## 2026-12-10 night — second supervisor review
- **Second-implementation table (Supplement).** The table was stale: it showed S3-FIFO numbers from before the ghost-queue fix (e.g. 2,136 vs 2,043; +463). A fresh rerun of tests/external_validation/run_cross_validation.py matches the committed CSV: S3-FIFO is exact on 10 of 11 configurations and differs by 42 misses on btree C=565. The table and the main text ("within 0.52 pp") are corrected. The Python reference is described as a second implementation written by the authors.
- **CAR diagnosis (exploratory).** tests/external_validation/car_diff_diagnosis.py models ours, libCacheSim, and the published pseudocode. Ours vs published: mean -0.0001, max 0.0217. libCacheSim vs published: mean +0.0048, max 0.0513.
- **HC4 without CAR (exploratory).** Pool modern5, reproduction/holdout/exploratory_hc4_modern5.py, 159 pairs. Global best static is S3-FIFO; T-S is 0.0023 [0.0004, 0.0044]. HC4 holds.
- **End-to-end spot check.** reproduction/end_to_end_spotcheck.py reran pathA_sim in a fresh clone for 3 pairs. All 144 archived rows (policies, oracle, controllers) matched exactly.
- **Supplement.** Floats are kept within their sections (placeins), and tables are numbered per section.
