# Kernel results: K1 testbed, K2 toggle cost, K3 static vs switched

Written 2026-12-18 from the run directories below. All numbers come from those files.

- K1: `results/k1/20261218T213259Z/` (passed). An earlier attempt, `results/k1/20261218T213148Z/`,
  had the same counters but failed its kernel-version check because the parser did not find the
  version line behind firmware escape codes; the parser was fixed and the check rerun.
- K2: `results/k2/20261218T221210Z/` (`analysis.json`, `runs.csv`, console logs)
- K3: `results/k3/20261218T222329Z/` (`analysis.json`, `oracle.json`, `runs.csv`, `ctl-seed*.jsonl`)

Testbed: QEMU 11.1.3 with KVM, guest Linux 6.6.165 (x86_64 defconfig plus
`experiments/kernel/build/kernel.config.fragment`; `CONFIG_LRU_GEN=y`, `CONFIG_LRU_GEN_ENABLED=y`,
no swap), built by `experiments/kernel/build/build_kernel.sh` with gcc 16.2. 6.6.165 replaces the
plan's 6.6.1, which does not compile with gcc 16 (see plan, Deviations). Data: 4.5 GiB file on an
ext4 virtio disk, host `cache=none`. One fresh guest per run, so every run starts with an empty page
cache. Host: AMD Ryzen 5 3500U, Linux 7.1.5.

## K1: testbed acceptance

K3's phased workload, seed 1, in a cgroup with `memory.max` = 256 MiB, under each design:

| | static classic | static MGLRU |
|---|---|---|
| `lru_gen/enabled` during run | 0x0000 | 0x0007 |
| cgroup `workingset_refault_file` | 309,915 | 325,724 |
| cgroup `pgscan` | 1,899,670 | 1,656,434 |
| cgroup `pgsteal` | 1,006,504 | 1,022,666 |

All checks passed: the testbed creates memory pressure and refaults in both conditions, unlike the
earlier HAP QEMU run.

## K2: cost of the toggle

10 repetitions per point, 2 vCPUs, 6 GiB guest, no cgroup limit. The page cache was filled with
`read()` of the first N GiB; in every run the cached amount grew by at least 95% of N.

| Page cache | MGLRU→classic write, mean (95% CI) | classic→MGLRU write, mean (95% CI) |
|---|---|---|
| 0.25 GiB | 5.21 ms (3.85–7.03) | 4.40 ms (3.26–5.72) |
| 0.5 GiB | 10.01 ms (7.28–13.03) | 6.61 ms (5.51–7.94) |
| 1 GiB | 15.92 ms (12.37–20.00) | 15.74 ms (11.67–20.41) |
| 2 GiB | 29.39 ms (25.07–34.35) | 24.06 ms (22.40–26.09) |
| 4 GiB | 50.44 ms (45.71–55.59) | 43.23 ms (40.27–47.91) |

The write grows roughly linearly with resident page cache, about 11 to 12 ms per GiB, in both
directions.

After the toggle, a re-read of the same (fully cached) range caused no refaults in any run
(`workingset_refault_file` delta 0): no memory pressure, so no reclaim. The re-read time did change,
but in the way the target design's control does, not as a transient: after MGLRU→classic the
re-read took about as long as in the classic control (e.g. 4 GiB: 463.9 ms vs control classic
477.5 ms), and after classic→MGLRU about as long as in the MGLRU control (320.5 ms vs 342.4 ms).
Measured against the control that starts in the same design (the plan's "runtime excess"), this
shows as +121.5 ms (CI +102.8 to +140.5) for MGLRU→classic and −157.0 ms (CI −176.5 to −138.0) for
classic→MGLRU at 4 GiB. In this setup an all-hit read of cached pages is slower under classic LRU
than under MGLRU, and the toggle switches to that cost at once.

## K3: static vs switched

Phased workload in a 256 MiB cgroup, file accessed through `mmap`: Zipf(1.0) reads over 1 GiB,
2 GiB sequential scan, Zipf again, a 384 MiB region looped 4 times, Zipf again. 5 seeds.
Runtime is the sum of the phase times (oracle runs also include their toggle writes).

| Condition | Runtime, mean (95% CI) | Refaults | Major faults |
|---|---|---|---|
| static classic | 29.58 s (29.36–29.81) | 309,922 | 151,540 |
| static MGLRU | 33.29 s (32.13–34.58) | 324,281 | 166,319 |
| oracle | 29.65 s (29.56–29.79) | 310,014 | 151,542 |
| online | 32.07 s (31.86–32.26) | 282,611 | 161,242 |

- Classic LRU was faster in every phase except the first Zipf phase, where both took 8.30 s on
  average. The oracle, fixed from the static runs before any oracle run, chose MGLRU for that phase
  on this tie and classic for the rest; it is indistinguishable from static classic
  (+0.07 s, CI −0.15 to +0.30).
- The workload therefore does not have the property the plan asked for (phases that favour
  different designs); the phases were fixed in `configs/k3.yaml` before any measured run and were
  not changed after seeing results.
- Online switcher (refault-rate EWMA, 20% hysteresis, 5 s cooldown, starting in MGLRU) toggled 3 or
  4 times per run and ended in classic in 4 of 5 runs. It was slower than the best static design by
  2.48 s (CI +2.23 to +2.83), with fewer refaults (−27,311, CI −44,640 to −7,800) and more major
  faults (+9,702, CI +7,908 to +11,495).
- Decision (plan): the online switcher is not better than the best static design.
