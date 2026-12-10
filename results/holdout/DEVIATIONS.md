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
