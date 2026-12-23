# Pre-specification: HAP audit of two published adaptive (expert-switching) policies

Written and pushed **before** any of the runs below. Status: pre-specified (public git commit), not
registered with an external registry. Author: HAP project. Date: 2026-12-11.

## Systems and the exact published claims

Both systems switch online between built-in expert policies; both have public implementations in
libCacheSim (commit 9fb64ef), which we use unchanged.

**LeCaR** (Vietri et al., HotStorage '18), experts LRU and LFU.
- C-L1 (abstract, p. 1): "LeCaR outperforms ARC by as much as 18x in hit rate across the 8 production
  storage I/O workloads from FIU when caches are set to 0.1% of workload size and up to 30.5% when
  caches are at 1% of workload size."
- C-L2 (p. 1): "the LeCaR framework outperforms ARC using only two fundamental eviction policies, LRU
  and LFU, by more than 18x when the cache size is small relative to the size of the working set."
- C-L3 (p. 5): "When cache sizes are low (≤ 0.5%), LeCaR outperforms all the other competitors."

**CACHEUS** (Rodriguez et al., FAST '21), experts SR-LRU and CR-LFU.
- C-C1 (p. 2): "CACHEUS using SR-LRU and CR-LFU as experts is the most consistently performing
  algorithm with 87% of the workload-cache combinations being the best or indistinguishable from the
  best performing algorithm".

## What already exists and has been seen (not blind)

- Held-out corpus (53 traces; results/holdout/raw/libcachesim_policies*.csv): libCacheSim LRU, ARC,
  LeCaR, CACHEUS, S3-FIFO, SIEVE, W-TinyLFU at 1%, 5%, 10% WSS. LeCaR/CACHEUS vs LRU/ARC was already
  reported (LeCaR and CACHEUS reliably better than LRU, reliably worse than ARC).
- A sanity check on libCacheSim's bundled `data/cloudPhysicsIO.vscsi` sample (C = 1000) confirmed that
  our build copy (`$HOME/.cache/lcs_experts`, identical source plus two registry lines exposing the
  existing `SR_LRU_init` and `CR_LFU_init` as `sr_lru`, `cr_lfu`) gives identical miss ratios to the
  original binary for all ten shared policies. No audit trace was run.

## What is new (never run)

- **Primary corpus: UMass SPC** (22 traces in traces_independent/, manifest results/independent/manifest.csv,
  pre-specified in PREREG_INDEPENDENT_SOURCE.md). None of the policies below has ever been run on it
  with libCacheSim. Blind to these outcomes.
- **Secondary corpus: held-out** (53 traces): the LFU, SR-LRU and CR-LFU expert runs, every policy at
  0.1% WSS, and S3-FIFO/SIEVE/W-TinyLFU at 0.1% are new; the other cells exist (above). Not blind.

## Settings

- libCacheSim policies: `lru, lfu, arc, lecar, cacheus, sr_lru, cr_lfu, s3fifo, sieve, wtinyLFU`;
  unit object size (`--ignore-obj-size=true`).
- Capacities f ∈ {0.001, 0.01, 0.05, 0.10} × WSS, C = max(1, round(f·WSS)).
- Evaluation span matched to pathA_sim: N_warm = min(100,000, ⌊0.1N⌋), span = complete 50,000-reference
  windows after warm-up; miss ratio = (misses on first N_warm+span − misses on first N_warm) / span.
- Inference: 95% percentile bootstrap, B = 10,000. Naive = resample pairs; HAP = resample traces
  (trace cluster); UMass file-level (5 clusters) descriptive only; held-out 9-stratum sensitivity.
- Margins δ ∈ {0.02, 0.005}. Differences are miss ratios, system minus comparator (negative favors system).

## Hypotheses and decision rules (both systems S ∈ {LeCaR, CACHEUS}, both corpora; UMass primary)

- **PA1 (naive, the paper's own baseline).** LeCaR − ARC at f ∈ {0.001, 0.01}; CACHEUS − ARC and
  CACHEUS − LeCaR over all four f. *Supported* if the pair-level CI upper bound < 0.
- **PA2 (HAP P4/P5: adaptive headroom over the system's own experts).** S − per-pair best static expert
  (LeCaR: min(LRU, LFU); CACHEUS: min(SR-LRU, CR-LFU)), and S − global best expert (the single expert
  with the lowest corpus mean). Trace-cluster CI. *Material adaptive gain* if the CI upper bound < −δ;
  *no material gain* if the CI lower bound > −δ.
- **PA3 (HAP: best static policy of the evaluation).** S − G, where G is the global best static policy
  among {LRU, LFU, ARC, S3-FIFO, SIEVE, W-TinyLFU} (lowest corpus mean over all four f). Trace-cluster CI.
  *S reliably worse* if the CI lower bound > 0; *non-superior* at δ if the lower bound > −δ.
- **PA4 (small-cache claims C-L1–C-L3).** At f = 0.001 and f = 0.01 separately: LeCaR − ARC and
  LeCaR − min over {LRU, LFU, ARC, S3-FIFO, SIEVE, W-TinyLFU, CACHEUS} (per pair), naive and trace-cluster CIs.
- **PA5 (C-C1, descriptive).** Share of pairs on which CACHEUS is within 0.005 miss ratio of the best of
  {LRU, LFU, ARC, LeCaR, S3-FIFO, SIEVE, W-TinyLFU, CACHEUS}; reported next to the published 87%.
- **Reversal** (per system and corpus): PA1 supported and PA3 "S reliably worse".

## Reporting

All outcomes are reported whatever their direction, including any hypothesis that is not met; any
deviation is logged in results/published_adaptive/DEVIATIONS.md. Outputs: results/published_adaptive/,
scripts in reproduction/published_adaptive/. These results test the published rules on block, CDN and
key-value traces with libCacheSim's implementations; they do not test the original papers' own setups.
