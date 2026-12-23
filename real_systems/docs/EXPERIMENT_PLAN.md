# Experiment plan

Working title: *Switching Cache Policies at Runtime: State Translation in the Linux Kernel and Redis*
Target venue: Journal of Systems Architecture (Elsevier). See `guidance/jsa-author-guidelines.md`.
Plan written: 2026-12-18. Nothing in this plan has been run yet.

## Question

What happens when a running system changes its cache-eviction policy in place, and when does that
switch pay off? We study two real mechanisms:

- **Redis:** `CONFIG SET maxmemory-policy` (for example `allkeys-lru` ↔ `allkeys-lfu`) on a live server.
- **Linux kernel:** writing `/sys/kernel/mm/lru_gen/enabled` toggles the multi-generational LRU (MGLRU)
  and the classic active/inactive LRU at runtime. When it does, the kernel moves every folio between the
  two list structures.

## Rules

1. Each experiment below is fixed here before it is run: workload, conditions, metrics, repetitions
   and the comparison that decides the outcome. Any change is logged in the "Deviations" section,
   with its date and reason, before the affected run.
2. Every result is reported as it comes out, including null and negative results. No rerunning
   until the numbers look better.
3. Seeds, software versions and hardware are recorded with every result file.

## Prior evidence (from the earlier HAP project, not results of this paper)

- On 159 trace/capacity pairs, live oracle-schedule switching in Redis 8.0.6 was worse than the best
  static policy by a mean of 0.28 percentage points of miss ratio (95% CI −0.47 to −0.12). The oracle
  headroom was 0.16 points. Switching on those traces did not pay off.
- An earlier QEMU run of the MGLRU toggle saw zero refaults because the workload never created memory
  pressure (anonymous memory, no swap, cgroup limit above the working set). It is a null run and is
  not reused.

These motivate R1/R2: one candidate reason that live switching underperforms is the state the old
policy leaves behind.

## Redis

### R1: State left behind at a switch

Hypothesis: Redis keeps LRU and LFU metadata in the same 24-bit `lru` field of each object and does
not convert it on `CONFIG SET maxmemory-policy`. After LRU→LFU, existing keys therefore carry an LFU
counter equal to the low 8 bits of their LRU clock (unrelated to their access frequency), and after
LFU→LRU their idle time is computed from a packed (decay-time, counter) value.

Steps:
1. Read the Redis 8.0.6 source (`object.c`, `evict.c`, `config.c`) and confirm or refute the
   hypothesis from the code.
2. Direct probe: fill a server under `allkeys-lru` with keys of known, controlled access counts,
   switch to `allkeys-lfu`, and read `OBJECT FREQ` for every key. Repeat in the other direction with
   `OBJECT IDLETIME`. Measure the rank correlation between the true access count and the value Redis
   reports, before and after the switch.
3. Eviction effect: a workload with a stable hot set, switched once at a fixed point; record per-window
   miss ratio for the 10 windows after the switch, against a static run of the target policy started
   from an empty cache and from a warmed cache.

Outcome measure: miss-ratio excess over the static target policy in the windows after the switch,
and the time until it falls within the static run's run-to-run noise (measured from 5 repetitions).
If the code shows that the state is converted, R1 is reported as a negative finding and R2 is dropped.

### R2: State translation on switch (only if R1 confirms the problem)

A small Redis patch that, on a policy change, rewrites each object's `lru` field into the target
policy's format (LRU→LFU: counter from recency rank; LFU→LRU: recency from the decay timestamp).
Two variants: eager (a full keyspace pass at the switch) and lazy (convert on the next access or
eviction sample).

Metrics: transient miss-ratio excess (as in R1), time the switch blocks the server (eager variant),
p50/p99 request latency in the 1 s around the switch, and memory overhead. Stock vs eager vs lazy,
5 repetitions each.

### R3: Workloads with phase changes

Workloads where LRU and LFU differ by a large margin: popularity shift (a stable hot set replaced by
a new one), scan bursts over a stable hot set, and production traces already in the HAP repo with
detected phase changes. Conditions: static LRU, static LFU, oracle schedule, and an online controller
(fixed before the run: decide from miss ratio over the last window with a fixed hysteresis), each
on stock Redis and on the R2 patch.

