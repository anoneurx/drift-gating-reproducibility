# Plan R14: no conversion on LFU to LRU, and a larger repeat of one R9 condition

Written on 2026-12-23, after R1 to R12 were analysed and before any run below. Not committed at the time of the runs;
the SHA-256 of this file, the runner and both patches is stored in `results/r14/metadata.json`. Every earlier result
stays in the paper as measured.

## Why

1. Translating on LFU to LRU raised the miss ratio by 0.45 (Redis) and 0.65 points (Valkey) in R5a and R5b. The raw LFU field
   already orders keys by recency and then frequency; the conversion drops the frequency. New patches
   (`r14-redis-translation-v5.diff`, `r14-valkey-translation-v2.diff`) convert only on LRU to LFU. The old behaviour is
   available as `lru-translate-to-lru yes`.
2. In R9, lazy translation on Valkey under eviction (LRU to LFU) lost 3.4 points of first-second throughput (CI -10.0 to +1.0), because of
   repetition 0. Looking at that run before writing this plan showed that its throughput was already at 76% of the baseline in the
   second before the switch. Ten repetitions cannot settle whether lazy translation costs throughput here.

## R14a: LFU to LRU, new patch against the unmodified server

- The switch experiment of R5a and R5b, LFU to LRU only, Redis 8.0.6 and Valkey 9.2.2, seeds 3001 to 3010 (never used).
- Conditions: unmodified server; new patch with `lru-translate lazy`. 40 runs, 8 in parallel as in R5b.
- Outcome: mean miss ratio of the ten windows after the switch, paired by seed, 95% t interval, per server.
- The fix works if the interval of (new patch minus unmodified) lies within +-0.10 points on both servers.
- Pacing rule as before: 95% of the windows at 95% of the target rate or more. Invalid runs are repeated once.

## R14b: Valkey, eviction, LRU to LFU, 20 further repetitions

- R9's runner and settings, modes `stock` and `lazy` (build `valkey-patched2`; its LRU to LFU code is that of R9), repetitions 100 to 119,
  order within a repetition shuffled with seed 20261222 + repetition. 40 runs, one at a time.
- Outcome: O1 (first-second throughput) of R9, lazy minus stock, paired, bootstrap 95% interval as in R9. Negligible if the interval lies within
  +-2 points, the rule of R9. O2 and the slowest probe request are reported besides.
- All runs count in this outcome. Secondary: the same without repetitions in which either run was below 90% of its baseline
  in the second *before* the switch, a disturbance the switch cannot have caused.
- R14b does not replace the R9 result; both are reported, and also the pooled estimate over the 30 repetitions.

Each part runs once and is reported whatever it shows.

## Deviations

- 2026-12-23, during R14a: the laptop had to be shut down for travel. The runner was changed to resume (`run_a` skips the runs already
  saved); nothing else in it changed, but its SHA-256, and that of this file, differ from those in `metadata.json`. Complete runs are kept and
  unfinished ones run again with the same seeds. R14b had finished. No outcome had been analysed at that point.
