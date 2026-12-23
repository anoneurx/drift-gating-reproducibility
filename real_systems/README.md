# runtime-policy-switching

Code, plans, raw results and manuscript for *Changing the replacement policy of a running system: cost, safety and metadata translation in Redis, Valkey and Linux*, prepared for the Journal of Systems Architecture. This is the one repository the paper needs: experiments on real systems and the simulation study.

The paper studies what happens when a running system changes its cache-eviction policy in place:
`maxmemory-policy` changes in Redis 8.0.6 and Valkey 9.2.2, and the Linux MGLRU/classic-LRU toggle.

## Layout

- `paper/`: source of the combined paper and its supplement, with the scripts that make its tables and figures.
- `simulation/`: the trace-driven part (simulator, plans, results); see `simulation/README.md`.
- `docs/PLAN_R9.md`, `docs/PLAN_R10_R13.md` (tag `plan-r10`): throughput during a switch; one switch on production traces,
  Linux 6.18, the confirmatory C/W test and the repeats on an otherwise unused machine. Results in `results/r9` and `results/r10_r13.json`.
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
- `submission/`: the earlier manuscript on the real systems alone, which the combined paper replaces. Its tables and figures are reused.

## Reproduce

`experiments/run_r10_r13.sh` runs R10 to R13 (about three hours) and `python -m experiments.r10_analysis` evaluates them.
`paper/make_tables.py`, `make_figs.py` and `make_r9.py` rebuild the paper's own tables and Figure 3 from saved results.

`make setup redis-build kernel-build test` prepares everything. The experiments take more than a
day on our laptop: `make r1 r2 r3 k1 k2 k3`, then `make r5 r6`.

From the saved raw results, without rerunning anything:

- `submission/regenerate.sh` recomputes the analyses, checks them with independent code, and makes
  every table and figure and the number check.
- `submission/build.sh` does the same and builds the PDF and the submission package.

## Where the simulation part comes from

`simulation/` was imported from `anoneurx/drift-gating-reproducibility`, which stays public with its full history, earlier rounds and
Zenodo archive. The Redis replay client and the kernel build scripts also started there; each copied file says so.

## Licence

- Code: MIT (`LICENSE`).
- Results, documentation and manuscript text and figures: CC BY 4.0 (`LICENSE-CC-BY-4.0`).
- `experiments/redis/patches/*.diff` modify Redis 8.0.6 or Valkey 9.2.2 and stay under the licence of that
  project. `experiments/kernel/build/mglru-switch-fix.patch` is kernel code under GPL-2.0.
- `elsarticle.cls` and `elsarticle-num.bst` are Elsevier's, under the LaTeX Project Public License.

Run metadata records the git commit at the time of each run. The history was rewritten once before
publication to remove a local working file, so some recorded ids do not exist in this repository.
