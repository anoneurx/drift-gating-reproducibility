# R2 results: translating the lru field on a policy switch

Written 2026-12-19 from `results/r2/20261218T223427Z/` (`analysis.json`, `windows.jsonl`,
`switches.jsonl`, `blocking.csv`). All numbers come from those files.
Patch and design: `experiments/redis/patches/r2-translation.diff` (SHA-256 in the run's
`metadata.json`), `experiments/redis/r2_design.md`. Tests: `tests/test_r2_patch.py` (10 passed); Redis's own test suite on the patched build:
3,634 tests passed, none failed (`redis_testsuite_patched.log` in this directory).

Run conditions: from 23:42 onwards the R3 run shared the machine (load average 3 to 4 on 8
threads). All 1,200 transient windows kept the target rate (minimum 4,998 requests/s, none below
95%). The blocking-time sweep (part B) ran entirely during R3, so its times may be higher than on
an idle machine.

## Part A: transient after one switch

Workload and pacing as in R1 step 3 (5,000 requests/s, 10 s windows, switch after 20 windows,
10 windows recorded). 5 seeds per condition. Excess = condition − static target policy run from
the start, paired by seed, 95% bootstrap CI, in percentage points of miss ratio.

### LRU→LFU

| | Mean excess, 10 windows | Excess, first window | Peak window mean miss ratio |
|---|---|---|---|
| stock | +2.35 (+2.26 to +2.47) | +4.16 | 26.10% (window 3) |
| eager | +0.74 (+0.68 to +0.84) | +1.64 | 20.33% (window 2) |
| lazy | +0.75 (+0.69 to +0.86) | +1.63 | 20.35% (window 2) |

Static LFU: 17.76% mean over the same windows.

- Translation removed about two thirds of the penalty: eager − stock −1.61 points (CI −1.65 to
  −1.58), lazy − stock −1.60 (CI −1.64 to −1.56). Eager and lazy did not differ measurably.
- Settling, by the band rule (min–max of the 5 static runs per window): lazy from window index 6.
  Stock and eager count as not settled because their last window (index 9) lay just above that
  window's band (stock 17.65%, eager 17.64%, band 17.54% to 17.64%, i.e. outside by about 0.01
  points or less). Ignoring that last window, stock is inside the band from index 7 and eager from
  index 5. The rule is applied as written; the last-window miss is within rounding of the band edge.
  R1 step 3 had stock settling at index 7 against its own static runs; the stock switched runs of
  R1 and R2 differ by at most 0.53 points in any window.
- By the end of the lazy runs, 40,803 to 40,817 objects had been converted lazily, about the whole
  resident set.

### LFU→LRU

| | Mean excess, 10 windows | Excess, first window |
|---|---|---|
| stock | −0.19 (−0.21 to −0.17) | −1.67 |
| eager | +0.19 (+0.08 to +0.28) | +0.76 |
| lazy | +0.16 (+0.07 to +0.24) | +0.67 |

- Translation made this direction slightly worse: eager − stock +0.38 points (CI +0.26 to +0.48),
  lazy − stock +0.35 (CI +0.25 to +0.44).
- The stale LFU field read as an LRU clock keeps recency at minute resolution and breaks ties
  within a minute by the LFU counter (R1 probe). The translation keeps only minute-resolution
  recency and drops the counter. Losing that tie-break is one possible reason for the difference;
  R4a tried to restore it and did not close the gap (`results/r4/README.md`). This is a negative result for
  the LFU→LRU translation as designed.

### Cost at the switch (about 41,000 resident keys)

| | Server time in the handler | CONFIG SET round trip |
|---|---|---|
| eager, LRU→LFU | 14.8 to 15.9 ms | 15.1 to 16.5 ms |
| lazy, LRU→LFU | 2.9 to 5.4 ms | 3.2 to 8.4 ms |
| eager, LFU→LRU | 3.9 to 5.0 ms | 4.3 to 5.3 ms |
| lazy, LFU→LRU | 3 to 7 µs | 0.28 to 0.40 ms |
| stock (both) | none | 0.18 to 0.34 ms |

Single-request latency (separate process, 1,000 GETs/s to hot keys) within ±0.5 s of the switch:
p50 and p99 did not change visibly in any condition (p99 means 2.08 to 2.33 ms near the switch,
2.09 to 2.40 ms in the baseline second 5 s earlier). The maximum did: with eager LRU→LFU the
slowest request near the switch took 15.67 ms on average over seeds (baseline 3.09 ms), matching
the handler time; with lazy LRU→LFU 4.99 ms (baseline 3.21 ms). With about 1,000 requests in the
interval, one blocked request does not move the p99.

Memory: `used_memory` changed by 11.9 to 20.6 KB across the switch in every condition, including
stock (the switch itself and the INFO calls). The lazy variant's 16 KiB sample could not be
separated from this. The patch adds no per-object memory (it reuses a bit of the type field).

