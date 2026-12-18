# runtime-policy-switching

Experiments and manuscript for *Switching Cache Policies at Runtime: State Translation in the Linux
Kernel and Redis* (working title), prepared for the Journal of Systems Architecture.

The paper studies what happens when a running system changes its cache-eviction policy in place:
Redis `maxmemory-policy` changes and the Linux MGLRU/classic-LRU toggle.

## Layout

- `docs/EXPERIMENT_PLAN.md`: the experiments, fixed before they are run, with a deviations log.
- `guidance/`: the JSA author guide summary and the writing-style checklist.
- `experiments/redis/`, `experiments/kernel/`: code for each experiment (added as work starts).
- `results/`: raw results and summaries, with versions and seeds.
- `submission/`: the JSA submission package.

## Status

Plan written 2026-12-18. No experiment has been run yet.

## Related work by the same author

This repository is separate from the earlier Headroom Audit Protocol (HAP) study
(`anoneurx/drift-gating-reproducibility`). Some starting code (the Redis replay client and the
kernel build scripts) comes from there; each copied file says where it came from.
