# Pre-specification: HAP on an independent trace source (UMass SPC traces)

Written and pushed before any trace below was downloaded (2026-12-11). Purpose: confirm the held-out
findings (PREREGISTRATION_HOLDOUT.md, HC1–HC5) and the C1 WAKMan result
(PREREG_C1_PUBLISHED_SWITCHING.md) on traces that do **not** come from the CMU PDL cacheDatasets /
libCacheSim collection. This is pre-specified, not externally registered, and not blind to the
expected directions (they are known from the held-out study).

## 1. Source and independence

UMass Trace Repository, Storage category (https://traces.cs.umass.edu/docs/traces/storage/), CC BY 4.0,
no registration: the Storage Performance Council (SPC) traces contributed by HP and IBM:

- OLTP application I/O at two financial institutions: `Financial1.spc.bz2`, `Financial2.spc.bz2`
- Search-engine I/O: `WebSearch1.spc.bz2`, `WebSearch2.spc.bz2`, `WebSearch3.spc.bz2`

Independence check: the CMU collection snapshot used for the held-out study
(`configs/holdout/bucket_listing_2026-12-09.txt`, 6,187 objects) contains only the sources
2007_msr, 2015_cloudphysics, 2018_tencentPhoto, 2019_wiki, 2020_alibabaBlock, 2020_tencentBlock,
2020_twitter, 2022_metaCDN, 2022_metaKV and 2022_metaStorage; it contains no SPC, UMass, Financial or
WebSearch trace. The case-study FIU/PDL traces also come from the CMU collection. None of the five
SPC files has been used in this project.

## 2. Conversion and selection rule (fixed before download)

- SPC record: `ASU, LBA (512-byte sectors), size (bytes), opcode, timestamp`. Each record is one
  reference to the 4 KiB page containing its first byte: `page = floor(LBA * 512 / 4096)`, keyed by
  `(ASU, page)` within a file. Reads and writes are both kept (as for the CMU block traces); request
  size is recorded but objects are unit-size. IDs are dense, in first-touch order, per trace.
- **Trace unit = one ASU (application storage unit) of one file.** Records are split by ASU in file
  order; the first 5,000,000 references of each ASU are used.
- **Inclusion:** every ASU with at least 600,000 references (at least 10 complete windows after
  warm-up) and a working set of at least 2,000 pages. If fewer than 10 ASUs qualify, the reference
  threshold falls to 300,000 (one step only), and this is logged.
- Families: Financial (Financial1, Financial2) and WebSearch (WebSearch1–3). Strata = the five files.

## 3. Settings (identical to the held-out study unless stated)

Capacities 1%, 5%, 10% of WSS; warm-up min(100,000, 0.1N); W = 50,000; beam width 4; beta in {0, 1}
(beta = 0 primary); support-matched Zipf control (alpha 1.1, seed `_stable_seed(20261201, trace)`).
Simulator `src/pathA_sim` (unchanged) via the `reproduction/holdout/run_holdout.py` job functions;
WAKMan rule via `reproduction/c1_published_switching/wak_audit` (unchanged).

- **Primary pool for P1/P2/P4/P6: `modern5`** = {LRU, 2Q, S3-FIFO, ARC, SIEVE} (modern6 without CAR,
  whose implementation disagrees with libCacheSim). `modern6` is a sensitivity.
- Controllers (IC3): the 17 pre-specified controllers with `modern6` candidates, as in HC3 (the
  simulator's controllers support only that candidate set); a limitation, stated in advance.
- Inference: trace-cluster (ASU) percentile bootstrap, B = 10,000, seeds `[20261211, k]`;
  sensitivity: file-cluster (5 clusters, below P5's 20–30, so descriptive only).

## 4. Hypotheses and decision rules (delta = 0.02)

- **IC1 (P2):** mean (live − replay) of the beta = 0 replay schedule, modern5: 95% CI excludes 0
  (expected positive). Report counts worse/better/tied.
- **IC2 (P6):** beam gain over the per-pair best static policy, modern5, beta = 0: upper CI bound < 0.02.
- **IC3 (P5):** all 17 controllers non-superior to static S3-FIFO: lower CI bound of
  (controller − S3-FIFO) > −0.02 for each (no multiplicity adjustment needed for non-superiority).
- **IC4 (P4):** modern5 decomposition: CI of (per-trace static − within-trace switching) > 0.
- **IC5 (P3):** at most 5% of support-matched control pairs reach a P1 gain of 0.02.
- **IW (published switching rule):** WAKMan rule (cold shadows, as pre-specified for C1) vs static
  S3-FIFO: no material gain, i.e. lower CI bound of (WAKMan − S3-FIFO) > −0.02 (IWb, decision rule);
  secondary IWa: CI entirely above 0 (WAKMan reliably worse). Also report WAKMan − LRU.

Secondary (descriptive): modern6 versions of IC1/IC2; beam objective vs replay objective
(state-aware miss ratio minus replay oracle objective, with CI); results at 0.01 and 0.005.

## 5. Deviations

Any change after this commit (conversion fix, failed run, threshold fallback) is logged in
`results/independent/DEVIATIONS.md` and every affected run is repeated.
