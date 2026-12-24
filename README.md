# What changing the cache policy of a running system costs

Code, plans, raw results and manuscript for *What changing the cache policy of a running system costs: latency spikes and
out-of-memory kills in Linux, stale metadata in Redis and Valkey*.
Archived at https://doi.org/10.5281/zenodo.25613448.

## Layout

- `paper/`: source and PDF of the paper and its supplement. `make_figs.py` draws Figure 3 from `results/`.
- `docs/`: the plan of every experiment, unedited, with deviations, and the checksums of sources and traces.
- `experiments/kernel/`: the MGLRU toggle (K2, K3, R5e to R5g, R11, R15). `experiments/redis/`: Redis and Valkey.
- `results/`: raw results and summaries, with versions and seeds.
- `tests/`: tests of the experimental patch.

| Result in the paper | Data |
|---|---|
| Duration of the toggle | `results/k2`, `k2_fix`, `k2_618`, `k2_618_small` |
| Request latency | `results/r5f` |
| Both on a physical machine | `results/r15` |
| Out-of-memory kills | `results/r5g`, `r5g_618` |
| Static and switched designs | `results/k3`, `k3_fix`, `r5e` |
| One switch, Redis and Valkey | `results/r5a`, `r5b`, `r5c`, `r6e`, `r7b_*` |
| Production traces | `results/r10`, `r10_r13.json` |
| Throughput during the switch | `results/r9` |

## Conditions that the paper does not report

Many Redis and Valkey runs also contain servers with an experimental patch that repairs the metadata after a switch
(conditions `eager`, `lazy`, `lazy15` and similar; `experiments/redis/patches/`, results `r2`, `r8b`, `r14`). It removed 63% to 81% of
the extra misses on the synthetic workload and none on average on the 39 production traces.

The plans in `docs/` cover more experiments than the paper uses; the tag `full-study` has all of them with their code and results.

## Reproduce

`python -m experiments.r9_analysis` and `python -m experiments.r10_analysis` recompute the summaries of R9, R10 and R11 from raw data,
and `python -m experiments.r15_analysis` that of R15. To repeat R15 elsewhere, move `results/r15` away and run
`sudo python3 experiments/kernel/laptop.py`.
`experiments/redis/build.sh` and `experiments/kernel/build/build_kernel.sh` build the servers and kernels; the folder must have no space in its path.
Traces are not redistributed; `experiments/redis/workloads/` downloads and selects them.

## Licence

Code: MIT (`LICENSE`). Results, documentation and manuscript: CC BY 4.0 (`LICENSE-CC-BY-4.0`). The Redis and Valkey patches stay under the
licences of those projects, and `experiments/kernel/build/mglru-switch-fix.patch` is kernel code under GPL-2.0.
