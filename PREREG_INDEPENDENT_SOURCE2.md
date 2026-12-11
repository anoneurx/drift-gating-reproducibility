# Pre-specification: HAP on a second, larger independent trace source (web + cloud object storage)

Written and pushed before any trace below was downloaded (2026-12-11). Purpose: a larger, multi-domain
confirmation of the held-out findings (PREREGISTRATION_HOLDOUT.md, HC1–HC5), the C1 WAKMan result
(PREREG_C1_PUBLISHED_SWITCHING.md) and the UMass study (PREREG_INDEPENDENT_SOURCE.md), on traces from
neither the CMU PDL cacheDatasets / libCacheSim collection nor the UMass repository, plus an audit of two
published adaptive policies (PA1–PA4). Pre-specified, not externally registered, and not blind to the
expected directions (known from the held-out and UMass studies).

## 1. Sources and independence

Domain W (web servers) — Internet Traffic Archive (https://ita.ee.lbl.gov/), no registration; the
logs state "You have permission to use and redistribute these access logs freely":
- 1998 FIFA World Cup web site logs (`traces/WorldCup/wc_dayN_k.gz`, 249 files, binary 20-byte records).
- NASA Kennedy Space Center (`NASA_access_log_Jul95.gz`, `NASA_access_log_Aug95.gz`), ClarkNet
  (`clarknet_access_log_Aug28.gz`, `clarknet_access_log_Sep4.gz`), University of Saskatchewan
  (`usask_access_log.gz`), University of Calgary (`calgary_access_log.gz`): ASCII Common Log Format.

Domain O (cloud object storage) — Azure Functions Blob Access Trace 2020 (Microsoft
AzurePublicDataset, CC BY 4.0, no registration):
`azurefunctions_dataset2020_azurefunctions-accesses-2020.csv.bz2` (Romero et al., SoCC 2021).

Independence: the CMU collection snapshot used for the held-out study
(`configs/holdout/bucket_listing_2026-12-09.txt`, 6,187 objects) contains only 2007_msr,
2015_cloudphysics, 2018_tencentPhoto, 2019_wiki, 2020_alibabaBlock, 2020_tencentBlock, 2020_twitter,
2022_metaCDN, 2022_metaKV and 2022_metaStorage; no object matches azure, worldcup, wc_day, nasa,
clarknet, usask or calgary. The UMass study used only the five SPC storage files. None of these files
has been used in this project. SNIA IOTTA was considered and not used (its download pages sit behind a
bot-protection challenge); Wikimedia's public caching data is the 2019 set already in the CMU collection.

## 2. Conversion and selection rule (fixed before download)

All traces are converted to dense uint32 IDs in first-touch order (unit-size objects; sizes recorded
where available). **Prefix: the first 1,000,000 references of each trace unit** (18 complete windows
after warm-up; chosen for compute, five times the effective UMass length).

- WorldCup: one trace unit = one file. Key = the record's `ObjectID`; all records kept. Selection:
  `random.Random(20261212).sample(sorted(all 249 file names), 40)`; download those 40; keep, in sample
  order, the first 24 files with at least 1,000,000 records. If fewer than 24 qualify, keep all that do.
- Other ITA web logs: one trace unit = one file. Key = the request path (second token of the quoted
  request, including any query string); lines without a parseable request are dropped and counted.
  Include every file with at least 1,000,000 parsed requests.
- Azure: one trace unit = one application (`AnonAppName`); records sorted stably by `Timestamp`;
  key = `AnonBlobName`; reads and writes kept. Include every application with at least 1,000,000
  accesses and a working set of at least 2,000 blobs. If fewer than 8 qualify, the threshold falls to
  300,000 accesses (one step only; then the prefix is the whole unit up to 1,000,000), logged. If more
  than 24 qualify, keep `random.Random(20261212).sample(sorted(qualifying), 24)`.
- Every unit also needs a working set of at least 2,000 objects (all sources).

Strata (sensitivity): source (WorldCup, NASA, ClarkNet, Saskatchewan, Calgary, Azure) and domain
(W, O; two clusters, descriptive only).

## 3. Settings (identical to the UMass study unless stated)

Capacities 1%, 5%, 10% of WSS; warm-up min(100,000, 0.1N); W = 50,000; beam width 4; beta in {0, 1}
(beta = 0 primary); support-matched Zipf control (alpha 1.1, seed `_stable_seed(20261201, trace)`).
Simulator `src/pathA_sim` (unchanged) via the `reproduction/holdout/run_holdout.py` job functions;
WAKMan rule via `reproduction/c1_published_switching/wak_audit` (unchanged).
Primary pool `modern5` = {LRU, 2Q, S3-FIFO, ARC, SIEVE}; `modern6` sensitivity. Controllers (KC3) use
`modern6` candidates, as in HC3/IC3 (a stated limitation).
Inference: trace-cluster percentile bootstrap, B = 10,000, seeds `[20261212, k]`; source-stratum and
domain-stratum cluster intervals as descriptive sensitivities.

## 4. Hypotheses and decision rules (delta = 0.02)

- **KC1 (P2):** mean (live − replay) of the beta = 0 replay schedule, modern5: 95% CI excludes 0.
- **KC2 (P6):** beam gain over the per-pair best static policy, modern5, beta = 0: upper CI bound < 0.02.
- **KC3 (P5):** all 17 controllers non-superior to static S3-FIFO: lower CI bound of
  (controller − S3-FIFO) > −0.02 for each.
- **KC4 (P4):** modern5 decomposition: CI of (per-trace static − within-trace switching) > 0.
- **KC5 (P3):** at most 5% of support-matched control pairs reach a P1 gain of 0.02.
- **KW (published switching rule):** WAKMan rule (cold shadows) vs static S3-FIFO: lower CI bound of
  (WAKMan − S3-FIFO) > −0.02 (decision rule); secondary: CI entirely above 0. Also WAKMan − LRU and
  warm shadows (descriptive).

Published adaptive policies (libCacheSim commit 9fb64ef, `--ignore-obj-size`, evaluation-span miss
ratio matched to pathA_sim as in `reproduction/holdout/run_published_claims.py`; traces written in
`oracleGeneralBin` from the converted IDs). LeCaR adapts between LRU and LFU; CACHEUS between SR-LRU and
CR-LFU. Static comparators: libCacheSim {LRU, LFU, ARC, S3-FIFO, SIEVE, W-TinyLFU}.
- **PA1 (naive, paper baseline):** LeCaR − LRU and CACHEUS − LRU, pair-level bootstrap CI (as a naive
  evaluation would report); the published claim "beats LRU" is supported if the CI lies below 0.
- **PA2 (expert pool):** LeCaR − min(LRU, LFU) per pair, trace-cluster CI. LeCaR "beats its experts"
  is supported if the CI lies below 0 and reversed if it lies above 0.
- **PA3 (global best static):** LeCaR and CACHEUS minus the global best static comparator (lowest mean
  miss ratio over all pairs), trace-cluster CI; reversed if the CI lies above 0.
- **PA4 (small caches, LeCaR's headline setting):** on the 1%-WSS pairs, LeCaR − ARC, trace-cluster CI;
  the claim "beats ARC at small caches" is supported if below 0 and reversed if above 0.
A **reversal** is recorded when PA1 supports the claim and PA2/PA3/PA4 lies above 0.

Secondary (descriptive): modern6 versions of KC1/KC2; beam minus replay with CI; results by domain;
results at margins 0.01 and 0.005.

## 5. Deviations

Any change after this commit is logged in `results/independent2/DEVIATIONS.md`, and every affected
run is repeated.
