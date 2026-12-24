# Plan R15: the MGLRU toggle on a physical machine

Written on 2026-12-25, before any measured run below. The SHA-256 of this file, the runner and both workload programs is stored
in `results/r15/metadata.jsonl` when the runner starts.

## Why

K2, R5f and R11 ran in virtual machines. R15 repeats the toggle time (K2) and the request latency (R5f) directly on a laptop,
to see whether the results are produced by virtualization. No embedded board is available; that stays a limitation.

## Machine

A laptop with an AMD Ryzen 5 3500U (4 cores, 8 threads), 32 GB of memory and an NVMe disk, Linux 7.1.5 as packaged by Kali.
This kernel contains the upstream fix of the toggle race (symbol `lru_switch`), so R15 says nothing about unfixed kernels.
The usual desktop stays loaded but unused, on mains power. Frequency governor as the system sets it.
Unlike in a guest, the memory of other programs is on the same lists and is converted by the toggle too.

## R15a: duration of the toggle (as K2)

- 0.25, 0.5, 1, 2 and 4 GiB of a data file in the page cache; MGLRU to classic, classic to MGLRU, and a control in each design.
- Before each run: write out dirty data, drop the page cache, set the starting design. Then read the range, toggle (or not), read it again.
- 10 repetitions, 200 runs. Order within a repetition shuffled with seed 20261225 + repetition.
- Outcomes: mean duration of the write per size, 95% bootstrap interval as in K2; slope of a least-squares line of duration against
  all pages on the LRU lists before the toggle (file and anonymous, all programs), per direction. A run counts if 95% of the range is resident.

## R15b: request latency around the toggle (as R5f)

- Program, limits (512 MiB, 2 GiB), anonymous memory (1.25 times the limit), rate, length, toggle time, conditions, repetitions (20) and
  seeds (101 to 120) of R5f. 160 runs. 3 GiB zram swap with the kernel's default compressor, preferred over the disk swap.
- Before each run: drop the page cache, set the starting design, create a new cgroup.
- Order within a repetition shuffled with seed 20262225 + repetition.
- Outcomes and tests of R5f: p99 and maximum latency within 0.5 s of the toggle against the control with the same starting design,
  Welch t test on log latency, Holm over the 8 tests of R15b.

## Rules

- Everything is reported, whatever it shows. No run is repeated because of its result.
- One check run of each part comes first (`smoke.jsonl`); it is not a result. If a check fails, the runner stops before measuring.
- If the workload is killed for lack of memory, the run is recorded in `kills.jsonl` and not repeated. After three kills R15b stops.
- The kill stress test (R5g) is not run here, because this is a computer in use.
- Processor time used by other programs is recorded for each run. No run is excluded for it.
- An interrupted runner continues with the runs that are missing.
