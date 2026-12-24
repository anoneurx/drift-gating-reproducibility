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

## R5c: larger memory, Redis 8.0.6 (tag `plan-r5cd`)

- Everything of R5a scaled by 8, so that requests per key per second stay the same: 128 MB limit,
  1,600,000 keys of 256 B, hot set 160,000 keys, 40,000 requests/s. New seeds 201-210.
- To hold this rate, one server-side script call handles 20 keys in order (R5a: 1 key). Eviction
  runs between calls, so the limit can be exceeded by at most 20 keys.
- Conditions: static target, stock, eager, lazy; both directions. 3 parallel runs.
- Outcome and tests as R5a. Holm family: {eager, lazy} − stock, two directions (4 tests).

## R5d: production traces and controllers that switch (tag `plan-r5cd`)

- Why: the R3/R4b application traces gave 83% to 100% misses, and no controller switched on them.
- Candidates, in this order: Twitter cache samples `2020Mar/cluster001` to `cluster054` (GET and GETS
  requests; github.com/twitter/cache-trace, CC BY 4.0), then MSR Cambridge block traces hm_0, prn_0,
  prn_1, proj_0, proj_4, prxy_0, usr_2, web_2. First 1,000,000 requests of each.
- Selection uses properties of the trace only, never a cache result: at least 500,000 requests and
  distinct keys / requests at most 0.4 (this fraction is a lower bound on the miss ratio). The first
  10 Twitter and 4 MSR traces that pass are used. Every candidate examined is listed with its values.
  Selected (`results/r5/trace_selection.json`): Twitter 1, 2, 3, 4, 6, 7, 8, 9, 14, 16 and MSR hm_0, prn_0, proj_0, prxy_0.
- Cache sizes: 10% and 30% of each trace's distinct keys. Both are reported for every trace.
- 20,000 requests/s, windows of 20,000 requests, 5 seeds, 5 parallel runs. Values are 256 B.
- Conditions: static LRU; static LFU; the per-window best-static schedule on stock and on lazy; on
  lazy: window controller starting in LRU and in LFU (parameters of R3), probe controller starting in
  LRU and in LFU, shadow controller starting in LRU (parameters of R4b).
- The probe controller has a different trigger: every 10 windows it runs the other policy for 2
  windows and keeps the better one, so it switches on every trace. Its parameters are not tuned.
- The per-window best-static schedule takes, per window, the policy with the lower mean static miss
  ratio. It ignores the state a switch inherits and is not an upper bound.
- Outcome per run: miss ratio over windows 5 to the end.
  - Starting-policy effect = static(starting policy) − better static policy.
  - Switching effect = controller − static(starting policy). The two add up to the total difference.
- Reported for every trace and size, with the number of switches. Pooled values resample whole
  traces (both sizes together); a mixed model with a random intercept per trace is the check.
- Holm family: switching effect different from zero for the 5 controllers, and schedule lazy − stock
  (6 pooled tests, paired by trace: t test over trace means).

## R5e: kernel phases with anonymous memory and swap (tag `plan-r5ef`)

- Guest: Linux 6.6.165 as before plus swap and zram (`kernel-swap.config.fragment`), 4 vCPUs, 3 GiB
  zram swap. One process in a 512 MiB cgroup with 768 MiB of anonymous memory that persists over
  all phases:
  1. `anon_zipf`: Zipf(0.9) touches of the 768 MiB, 1 in 8 a write.
  2. `anon_with_file_stream`: Zipf touches of 400 MiB while 4 GiB of file is read once, in order.
     Designed to favour MGLRU: a used anonymous set that fits, next to single-use file pages.
  3. `file_loop`: fifteen passes over 640 MiB of mapped file. Expected to favour classic LRU (K3).
  4. `anon_zipf` again.
- Acceptance first (seed 999, not reported as a result): file and anonymous refaults, scans, reclaim
  and swap traffic must all be above zero under both designs. If not, the block stops.
- Fixed before this plan was tagged, after the acceptance run and two smoke runs (seed 1, not
  reported): phases were made two to five times longer, because 3 to 4 s is shorter than the
  switcher's cooldown of 5 s; and the switcher now counts file plus anonymous refaults, because it
  could not see swap activity. K3 had no swap, so its signal is the same.
- Conditions: static classic, static MGLRU, per-phase best-static schedule (fixed from the static
  runs), online switcher of K3. 10 seeds (11-20), one guest at a time.
- Outcome: total runtime; also per phase. Holm family: MGLRU − classic in total and per phase (5
  tests), schedule − better static, online − better static (7 in all). If no phase favours MGLRU,
  the paper says so; the phases are not redesigned.

## R5f: request latency while the MGLRU setting is toggled under load (tag `plan-r5ef`)

- Same guest. Open loop: 2,000 requests/s of 16 Zipf page touches over anonymous memory of 1.25 times
  the cgroup limit, while another thread keeps reading a 1 GiB file range. Latency counts from the
  scheduled start, so a stall is charged to every request it delays.
- 20 s per run, toggle at 10 s. Limits 512 MiB and 2 GiB. Conditions: classic→MGLRU, MGLRU→classic,
  and a control without a toggle in each starting design. 20 fresh guests per cell (seeds 101-120).
- Outcome: p99 and maximum latency within 0.5 s of the toggle, against the control that starts in the
  same design. Welch t tests on log latency; Holm over 8 (2 measures, 2 directions, 2 sizes).
  Duration of the write is reported as well.

## R5e and R5f on a kernel with the upstream fix, and R5g (tag `plan-r5g`)

