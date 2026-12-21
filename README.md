# runtime-policy-switching

Experiments and manuscript for *What the old policy leaves behind: a measurement study of runtime cache-policy switching in Redis, Valkey and Linux*, prepared for the Journal of Systems Architecture.

The paper studies what happens when a running system changes its cache-eviction policy in place:
`maxmemory-policy` changes in Redis 8.0.6 and Valkey 9.2.2, and the Linux MGLRU/classic-LRU toggle.

## Layout

- `docs/EXPERIMENT_PLAN.md`: plan for R1 to R3 and K1 to K3, with a deviations log. R4 was added later
  and is exploratory.
- `docs/PLAN_R5.md`: plan for R5, with deviations. Each part was tagged before its first measured run
  (`plan-r5a`, `plan-r5cd`, `plan-r5ef`, `plan-r5g`).
- `docs/PLAN_R6.md`: plan for R6 (tag `plan-r6`), with deviations.
- `docs/PLAN_R7.md`: plan for R7 (tag `plan-r7`), with deviations.
- `docs/PLAN_R8.md`: plan for R8 (tag `plan-r8`), with deviations.
- `docs/CLAIMS.md`: the numbers of the abstract, the conclusion and the kernel sections with their source files (generated).
- `docs/REVISION.md`: what changed in the paper and why.
- `docs/CHECKSUMS.md`: SHA-256 of the source archives, patches and traces.
- `experiments/redis/`, `experiments/kernel/`: code, configurations and patches.
- `results/`: raw results and summaries, with versions and seeds. Start with the README of each block.
- `submission/`: manuscript source and the submission package.

## Reproduce

`make setup redis-build kernel-build test` prepares everything. The experiments take more than a
day on our laptop: `make r1 r2 r3 k1 k2 k3`, then `make r5 r6`.

From the saved raw results, without rerunning anything:

- `submission/regenerate.sh` recomputes the analyses, checks them with independent code, and makes
  every table and figure and the number check.
- `submission/build.sh` does the same and builds the PDF and the submission package.

## Related work by the same author

This repository is separate from the earlier Headroom Audit Protocol (HAP) study
(`anoneurx/drift-gating-reproducibility`). Some starting code (the Redis replay client and the
kernel build scripts) comes from there; each copied file says where it came from.

## Licence

- Code: MIT (`LICENSE`).
- Results, documentation and manuscript text and figures: CC BY 4.0 (`LICENSE-CC-BY-4.0`).
- `experiments/redis/patches/*.diff` modify Redis 8.0.6 or Valkey 9.2.2 and stay under the licence of that
  project. `experiments/kernel/build/mglru-switch-fix.patch` is kernel code under GPL-2.0.
- `elsarticle.cls` and `elsarticle-num.bst` are Elsevier's, under the LaTeX Project Public License.

Run metadata records the git commit at the time of each run. The history was rewritten once before
publication to remove a local working file, so some recorded ids do not exist in this repository.