Metrics: miss ratio, throughput, p99 latency. Decision: is the online controller on the patched
server better than the best static policy, with a 95% bootstrap CI that excludes zero?

## Kernel

### K1: Working testbed

QEMU/KVM guest, Linux 6.6.1 (or a newer stable release, recorded), a file-backed workload on a virtio
disk (`cache=none` on the host, so guest reads reach the device) inside a memory cgroup whose limit is
below the working set. Acceptance check before any measurement: the workload produces refaults and
reclaim (`workingset_refault_file`, `pgscan`, `pgsteal` > 0) in every condition.

### K2: Cost of the toggle

Time to complete the `lru_gen/enabled` write (both directions) as the amount of resident page cache
grows (e.g. 0.25, 0.5, 1, 2, 4 GiB), and the refaults and runtime excess in the seconds after it.
10 repetitions per point.

### K3: Static vs switched

Workloads with phases known to favor one of the two designs (sequential scan, looping access larger
than memory, Zipf-skewed random access), run under static classic LRU, static MGLRU, an oracle
schedule, and an online switcher (refault-rate trigger, parameters fixed before the run).
Metrics: runtime, refaults, major faults. 5 repetitions. Same decision rule as R3.

## Follow-up (added 2026-12-19, after R1-R3, before any R4 code or run)

R1-R3 point to two weaknesses: the LFU→LRU translation drops the frequency tie-break that the stale
state kept (R2: +0.38 points against stock), and the window-level online controller switches
blindly (R3: +1.29 points against the best static policy). R4 tests one fix for each. It is
exploratory: the fixes were designed after seeing R1-R3, so R4 is evaluated only on data the fixes
were not designed on, and R1-R3 stay reported unchanged.

### R4a: LFU→LRU translation that keeps the frequency tie-break

Change: on LFU→LRU, a key's idle time becomes `60·Δ + (59 − floor(59·c/255))` seconds (Δ = minutes
since its LFU timestamp, c = its counter), so minute-level recency is kept and, inside a minute, a
higher counter looks more recent. Selected by a new config `lru-translate-freq yes`.
Workload, pacing and windows as in R2 part A, LFU→LRU only, new seeds 6-10.
Conditions: stock, eager v1, eager v2, lazy v2, static LRU from the start. Decision: is eager v2
better than stock (mean excess over 10 windows, paired bootstrap 95% CI excluding zero)?

### R4b: shadow-cache controller

Change: the controller simulates LRU and Redis-style LFU (log counter, factor 10, initial 5,
one-minute decay, 5-key sampled eviction) on a 1/16 spatial sample of keys (hash of the key) with
1/16 of the real cache capacity in keys, and after each window switches to the policy whose shadow
had the lower miss ratio (EWMA, alpha 0.5) when it is lower by more than 5%, at most once per
2 windows, after 3 warm-up windows. Parameters fixed here and not tuned.
Evaluation set (not used to design anything): popularity_shift and scan_bursts with new seeds 6-10,
and the HAP `_s202` traces selected by the R3 rule (real_app_*, ≤ 600,000 refs, SHA-256 listed).
Conditions: static LRU, static LFU, oracle (patched, eager v2), window controller (patched, eager
v2), shadow controller on stock, shadow controller on patched (eager v2); R3 settings otherwise.
Decision: is the shadow controller on the patched server better than the best static policy,
pooled and per workload (paired bootstrap 95% CI excluding zero)?

All R4 runs are done one at a time on an otherwise idle machine and every result is reported.

## Order

R1 → R2 → K1 → K2 → K3 → R3, then the manuscript. R1 is first because it is quick and decides
whether state translation is the paper's core contribution.

## Deviations

### 2026-12-18: earlier unrecorded work discarded
Earlier unrecorded R1/R2/K1 work discarded (in-place patched source, non-functional patch, placeholder
K1 check, no saved runs); redone from scratch. The earlier patch is kept for reference only in
`experiments/redis/patches/old-agent-attempt.diff`.