Written on 2026-12-19 after the R5e run described under Deviations was killed, and before any run below.

- Decision of the authors (2026-12-19): run R5e and R5f on a kernel that has the upstream fix. The
  kill on the unmodified kernel is reported in the paper, and the paper says which kernel each
  experiment used.
- Kernel: Linux 6.6.165 with `experiments/kernel/build/mglru-switch-fix.patch`, a backport of upstream
  commit a6a8c087dce0 ("mm/mglru: fix cgroup OOM during MGLRU state switching", merged 2026-04-05).
  Same configuration as before. K1-K3 stay on the unmodified kernel.
- R5e and R5f: all runs again, in new directories, with the conditions, seeds, outcomes and tests given
  above. The 21 finished R5e runs on the unmodified kernel stay in the repository
  (`results/r5e/20261219T205145Z`), are named in the paper as an incomplete block, and are not mixed
  with the new runs. The acceptance check is repeated on the new kernel first.
- Order of the R5e runs, changed before the first measured run: smoke runs showed that the speed of
  the host drifts (the same guest took 49 s at 22:00 and 56 to 59 s at 23:40, on both kernels). The
  old order ran all static runs first. Now a first pass of static runs (20 runs,
  `schedule_pass.jsonl`) only chooses the schedule, and a second pass runs all four conditions for
  each seed, with a rotating order (40 runs, `runs.jsonl`). All reported comparisons use the second
  pass. R5f already alternates its conditions.
- Smoke runs before the tag, not reported as results: one kill test per kernel (seed 201, three
  times), one R5e seed (11) on the fixed kernel, and alternating runs of both kernels with seed 1
  (`results/smoke/r5e_kernel_ab`).
- If the workload is killed again: the run is recorded in `kills.json`, is not repeated, and is
  reported. In R5e its seed is left out of every comparison. In R5f the other runs of the cell are used.
- R5g, kills during toggles: the R5e guest (512 MiB limit, 768 MiB anonymous, zram swap), one phase of
  12 million Zipf touches, while the setting is flipped every 0.2 s. 20 guests per kernel (seeds
  201-220), unmodified and fixed, alternating. Outcome: workload killed by the out-of-memory killer or
  not; exact 95% intervals and Fisher's exact test (one test, no family). This is a stress test: the
  rate says nothing about how often a single change of the setting causes a kill.

## Analysis code

`experiments/redis/r5_analysis.py` (R5a, R5b) and `experiments/r5_analysis2.py` (R5c-R5f) were
committed before the runs they analyse and tested on synthetic data (`tests/test_r5_analysis2.py`).
Harness smoke tests used seed 991 (R5c), synthetic traces (R5d) and seed 1 (R5e, R5f), in
`results/smoke/`. They are not reported as results.

## Deviations

- 2026-12-19, R5e: the acceptance run and the smoke runs of R5e and R5f came before the tag
  `plan-r5ef`. The acceptance check is repeated after the tag with the final phases.
- 2026-12-19, R5c: a power cut stopped the run directory `20261219T112058Z` at about 12:15 UTC, after
  30 of 80 runs. All 30 have every window and switch record and are kept. The other 50 (including the
  3 that were in progress) run in the same directory with the same config, seeds and binaries, through
  a new `--resume` option of `r5cd.py` (`tests/test_r5_resume.py`). A run is kept only if its records
  are complete; miss ratios are not used for that. The host was rebooted between the two parts. Logged
  before the resumed part started and before any R5c miss ratio was compared between conditions.
- 2026-12-19, R5c: the resumed part was stopped at 16:54 UTC when the session that had started it was
  restarted, with 63 of 80 runs finished. The other 17 (including those in progress) run through
  `--resume` again, under the same rule. From 16:39 UTC a web browser of the desktop user was open
  (about 20% to 30% of one CPU in the process log). Every window of the finished runs kept its
  request rate, so they are kept. From here on the queue runs as a separate system service.
- 2026-12-19, guard: `guarded_run.py` refused to start R5d because it searched for the compiler name
  `cc1` anywhere in a command line and a browser process id string contained it. The compiler is now
  matched by program name. No run was affected.
- 2026-12-19, R5e: the block stopped at the first online-switcher run (seed 11, directory
  `20261219T205145Z`). All 20 static runs and the schedule run for seed 11 had finished. The workload
  was killed (guest exit 137) after the switcher's second change of design, from classic to MGLRU.
  The guest console did not record the reason. Diagnostic runs, not reported as measurements
  (`results/smoke/r5e_oom_diagnosis/`): five repeats of the same run finished normally; a stress guest
  that toggles the setting every 0.2 s was killed by the cgroup out-of-memory killer about 1.3 s
  after boot, with 131,528 kB of the 3 GiB swap in use; the same guest without toggles finished.
  This fits a race between the toggle and reclaim that was reported on the Linux kernel mailing list
  in 2026 ("mm/mglru: fix cgroup OOM during MGLRU state switching"). The remaining R5e runs and all of
  R5f wait for the authors' decision on how to treat kills.
- 2026-12-19, R5d, found after the runs: the calibrated memory limits leave out about 450 keys' worth of
  server memory. At the 10% size, twitter_001 held 4.8% of its keys, twitter_002 7.6% and msr_prxy_0
  8.8%; all other cells were within 0.6 points of 10% or between 25.3% and 29.9%. All conditions of a
  cell had the same limit, so comparisons within a cell are not affected. The shadow controller
  simulated the nominal size, which is too large for twitter_001. Nothing was rerun; the paper says so.
