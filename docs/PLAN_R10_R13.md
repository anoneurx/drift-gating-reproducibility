# Plan R10 to R13: four checks of the combined paper's weakest points

Written on 2026-12-23, after R1 to R9 and the simulation study were analysed, and before any measured run below. The tag
`plan-r10` marks this commit. Every block runs once and is reported whatever it shows. The planned analysis is
`experiments/r10_analysis.py`, the order of the runs is `experiments/run_r10_r13.sh`; both are in the tagged commit.

## Why

1. The largest effect in Redis comes from one synthetic workload (R5a). R5d has production traces, but with schedules that switch often.
2. The Linux results come from one kernel series (6.6) in guests with 2 or 4 processors.
3. Some timing runs shared the laptop with other programs.
4. The rule that replay is accurate when the cache C is small relative to the window W was found after looking at the data.

## R10: one LRU to LFU switch on production traces (Redis 8.0.6)

- The 39 production traces of R5d (14) and R6a (25). They have been used before, so this is a new experiment on known traces, not a
  test on unseen ones. First 1,000,000 requests of each; cache for 10% and 30% of the distinct keys in that part, limit fitted as in R6a.
- 20,000 requests/s, windows of 20,000 requests, one switch at the middle window, one run per cell and condition.
- Conditions: static LFU; switch on the unmodified server ("stale"); switch with lazy translation, limit 15 (`patched4`).
- Outcome: mean miss ratio of the ten windows after the switch; per trace the mean of the two cache sizes.
- Two primary tests, two-sided t tests over the 39 trace means, Holm's correction: stale minus static LFU; lazy minus stale. Wilcoxon as a check.
  Reported besides: lazy minus static, the number of cells with a penalty of at least one point, the largest penalty.
- A run with a window below 95% of the planned rate is slow. The main result uses all runs; the result without the slow cells is given beside it.
- Limit known in advance: a replayed trace is compressed in time. The switch comes about 25 seconds after the start, so the age
  spread that the stale field carries is seconds, not hours.

## R11: Linux 6.18.70 (longterm), unmodified, and a small guest

- Same guest programs and settings as K2, K3, R5f and R5g; only the kernel differs. The source of 6.18.70 does not contain the upstream fix
  for switching MGLRU (a6a8c087dce0); this was checked before the runs. No fixed 6.18 kernel is tested.
- K2: all five sizes, 10 repetitions. K3: 5 seeds. R5f: 10 repetitions (20 on 6.6). R5g: 20 guests.
- Small guest: K2 with 1 processor, 512 MiB of memory and 64, 128 and 256 MiB of page cache. This is the memory size of a small embedded
  Linux system on a laptop processor under KVM. It is not an embedded device, and the paper must say so.
- Descriptive. Questions: does the toggle time still grow with the resident pages; is the best static design still not beaten by switching
  in K3; do kills still happen while the setting is flipped.

## R12: the C/W rule on traces that no simulation had used

- The 140 traces of R7a and R8a, less every trace in the simulation study's corpora (CloudPhysics w25, w41, w51) and less two seen in the smoke
  test of the script (w13, w17): 135 traces. Caches of 1%, 5% and 10% of the distinct keys, W = 10,000 and 50,000 requests: 810 pairs.
- Same simulator, five policies and settings as the frozen run. Schedule: the replay oracle's (best policy of each window). d = live minus replay
  miss ratio; material error: |d| >= 0.02. S = switches, N = measured requests.
- H1: material errors are rare when C/W < 0.1: the upper end of the 95% interval of their rate is below 5%, and so is the upper
  end of the exact 95% interval of the share of traces with any such error (the bootstrap interval is empty when no error occurs).
- H2: they are more frequent when C/W >= 1 than when C/W < 0.1: the interval of the difference excludes zero.
- H3: |d| <= S*C/N on at least 95% of pairs.
- Intervals: bootstrap over traces, 5,000 resamples.

## R13: K2 and K3 on the fixed 6.6 kernel again, alone

- The same runs as R6k (`k2_fix`, `k3_fix`), one after the other, with nothing else of ours running. `guarded_run` refuses to start beside
  another experiment and records every 30 seconds what other processes use the processor. The desktop session of the laptop stays open.
- Reported beside the first runs. Agreement means: same sign and overlapping 95% intervals.

## Deviations

- Before the tag: smoke tests of the runners. For R12 they covered two traces (12 pairs), whose results were seen; both traces are excluded.
  For R10 they covered the first 200,000 requests of two traces, checked for pacing only; the miss ratios were not looked at.
- 2026-12-23, after the tag, before the timed blocks: functional smoke tests of the 6.18.70 guests (one repetition each, `results/smoke/`).
  The one R5g guest among them used seed 201 and was killed, so the outcome of one of the 20 planned guests was seen beforehand.
  In the R5f smoke test (repetition 0, beside a processor-heavy job) one guest of eight was killed after its single toggle, MGLRU to classic
  at 512 MiB. Killed guests are recorded in `kills.json`, never repeated; the latency ratios are then those of the guests that survived.
  Three smoke tests started together first and overwrote each other's boot image; that failed attempt is kept in `results/smoke/r5f_618`.
- 2026-12-23 08:50 UTC, while R10 was running and before any timed kernel block had started: the author asked to finish earlier. Only three
  kernel blocks run, in this order: R5g on 6.18.70, the small guest, K2 on 6.18.70. Not run: K3 and R5f on 6.18.70, and all of R13. The cut
  was made for time, with no result of these blocks known except the smoke tests above.
- After R10: the tagged analysis script divided the misses of a window by the number of cached keys (`keys`) instead of the number of requests,
  which gave impossible values (a penalty of 432 points). Corrected to misses per request, the outcome this plan names. No run was changed.
- The split of R10 by cache size in the paper was not planned.
- 2026-12-23 09:05 UTC: R5g on 6.18.70, the small guest and K2 on 6.18.70 finished as planned; nothing was repeated.
