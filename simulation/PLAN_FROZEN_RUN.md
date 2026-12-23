# Plan: frozen clean rerun for the combined paper (F1)

Written 2026-12-22, before the first run of this block. Not committed to git, at the author's
request. Instead, the runner writes `results/frozen/RUN_METADATA.json` before the first job:
SHA-256 of this file, of every source and script used, the git HEAD and the working-tree status.
Every result of this block is reported, whatever it shows.

## Purpose

Supervisor review, point 6: one frozen pipeline, without failing components, so that every
simulation number in the combined paper comes from a single run. This block only reruns existing
analyses under a fixed configuration. It is not a new confirmatory study (that is the registered
new-source study, planned separately) and its outcomes are partly known from earlier runs.

## What is fixed

- Simulator: `src/pathA_sim.cpp` as in the working tree at the start of the run (hash recorded),
  built fresh into `.work/frozen/`, `--s3fifo lcs` (libCacheSim-conformant S3-FIFO), migration
  access counts start at 0 (the 2026-12-12 count fix, now the default).
- **Primary pool: `modern5`** = LRU, 2Q, S3-FIFO, ARC, SIEVE. All five match libCacheSim in the
  third-party cross-check.
- **Dropped components** (reason fixed before this run: they fail or are absent from the
  libCacheSim cross-check, independent of any outcome):
  - CAR (disagrees with libCacheSim), so `modern6` is not run;
  - LFU-A and MRU, so `controller6` is not run;
  - the `all21` pool and its seven failing policies.
  Static policy tables still record every policy the simulator runs; analyses use `modern5` only.
- Corpora: held-out (53 traces), UMass SPC independent (22 units), web + Azure independent2
  (33 traces); the same manifests, prefixes and capacities 1%, 5%, 10% of WSS as before.
- Window W = 50,000; same warm-up, beam width 4 (P2, P6) at β = 0 and 1, P3 support-matched Zipf
  controls with the same seeds (`_stable_seed(20261201, trace)`), beam 1, β = 0.
- Controllers: the 17 pre-specified controllers, with `modern5` candidates.
- WAKMan rule audit (C1), its broadening (two-policy pool and `modern5`, W = 10k/50k/250k), and
  the ghost-transfer check (C3) with the `modern5` pool.
- No result of an earlier run is reused: every pair is recomputed.

## Analyses (same rules as before, on `modern5`, δ = 0.02)

- HC1: CI of mean (live − replay) excludes 0. Also reported: number of pairs with
  |live − replay| ≥ δ (known from earlier runs; descriptive, not confirmatory).
- HC2: upper CI bound of state-aware (P6) gain over the per-pair best static policy < δ.
- HC3: all 17 controllers non-superior to static S3-FIFO at margin δ.
- HC4: per-trace static choice exceeds within-trace switching.
- HC5: at most 5% of P3 control pairs reach δ.
- Trace-cluster bootstrap, B = 10,000; stratum clusters as sensitivity.
- Margin sensitivity at δ = 0.005 and 0.01, reported in the main text of the combined paper.
- Per-source replay error for every corpus.

## Deviations

Logged in `results/frozen/DEVIATIONS.md` with date and reason (power cuts, failed jobs). A failed
pair is rerun once with the same inputs; if it fails again it is reported as missing.
