# Pre-specification: second confirmatory study on unused production traces

Status: **written and pushed before any trace of this corpus was downloaded.** Record: the commit that adds this
file, pushed to branch `dev` of the public repository (GitHub stores the push time). It is not registered with an
external registry. Date: 2026-12-13.

## 0. Why, and what was known
The first held-out study (PREREGISTRATION_HOLDOUT.md) pre-specified a test of the *mean* replay error. Its headline,
the share of pairs whose error reaches 0.02, was added after its results were seen. After that study we also replaced
our S3-FIFO by a libCacheSim-conformant version and corrected the access counts handed over at a switch. Its final
numbers are therefore not blind. This study tests the same claims on new traces with the final code, the CAR-free
pool and the share rule, all fixed here in advance.

Known beforehand (final first study, modern5): 21/159 pairs at or above 0.02; by stratum MSR 5/24, CloudPhysics 12/24,
Twitter 0/24, Alibaba 2/24, Tencent 2/24; mean error +0.0073. The directions below are predictions from that study.
The new traces come from the same public collection, so this is a replication on new traces, not a test on an
independent population. Every outcome is reported, whichever way it falls.

## 1. Corpus
Listing `configs/holdout/bucket_listing_2026-12-09.txt` and eligibility rules of the first study, restricted to the
five strata that still contain unused traces (the Meta, Wikipedia and Tencent Photo strata were used completely).
Excluded: every key drawn in the first study and that study's own exclusion list. Quotas: MSR all 5 remaining;
CloudPhysics, Twitter, Alibaba block and Tencent block **12 each** (equal, not weighted towards strata with known
errors); at most 53 traces and 159 pairs. Order: lexicographic keys permuted with
`numpy.random.default_rng([20261213, s])`, s = 0..4. Prefix (first 5,000,000 requests), ID mapping and acceptance
(>= 1,000,000 requests, >= 10,000 distinct objects) as before. Script: `reproduction/confirm2/fetch2.py`.

## 2. Fixed settings
Capacities 1%, 5%, 10% of WSS; warm-up min(100,000, 0.1 N); W = 50,000; delta = 0.02; beta = 0 (beta = 1 secondary).
**Primary pool modern5** = {LRU, 2Q, S3-FIFO, ARC, SIEVE}; all five match libCacheSim. modern6 (adds CAR) is secondary.
S3-FIFO with `--s3fifo lcs`; access counts start at 0. Simulator source SHA-256:
`b4f39751e2a5e681d5e470f014c4d725437c63010948e77f66a06ba7352fe89c` (`src/pathA_sim.cpp`). P6 beam width 4. P3: one support-matched Zipf control per trace, alpha 1.1,
seed stable_seed(20261213, trace). Controllers: the 17 of protocol commit ab5841c with modern5 candidates.
WAKMan rule: `reproduction/c1_published_switching/wak_audit.cpp`, pool {LRU, S3-FIFO}, cold shadows.
Scripts: `reproduction/confirm2/run_confirm2.py`, `analyze_confirm2.py` (pushed with this file).

## 3. Inference
Cluster = trace. 95% percentile bootstrap, 10,000 resamples, seeds as in the script. Stratum-cluster intervals are a
sensitivity (5 clusters only, unreliable).

## 4. Hypotheses and decision rules
**CC1 is the single primary hypothesis.** CC2-CC7 are secondary and reported individually, without adjustment.
- **CC1 (replay error is material on a non-trivial share of pairs).** Share of pairs with |live - replay| >= 0.02,
  where live executes the beta = 0 replay schedule. Met iff the lower 95% bound of the share exceeds **5%**, the share
  of false signals that HAP's P3 rule tolerates.
- **CC2 (direction).** Mean of live - replay. Met iff the 95% CI lies above 0.
- **CC3 (small achievable gain).** Mean P6 gain over the per-pair best static policy. Met iff the upper bound < 0.02.
- **CC4 (controllers).** Met iff all 17 controllers are non-superior to static S3-FIFO at 0.02 (lower bound > -0.02).
- **CC5 (static choice over switching, P4).** Met iff the 95% CI of mean(T - S) lies above 0.
- **CC6 (P3 calibration).** Met iff at most 5% of control pairs reach a replay gain of 0.02.
- **CC7 (WAKMan reversal).** Met iff WAKMan is better than LRU (CI of the difference below 0) and worse than static
  S3-FIFO (CI above 0).

## 5. Secondary and descriptive
CC1 by stratum, stratum-equal-weighted, at 0.01 and 0.005, and in modern6; live minus best static; beam minus replay;
beta = 1; pairs where replay shows a gain >= 0.02 that live execution does not deliver.
Pooled descriptive figures over both studies may be reported but decide nothing.

## 6. Deviations
Logged in `results/confirm2/DEVIATIONS.md` with the reason and reported. A crashed run is repeated with the same
settings. If a stratum cannot supply its quota it contributes what it has. No trace is removed after simulation.
