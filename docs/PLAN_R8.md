# Plan R8: a lower switching price for the ledger controller, and a higher counter limit for translation

Written on 2026-12-21, after R7 was analysed and published, before any run below and before any trace named below was
downloaded (tag `plan-r8`). The rules of `docs/PLAN_R6.md` apply. R6a, R7a and every earlier block stay in the paper as they are.

## Why

Two parameters of the paper were set without a search. The ledger controller's price, 10% of the cached keys, was taken from a
coarse grid in R6; the counter given to translated keys on LRU to LFU, 5, was "a choice made without data" (`experiments/redis/r2_design.md`).
R8 chooses each by a search on data that earlier blocks already used, fixes it here, and tests it once on new data.

## Design (done before this plan; not a result)

- Controller: simulation with the Redis-like cache of `experiments/redis/ghost` on the 129 traces of R5d, R6a and R7a, both cache
  sizes (`docs/r8_design/controller.md`). The simulator gave the R6 controller 0.21 points behind the better static policy on the R7a
  traces, against 0.27 measured. Price 0.05 had the smallest mean distance of the prices tried (0.01, 0.02, 0.03, 0.05, 0.07, 0.10,
  0.20): 0.127 points against 0.173 for 0.10 over all 258 cells. Other changes tried (ghosts of 1/4 of the keys, a first decision
  after a few full windows, decay of the account, a lower price for the first switch only) were not better.
- Translation: the switch experiment of R5a, LRU to LFU only, on seeds 101 to 103 (already used in R5a), with limits 5, 10, 15,
  20 and 30 (`configs/r8_design.yaml`, `results/r8_design/`). Share of the stale penalty removed, mean of 3 seeds, no slow run:
  limit 5: 0.63, 10: 0.76, 15: 0.81, 20: 0.77, 30: 0.47. Choice: limit 15. Three seeds are few; R8b tests it on ten new ones.

## R8a: 50 further traces

- The same lists, order and selection rule as R7a (`workloads/r8traces.py`), continued after the last volume R7a examined:
  the next 25 Tencent and the next 25 Alibaba volumes that pass. CloudPhysics is left out: R6a and R7a used most of its volumes.
- Cache for 10% and 30% of the distinct keys, memory limit fitted as in R6a, 20,000 requests/s, windows of 20,000 requests, seeds 1 and 2.
- Conditions: static LRU, static LFU, the R6 ledger controller (price 0.10) and the same controller with price 0.05, both from LFU,
  with lazy translation as in R7a (`configs/r8.yaml`). 800 runs.
- Outcome as in R6a and R7a: miss ratio from window 5 to the end; per cell the mean of the seeds; per trace the mean of the two sizes.
- Three primary tests, two-sided t tests over the 50 trace means with Holm's correction: price 0.05 minus price 0.10; price 0.05 minus
  static LFU; price 0.05 minus static LRU. "Better than both" needs the last two. Wilcoxon signed-rank as a check.
- Reported besides: the distance to the better static policy of each cell with its interval, the margin of 0.25 points as in R6a,
  the share of each static policy's distance that the controller closes, and the result per source.
- Pacing rule as before; invalid runs are repeated once. R8a runs once and is reported whatever it shows, beside R6a and R7a.

## R8b: the counter limit on new seeds

- The switch experiment of R5a, Redis 8.0.6, LRU to LFU only (the limit does not act on LFU to LRU), seeds 2001 to 2010, never used.
- Conditions: unmodified, lazy translation with limit 5 (as in the paper), lazy translation with the chosen limit, static LFU warm
  (`configs/r8b.yaml`). Build `patched4` = the paper's patch with the limit as a setting, `lru-translate-max`
  (`patches/r8-redis-translation-v4.diff`); with the default of 5 it behaves as `patched3`.
- Primary test: chosen limit minus limit 5, mean miss ratio of the ten windows after the switch, paired by seed, two-sided t test.
  Reported besides: the share of the stale penalty that each removes.
- Pacing rule as before. Runs once.

## Deviations

- 2026-12-21, before the tag: the selection module for R8a was started by mistake and stopped within seconds. It had
  fetched no volume (its log and the folder `traces/r8` were empty), so no R8a trace was seen before the tag.
- 2026-12-21, after the runs: all 800 runs of R8a and all 40 of R8b passed the pacing rule (no slow window), so nothing was
  repeated. The process logs show no outside program above 10% of a processor. No other deviation.