## Part B: blocking time against key count

Keys created with `DEBUG POPULATE` (32 B values), no memory limit, 5 repetitions. Mean server time
in the policy-change handler (95% CI):

| Keys | eager LRU→LFU | eager LFU→LRU | lazy LRU→LFU | lazy LFU→LRU |
|---|---|---|---|---|
| 100,000 | 53.0 ms (49.4–55.8) | 18.4 ms (15.5–20.5) | 5.8 ms (4.7–6.4) | < 0.01 ms |
| 1,000,000 | 395.5 ms (391.9–398.4) | 151.7 ms (147.8–155.5) | 7.1 ms (5.5–8.3) | < 0.01 ms |
| 4,000,000 | 1,726.4 ms (1,689.1–1,764.7) | 644.7 ms (620.0–669.5) | 9.3 ms (8.7–9.8) | 0.01 ms |

Stock: no handler; CONFIG SET round trip 0.28 to 0.39 ms at every size.

- Eager translation blocks the server for about 0.4 µs per key LRU→LFU (pass to collect idle
  times, sort, pass to convert) and about 0.16 µs per key LFU→LRU (one pass). At 4 million keys
  that is 1.7 s and 0.6 s with the server unresponsive.
- Lazy LRU→LFU costs the 4,096-key sample (6 to 9 ms here, growing slowly with key count because
  fair random sampling walks more buckets); lazy LFU→LRU costs nothing at the switch.
- The per-access cost of lazy conversion is spread over later requests and is not visible in the
  part A latency percentiles.

## Summary

Translation is worth doing for LRU→LFU: it removed about two thirds of the miss-ratio penalty, and
the lazy variant does so with a pause of under 10 ms even at 4 million keys. For LFU→LRU the stale
state was already harmless, and the translation as designed made the miss ratio slightly worse.

## Idle-machine repeat (2026-12-19)

`results/r2/20261219T004600Z/`, same config, run with no other experiment on the machine (logged
in the plan before it started). Exception: a 70-second build of the R4 patch at nice 19 ran from
about 01:51 to 01:52; it overlapped windows of the seed-1 runs (no policy switch fell inside it).
All 1,200 windows kept the target rate (minimum 4,998 requests/s).

| | First run | Repeat |
|---|---|---|
| LRU→LFU excess, stock | +2.35 (+2.26 to +2.47) | +2.27 (+2.17 to +2.42) |
| LRU→LFU excess, eager | +0.74 (+0.68 to +0.84) | +0.74 (+0.70 to +0.80) |
| LRU→LFU excess, lazy | +0.75 (+0.69 to +0.86) | +0.75 (+0.69 to +0.82) |
| LRU→LFU eager − stock | −1.61 (−1.65 to −1.58) | −1.54 (−1.62 to −1.46) |
| LRU→LFU lazy − stock | −1.60 (−1.64 to −1.56) | −1.53 (−1.61 to −1.45) |
| LFU→LRU eager − stock | +0.38 (+0.26 to +0.48) | +0.49 (+0.45 to +0.53) |
| LFU→LRU lazy − stock | +0.35 (+0.25 to +0.44) | +0.51 (+0.47 to +0.56) |
| Eager LRU→LFU handler, ~41k keys (mean of seeds) | 15.4 ms | 21.8 ms |
| Slowest request near eager LRU→LFU switch | 15.7 ms | 22.1 ms |

Settling (band rule): stock LRU→LFU from window index 7, eager 6, lazy 6 in the repeat.

Blocking-time sweep, server time in the handler (first run → repeat, repeat 95% CI):

| Keys | eager LRU→LFU | eager LFU→LRU | lazy LRU→LFU |
|---|---|---|---|
| 100,000 | 53.0 → 42.8 ms (34.7–48.1) | 18.4 → 14.4 ms (13.5–15.0) | 5.8 → 4.7 ms (4.6–4.8) |
| 1,000,000 | 395.5 → 378.4 ms (374.5–384.4) | 151.7 → 142.3 ms (139.9–144.9) | 7.1 → 7.3 ms (6.5–8.4) |
| 4,000,000 | 1,726.4 → 1,591.7 ms (1,588.4–1,597.0) | 644.7 → 573.1 ms (555.5–592.8) | 9.3 → 7.9 ms (7.5–8.1) |

The conclusions are unchanged: translation removes about two thirds of the LRU→LFU penalty, the
v1 LFU→LRU translation is slightly worse than stock, and lazy translation stays below 10 ms. On
the idle machine the eager blocking times were 4% to 22% lower; the lazy ones changed by between
−19% and +2%. The eager handler time inside the
transient runs was higher in the repeat (21.8 against 15.4 ms); those runs share the machine with
each other (4 in parallel) in both cases, so this measures run-to-run variation, not idle cost.