### 2026-12-18: guest kernel 6.6.165 instead of 6.6.1
Linux 6.6.1 does not compile with the host's gcc 16.2 (its C23 default breaks
`arch/x86/realmode`). K1 allows "a newer stable release, recorded", so K1-K3 use 6.6.165, the 6.6
longterm release current on this date (tarball SHA-256 from kernel.org `sha256sums.asc`). Logged
before any kernel measurement.

### 2026-12-18: R1 step 3 run in both switch directions
Step 3 says "switched once"; it is run for LRU→LFU and for LFU→LRU (each a single switch), with all
other settings in `experiments/redis/configs/r1_eviction.yaml`, fixed before the run. Logged before
the run.

### 2026-12-18: R3 uses HAP application traces, not production traces
The production traces behind the HAP Redis study (Alibaba block and others) are not in the HAP repo
(marked upstream-only, not redistributable). R3 uses instead the redistributable application page
traces listed in the HAP repo's `part2/traces/manifest.csv`, selected by a rule that uses no
outcomes: source `real_app_*`, seed `s101`, at most 600,000 references, SHA-256 listed (10 traces).
"Detected phase changes" is not used as a criterion because no per-trace detection labels are
published there. Logged before any R3 run.

### 2026-12-18: R3 static conditions run once (stock build)
Without a policy change the R2 patch takes no action (translation runs only on a change), so static
LRU and static LFU are run on the stock build only and serve as the static reference for both the
stock and the patched switching conditions. Oracle and online conditions run on both builds; the
patched build uses `lru-translate eager`. Logged before any R3 run.

### 2026-12-18: R2 adds a blocking-time sweep
In addition to the planned transient measurement, R2 measures the time the switch blocks the server
at 100k, 1M and 4M keys (stock, eager, lazy; both directions; 5 repetitions). This adds a
measurement and changes none of the planned ones. Logged before the R2 run.

### 2026-12-18: stopping points removed by the author
The author asked for all experiments to be run without the intermediate review stops in
`docs/AGENT_PROMPT.md` (R1 report, R2 design approval, smoke-only for R2/R3/K2/K3). The R2 design
(`experiments/redis/r2_design.md`) and the controller parameters (configs) were written before the
measured runs but were not reviewed by the author first.

### 2026-12-19: R2 and R3 trace replays repeated on an idle machine
The first R2 run (`results/r2/20261218T223427Z`) and the first R3 run
(`results/r3/20261218T224220Z`) overlapped in time. R2's latency and blocking-time measurements are
sensitive to that load, and 3.2% of R3's trace windows fell below 95% of the target rate. Both are
repeated, one at a time with no other experiment running: R2 in full (unchanged config) and R3 for
the ten trace workloads (unchanged config; oracle derived from that run's own static runs). The
reason is the measurement conditions, decided before seeing any repeated result. Both the first and
the repeated runs are kept and reported; neither replaces the other.

### 2026-12-19: R4 run concurrently, R3 trace repeat moved last
To finish sooner, R4a and R4b run at the same time, 6 parallel runs each (was 4; parallelism is
not a measurement parameter), after the R2 idle repeat finishes. Miss ratio is the decision metric
of both and every window records its achieved rate; R4a's latency numbers are measured under that
load and are reported as such. The idle repeat of the R3 trace replays runs after R4. A 70-second
build of the R4 patch (nice 19) overlapped the R2 idle repeat at about 01:51-01:52; this is
reported with that run. Logged before any R4 run.

### 2026-12-19: R4b trace replays to be repeated at the R3 parallelism
Running R4a and R4b together at 6 parallel runs each overloaded the 20,000 requests/s trace replays:
1,502 of the first 3,090 trace windows ran below 95% of the target rate (minimum 7,427/s). The
synthetic windows were unaffected (none below 95%). The ten R4b trace workloads are therefore
repeated with 4 parallel runs and nothing else running (`configs/r4b_traces_repeat.yaml`, otherwise
identical). Decided from the achieved rates only, before any R4b miss ratio was looked at. Fixed
now: the R4b decision uses the synthetic workloads of the first run and the traces of the repeat;
the first run's own full analysis is reported next to it.
