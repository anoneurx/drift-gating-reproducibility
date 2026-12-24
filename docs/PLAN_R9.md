# R9: throughput and request latency during a policy switch under load

Written 2026-12-22, before the first measured run. Not committed (the author's choice); the
SHA-256 of this file and of `experiments/redis/r9_throughput.py` is stored in each run's
`metadata.json` instead of a git tag.

## Question

R2 measured how long a switch blocks the server and how the miss ratio settles afterwards, at a
paced load. It did not measure what a client sees: how many requests per second the server
completes, and how long single requests take, while a `CONFIG SET maxmemory-policy` lands in the
middle of a saturating load. R9 measures this for stock Redis and Valkey and for the translating
builds (eager and lazy).

## Design

- Builds: Redis 8.0.6 `stock` and `patched4` (translation v4); Valkey 9.2.2 `valkey-stock` and
  `valkey-patched`.
- Modes: `stock` (stock build, no translation), `eager` and `lazy` (patched build,
  `lru-translate eager|lazy`), and `none` (stock build, no switch: control).
- Directions: LRU → LFU (`allkeys-lru` → `allkeys-lfu`) and LFU → LRU.
- Scenarios:
  - `read`: 2,000,000 keys `key:%012d`, 32-byte values, `maxmemory 0`; load is GET on uniform
    random keys (`redis-benchmark -t get -r 2000000`, 50 clients, pipeline 1, 2 threads).
  - `evict`: the same fill, then `maxmemory` set to 80% of `used_memory`; load is GET and SET
    (two benchmark processes, 25 clients each) on 4,000,000 random keys, so misses insert and the
    server evicts all the time.
- Timeline per run: fill, sleep 1.2 s (LRU clock), start load, switch at t = 10 s, stop at t = 22 s.
- Throughput: `total_commands_processed` sampled every 100 ms from INFO (separate connection).
- Latency: a separate probe sends single GETs to random existing keys at 1,000 per second and
  records each round trip.
- Pinning: server on CPU 0, benchmark on CPUs 2–5, probe and sampler on CPUs 6–7. Runs are serial.
- Repetitions: 10; within a repetition the condition order is shuffled with seed 20261222 + rep.
- `hz 10`, `maxmemory-samples 5`, `lfu-log-factor 10`, `lfu-decay-time 1`, persistence off.

## Outcomes (fixed now)

Per run, with t = 0 at the switch:

- O1 dip: mean throughput in [0, 1) s divided by mean throughput in [−6, −1) s.
- O2 after: mean throughput in [2, 12) s divided by the same baseline.
- O3 probe p99 and maximum latency for requests sent in [−0.5, 0.5) s, divided by the same
  statistics over [−5.5, −4.5) s.
- O4 `CONFIG SET` round-trip time.

Each mode is compared with `stock` within the same build, scenario and direction: paired by
repetition, bootstrap 95% CI of the mean difference (10,000 resamples, seed 20261222). The
control `none` gives the noise level of O1–O3 without a switch. A difference counts as
negligible if its CI lies within ±2 percentage points of throughput (O1, O2).

Everything is reported, whatever the result. Deviations are logged below.

## Deviations

(none yet)

## Results (finished 2026-12-23 ~03:10, 320/320 runs, no deviations from the plan)

Analysis: `python -m experiments.r9_analysis` -> `results/r9/r9.json`.

- Eager: first-second throughput vs stock -0.3 to -90.9 pp (worst: Redis read LRU->LFU, 8% of baseline,
  slowest probe 986 ms). Slowest probe 54-986 ms across the eight conditions.
- Lazy: within 2.2 pp of stock (mean) in the first second in 7 of 8 conditions; slowest probe 1.4-21 ms.
  Exception: Valkey evict LRU->LFU, -3.4 [-10.0, +1.0] pp, driven by one repetition at 73%.
  Redis evict LRU->LFU lazy: -1.7 [-3.2, -0.2] pp (small but the CI excludes 0).
- [2,12) s after the switch: no mode differs from stock by more than 2 pp on average.
- Formal "negligible" (CI inside +-2 pp) holds for lazy only in some cells; most lazy CIs cross 2 pp
  because run-to-run noise (non-switching control vs stock) reaches 1.5 pp. Reported as such.
