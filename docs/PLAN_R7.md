# Plan R7: one larger test of the ledger controller, and an ARM processor

Written on 2026-12-20, after R6 was analysed and published, before any run below and before any trace named below was
downloaded (tag `plan-r7`). The rules of `docs/PLAN_R6.md` apply.

## Why

R6a left the question open. The ledger controller was ahead of both static policies on average, but the intervals included
zero. With the spread seen there, 25 traces could not settle differences of this size; 59 (against static LRU) and 64 (against static LFU)
are needed for a power of 80%. R7a is that test on new traces. It is run **once**, and its result is reported next to that of
R6a whatever it is. R6a stays in the paper. Nothing of the controller is changed: same code, same settings as tag `plan-r6`.

## R7a: 90 further traces

- Three public collections of block traces, as oracleGeneral files of the cache-datasets copy used in R6: CloudPhysics w13 to w106 in order;
  Tencent and Alibaba cloud volumes in the order of the SHA-256 of their file names. From each the first 30 volumes that pass: at least
  1,000,000 requests, and at most 0.4 distinct keys per request among the first 1,000,000, which are replayed. At most
  300 volumes per collection are looked at; if fewer than 30 pass, the test uses those. No cache result is looked at.
- Files with fewer than 1,000,000 requests are dropped, as are keys' sizes and times, as before.
- Cache for 10% and 30% of the distinct keys, memory limit fitted as in R6a, 20,000 requests/s, windows of 20,000 requests, 2 seeds,
  five runs in parallel. Conditions: static LRU, static LFU, ledger from LFU, shadow from LFU.
- Outcome and unit as in R6a: miss ratio over windows 5 to the end, mean over seeds and sizes, the trace is the unit.
- Two primary tests, t tests with Holm's correction: ledger from LFU minus static LFU, and minus static LRU. The claim "better than fixing
  either policy for all workloads" needs both.
- Separate planned check, as in R6a: non-inferiority to the better static policy of each cell, margin 0.25 points, upper 95% bound.
- Secondary, without tests: each collection apart; ledger minus shadow from LFU; worst cells; R6a and R7a side by side. The two are not pooled
  into one test.
- Limit known in advance: these are block traces only. No further public collection of key-value traces with many separate traces is at hand.

## R7b: an ARM processor, Valkey and the larger cache on other machines

The switch experiment as in R6e (static, unmodified, lazy; both directions; 8 new seeds) on GitHub-hosted runners, one job each:

| Job | Runner | Server | Seeds |
|---|---|---|---|
| arm-redis | ubuntu-24.04-arm | Redis 8.0.6 | 1101 to 1108 |
| arm-valkey | ubuntu-24.04-arm | Valkey 9.2.2 | 1111 to 1118 |
| x86-valkey | ubuntu-24.04 | Valkey 9.2.2 | 1121 to 1128 |

Outcome, intervals and pacing rule as in R6e. The question is whether sign and rough size hold. A job with slow runs is repeated once.

## Deviations

- 2026-12-21: R7a ran once, 23:47 to 04:24 PKT (20 Dec 18:47 to 23:24 UTC). A web browser of the machine's user stayed
  open; in 206 of 553 load samples (`results/r7/r7a.environment.jsonl`) other programs used more than one processor.
  All 1,440 runs passed the pacing rule (three runs had one slow window of 50), so nothing was repeated. Reported in the paper.
- The heading of R7b names the larger cache, but the job list above has no job for it, and none was run.
