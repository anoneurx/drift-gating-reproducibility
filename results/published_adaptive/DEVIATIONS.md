# Deviations and notes: PREREG_PUBLISHED_ADAPTIVE.md (commit 8cafaad)

1. **libCacheSim SR-LRU crashes standalone on two UMass cells.** `sr_lru` (libCacheSim's `SR_LRU_init`,
   exposed through our build copy) segfaults (exit 139) on financial1__asu1 at f = 0.001 (C = 36) and
   financial1__asu13 at f = 0.10 (C = 4,936), on both the warm-up and full spans. Reproduced by hand. The
   analysis needs every policy on a pair, so these 2 of 88 UMass pairs are dropped (86 analyzed). The
   pre-specification did not anticipate missing cells. No other cell failed.
2. **Reuse of existing held-out cells** (stated in the pre-specification as already existing): 1,113 cells
   (lru, arc, lecar, cacheus, s3fifo, sieve, wtinyLFU at 1/5/10% WSS) were copied from
   results/holdout/raw/libcachesim_policies{,2}.csv, computed by the same method with the original
   libCacheSim binary (commit 9fb64ef). Our build copy gives identical miss ratios to that binary on all
   ten shared policies (sanity check on the bundled sample trace).
3. **Working directory.** cachesim writes a `result/` log per trace into its working directory; the UMass
   run wrote these into the repository and they were deleted; the held-out run used $HOME/.cache/pub2_run.
4. **Held-out SR-LRU crashes.** The same libCacheSim SR-LRU segfault occurred on 2 new held-out cells
   (msr__msr_prxy_0 and alibabaBlock__alibabaBlock_228, both f = 0.10); those 2 of 212 pairs are dropped
   (210 analyzed).
5. **Draft wording.** The draft reports trace-cluster intervals except where it says "pair CI".
