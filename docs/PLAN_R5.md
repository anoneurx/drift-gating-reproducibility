# Plan R5: revision experiments

Written 2026-12-19, after R1-R4. Each block below is committed and tagged (`plan-r5a`, ...) and the
tag pushed to the public repository before the first run of that block. The tag date on GitHub is
the external timestamp. R1-R4 stay reported as they are.

## Rules for every R5 run

1. One experiment at a time, started through `experiments/guarded_run.py`. It refuses to start when
   another experiment, build or test suite is running, and records start, end, load average and the
   busiest other processes every 30 s in `environment.jsonl`. Parallel runs inside one experiment
   are part of its design and stated here. The desktop session stays open and is visible in that log.
2. Pacing: a run (one server, one seed, one condition) is valid if at most 5% of its windows fall
   below 95% of the target rate. Invalid runs are kept, marked, and repeated once with the same
   seed. If the repeat is invalid too, the block stops and the problem goes to the authors.
3. No condition, seed, workload or trace is dropped after results are seen.
4. Statistics: the unit is the run. Each run is reduced to one number (mean miss ratio over the
   stated windows), so correlation between windows does not enter the intervals. Differences are
   paired by seed. Reported: mean difference, 95% t interval (primary) and 95% percentile bootstrap
   (secondary; it can under-cover with few runs), two-sided paired t test. Holm correction over each
   named family at 0.05. Pooled results over workloads resample whole workloads, with a
   random-intercept mixed model as a check, and are always shown with the per-workload values.

## R5a: headline switch experiment with 20 seeds, Redis 8.0.6 (tag `plan-r5a`)

Confirmatory for eager and lazy; exploratory for v3.

- Workload, pacing and windows as R2 part A: 200,000 keys of 256 B, hot set 20,000 keys with 80% of
  requests, 16 MB limit, 5,000 requests/s, 10 s windows, switch after 20 windows, 10 windows after.
- New seeds 101-120. Both directions. 8 parallel runs (R2 used 4). No latency probe.
- Conditions: static target policy (stock build), stock, eager, lazy. LFU→LRU also eager v3.
- v3 replaces the flawed v2 offset. Idle time is `60·Δ + 59 − floor(59·ln(1+c/4)/ln(1+255/4))`
  seconds for counter c. The offset is distinct for every c from 0 to 15 (v2 merged 5 to 8). The
  constant 4 was chosen from that property of the formula alone. One version is tested, once.
- Outcome: mean miss ratio over the 10 windows after the switch.

## R5b: the same experiment on Valkey 9.2.2 (tag `plan-r5a`, same commit)

- Valkey 9.2.2 also registers `maxmemory-policy` without an apply function. The patch is a port of
  the Redis one (`patches/r5-valkey-translation.diff`); the comparison is the unmodified build.
- Same workload, seeds, windows, parallelism and outcome. Conditions: static target policy, stock,
  eager, lazy. v3 is not ported. Memory limit 16 MB on both servers; Valkey stores more keys per
  byte, so absolute miss ratios are not compared between servers.

Family for Holm (9 tests): {eager, lazy} − stock in both directions on Redis and on Valkey (8),
and v3 − stock on Redis LFU→LRU (1).
Decision for each: the Holm-adjusted test rejects and the t interval excludes zero.

## Deviations

(none yet)
