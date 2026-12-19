# runtime-policy-switching

Experiments and manuscript for *What the old policy leaves behind: switching cache policies at
runtime in Redis and the Linux kernel*, prepared for the Journal of Systems Architecture.

The paper studies what happens when a running system changes its cache-eviction policy in place:
Redis `maxmemory-policy` changes and the Linux MGLRU/classic-LRU toggle.

## Layout

- `docs/EXPERIMENT_PLAN.md`: the experiments, fixed before they are run, with a deviations log.
- `guidance/`: the JSA author guide summary and the writing-style checklist.
- `experiments/redis/`, `experiments/kernel/`: code for each experiment (added as work starts).
- `results/`: raw results and summaries, with versions and seeds.
- `submission/`: the JSA submission package.

## Status

Plan written 2026-12-18. All experiments (R1-R3, K1-K3 and the follow-up R4) were run on
2026-12-18/19.
Results: `results/r1/README.md`, `results/r2/README.md`, `results/r3/README.md`,
`results/r4/README.md`, `results/kernel/README.md`. Submission package: `submission/package/` (see
`submission/SUBMISSION_CHECKLIST.md` for what the authors still need to do).

Reproduce: `make setup redis-build kernel-build test`, then `make r1 r2 r3 k1 k2 k3`;
`submission/build.sh` regenerates figures and the manuscript.

## Related work by the same author

This repository is separate from the earlier Headroom Audit Protocol (HAP) study
(`anoneurx/drift-gating-reproducibility`). Some starting code (the Redis replay client and the
kernel build scripts) comes from there; each copied file says where it came from.

## Licence

- Code: MIT (`LICENSE`).
- Results, documentation and manuscript text and figures: CC BY 4.0 (`LICENSE-CC-BY-4.0`).
- `experiments/redis/patches/*.diff` modify Redis 8.0.6 and stay under the licence of Redis 8.0.6.
- `elsarticle.cls` and `elsarticle-num.bst` are Elsevier's, under the LaTeX Project Public License.

Run metadata records the git commit at the time of each run. The history was rewritten once before
publication to remove a local working file, so some recorded ids do not exist in this repository.
