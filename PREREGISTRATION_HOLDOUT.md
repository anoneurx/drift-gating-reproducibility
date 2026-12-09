# Pre-registration: HAP confirmation on a held-out production-trace corpus

Status: **registered before any held-out trace was downloaded or simulated.**
Registration record = the git commit that adds this file, pushed to the public repository
(https://github.com/anoneurx/drift-gating-reproducibility, branch `fix/audit-p0`). GitHub stores the push time.
Date: 2026-12-09. Authors may mirror this file to OSF; the git push is the binding record.

## 0. Why
HAP (P1-P7) was assembled after the 88-trace case study had been analysed, so the case-study results are
exploratory with respect to HAP. This study applies the fixed protocol, unchanged, to a new corpus that
none of the authors' analyses has touched, with hypotheses and decision rules stated here in advance.
Every outcome below is reported in the paper, whichever way it falls.

## 1. Corpus (selection rule; no trace content inspected before registration)
Source: public bucket `s3://cache-datasets/cache_dataset_oracleGeneral/` (libCacheSim / CMU PDL collection).
The full listing was snapshotted before selection: `configs/holdout/bucket_listing_2026-12-09.txt`
(6,187 objects; SHA-256 a0eadc1b7e0244878fb8b285b942cf4e6ccd94bb2d9357eb2fa737b47cf6aafc).

Datasets (strata) and quota k:
| stratum | listing prefix | eligible files | k |
|---|---|---|---|
| msr | 2007_msr/ | `*.oracleGeneral.zst` | 8 |
| cloudphysics | 2015_cloudphysics/ | `w*.oracleGeneral.bin.zst` | 8 |
| twitter | 2020_twitter/ | `cluster*.oracleGeneral.sample10.zst` | 8 |
| alibabaBlock | 2020_alibabaBlock/ | top-level `alibabaBlock_*.oracleGeneral.zst` only (no 1K/10K/100K/1M sub-folders) | 8 |
| tencentBlock | 2020_tencentBlock/ | top-level `tencentBlock_*.oracleGeneral.zst` only | 8 |
| metaStorage | 2022_metaStorage/ | all | all (5) |
| metaCDN | 2022_metaCDN/ | all | all (3) |
| wiki | 2019_wiki/ | all | all (3) |
| tencentPhoto | 2018_tencentPhoto/ | all | all (2) |

Excluded to keep the corpus disjoint from the 88-trace study and its large-trace runs: `msr_hm_0`,
cloudphysics `w08`, `w09`, `w10`, `w64`, twitter `cluster10`, the whole `2022_metaKV` stratum (the earlier
study used `202206_kv_traces_all`, which may overlap every metaKV file), and the earlier Alibaba/Tencent
`old/` traces (not in this bucket listing).

Order: within each stratum, eligible keys are sorted lexicographically and permuted with
`numpy.random.default_rng([20261209, s])`, s = stratum index in the table above (0-8). Files are taken in that
order until k are accepted. A file is accepted iff its decoded prefix has >= 1,000,000 requests and a
working-set size (distinct objects in the prefix) >= 10,000. Rejected files and reasons are logged.

Prefix: the first 5,000,000 requests (or the whole trace if shorter). Objects are mapped to dense uint32 IDs in
first-touch order; object size, operation type and timestamps are ignored (unit-size objects, as in the
88-trace study). Byte miss ratio is out of scope.

Expected size: up to 53 traces, 9 strata, 3 capacities -> up to 159 trace-capacity pairs.

## 2. Fixed settings (identical to the 88-trace study unless stated)
- Capacities: C = max(1, round(f * WSS)), f in {0.01, 0.05, 0.10}. Warm-up min(100,000, 0.1 N). W = 50,000.
- Simulator: `src/pathA_sim` at the registration commit. Policies as implemented.
- **Primary pool: modern6** = {LRU, 2Q, S3-FIFO, ARC, CAR, SIEVE} (all cross-checked against a second
  implementation). Sensitivity pool: controller6. all21 is not run.
- Controllers: the 17 controllers of protocol commit ab5841c (CUSUM, Page-Hinkley, ADWIN, Periodic, Random
  x {low, med, high}; OracleTrig; ContShadow), with modern6 candidates (`--modern6`). The 2 bandit and
  2 expert-weighted controllers are run and reported as post hoc. Baseline: static S3-FIFO on the same pair.
- Steps run: P1 (DP, beta in {0, 1}), P2 (live execution of the beta=0 and beta=1 DP schedules),
  P3 (one support-matched Zipf control per trace, alpha = 1.1, same length and WSS, seed
  stable_seed(20261201, trace)), P4 (decomposition), P5 (cluster inference), P6 (beam, B = 4, beta in {0, 1}).
  P7 is not run.

## 3. Inference
Unit of resampling: the trace (its 3 capacities are one cluster). 95% percentile bootstrap,
B = 10,000, `numpy.random.default_rng([20261210, k])`, k = hypothesis index below. Sensitivity: the same with
the 9 strata as clusters (flagged as unreliable because there are only 9 clusters). Pair-weighted means.
No other test is used for the confirmatory decisions.

## 4. Confirmatory hypotheses and decision rules (modern6, W = 50,000)
- **HC1 (P2: replay misstates live execution).** d = live miss ratio of the beta=0 DP schedule minus its
  independent-replay miss ratio. Supported iff the 95% CI of mean d excludes 0 (either sign; Proposition 1
  allows both). Also reported: pairs with d > 0, d < 0, d = 0.
- **HC2 (small achievable switching headroom).** g = beam (B=4, beta=0) gain over the per-pair best static
  policy. Supported iff the upper 95% CI bound of mean g < 0.02.
- **HC3 (no material controller gain; non-superiority).** For each of the 17 primary controllers,
  Delta = MR(controller) - MR(static S3-FIFO). Supported iff the lower 95% CI bound > -0.02 for all 17.
  Equivalence (both bounds within +/-0.02) is reported, not required.
- **HC4 (static choice dominates switching).** Decomposition of the beta=0 independent-replay gap over the
  global best static policy (pool-internal, chosen on this corpus): per-trace static component T and within-trace
  switching component S. Supported iff the 95% CI of mean (T - S) has lower bound > 0.
- **HC5 (P3 calibration).** Share of control pairs with P1 (beta=0) gain >= 0.02. Supported iff <= 5%.

## 5. Secondary analyses (pre-specified, reported regardless; not confirmatory)
- S1: all HC1-HC4 statistics in the controller6 pool.
- S2: beta = 1 versions of HC1 and HC2.
- S3 (HAP P5 applied to published adaptive-policy claims). Using libCacheSim's own implementations
  (commit 9fb64ef, `--ignore-obj-size`), eval-span miss ratios matched as in
  `reproduction/run_libcachesim_matched_val.py`, on all held-out pairs: LeCaR vs ARC, LeCaR vs LRU,
  Cacheus vs ARC, Cacheus vs LRU. For each comparison: (a) naive pair-level iid bootstrap CI,
  (b) trace-cluster CI as in Section 3. We report whether each CI excludes 0 and in which direction.
  Claims tested are the direction claims of the LeCaR (HotStorage 2018) and CACHEUS (FAST 2021) papers that
  these policies reduce miss ratio relative to ARC/LRU; magnitudes are not compared.
- S4: per-stratum descriptive tables.

## 6. Deviations
Any deviation (download failure, a crash, a changed setting) is logged in `results/holdout/DEVIATIONS.md` with a
reason, and reported in the paper. If a stratum cannot supply k accepted files, it contributes what it has.

## 7. Outputs
`results/holdout/manifest.csv`, `results/holdout/raw/*.csv`, `results/holdout/summary.json`,
scripts `reproduction/holdout/*.py`.
