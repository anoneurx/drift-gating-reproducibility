# Pre-specification C1: HAP audit of a published policy-switching system (WAKMan)

Status: pre-specified in a public commit on branch `q1-revision-tpds` before any C1 code was written
or any C1 simulation was run. It is not blind to the held-out corpus, which earlier analyses have
already used (PREREGISTRATION_HOLDOUT.md, PREREG_ADDENDUM_REALSYSTEM.md). Date: 2026-12-10.

## 1. System chosen and why

Candidates were checked in the order fixed by the task list:

1. **WAKMan** (Morisetty, Lokegaonkar, Varghese, Harris, "WAKMan: Workload Aware KVCache Manager",
   arXiv:2610.36355v1, 26 Oct 2026). **Chosen.** No public code was found: the paper's artifact
   section lists only vLLM, Gemma and AIPerf, and its workloads are synthetic and not released.
   Section 2 specifies the switching rule completely, and the rule is exactly the
   replay-based estimate that HAP audits. We therefore **reimplement the rule** (Section 3).
2. Merlin (OSDI '26). Not chosen: it is not a discrete policy switcher. The paper argues against
   switching between base algorithms and decouples them, and we found no code link in the paper.
3. "Beyond Static Policies" (arXiv:2605.05471). Not chosen: it studies CPU prefetcher/replacement
   combinations in ChampSim and reports oracle selection with no switching mechanism or switching
   cost, so there is no switching rule to reproduce.

Published claim under test: WAKMan "improves hit rate over LRU by 5 percentage points on average,
with the lowest mean and worst-case optimality gap of all policies", that is, lower regret than both
static LRU and static S3-FIFO. The original setting is vLLM KV-block caching on 20 synthetic mixes.
We test whether the **rule** transfers to the held-out block/CDN/KV traces under HAP. We do not
test the original system in its own setting, and a negative result here does not refute the paper.

## 2. Corpus and settings (as in the held-out study)

- Traces: the 53 held-out traces of `results/holdout/manifest.csv` (first 5M requests, unit size),
  capacities f in {0.01, 0.05, 0.10} x WSS, giving 159 pairs. C = max(1, round(f * WSS)).
- Warm-up N_warm = min(100,000, floor(0.1 N)); window/interval W = 50,000 references (primary).
- Policies: our simulator's LRU and S3-FIFO (`src/pathA_sim.cpp`). LRU matches libCacheSim on
  18/18 configurations and S3-FIFO on 13/18 (differences diagnosed in Supplement S18).

## 3. WAKMan rule as reimplemented (primary)

- Pool {LRU, S3-FIFO}. The live cache starts with LRU at reference 0 (the paper seeds with LRU).
- Decision points are d_j = N_warm + j*W for j = 0..T-1, one before each evaluation window.
- **Estimator (primary, "cold shadows")**: at d_j, replay the preceding min(W, d_j) references, in
  order, through a fresh empty shadow LRU and a fresh empty shadow S3-FIFO of capacity C. The hit
  rate is hits / references replayed. Use S3-FIFO for window j if hit_S3FIFO > hit_LRU, otherwise
  LRU (the paper's rule, ties to LRU). The paper's T is 15 minutes of wall time; we use W
  references because the traces are replayed as request sequences. The paper sets shadow capacity
  to the average free-block-queue size; we use C, the capacity the policy manages.
- **Live execution**: one cache of capacity C. At a policy change the resident pages, ordered by
  last access, and their access counts move to the new policy through the same `load()` path as
  HAP P2 and the online controllers. Ghost entries are discarded, which matches the paper's
  "when the server switches from S3FIFO to LRU, the ghost queue entries are discarded". No switch
  cost is charged; the miss ratio is computed over the evaluation span only.

## 4. Quantities per pair

- MR_WAK: live miss ratio of the WAKMan schedule.
- MR_LRU, MR_S3: static miss ratios over the same span.
- MR_best = min(MR_LRU, MR_S3): per-pair best static.
- R_WAK: independent-replay value of the WAKMan schedule, i.e. sum over t of m_{t, sigma_t}
  divided by (T W), where m_{t,p} are the per-window misses of the full, continuously warm
  replay of policy p (the P1 model).
- P1 gain: zero-cost independent-replay DP oracle over {LRU, S3-FIFO} relative to MR_best.
- P6 gain: state-aware beam (B = 4, beta = 0) over {LRU, S3-FIFO} relative to MR_best, with the
  no-switch fallback as in Table 1.

## 5. Hypotheses and decision rules

All CIs are 95% trace-cluster percentile bootstrap (B = 10,000; 53 clusters; seed derived from
20261211), with the 9-stratum clustering and the naive pair-level interval as sensitivities.
The decision uses the trace-cluster interval.

- **WK1 (published claim vs LRU, P5).** Delta_LRU = MR_WAK - MR_LRU. The claim is supported if the
  CI upper bound < 0.
- **WK2 (published claim vs best static, P5).** Let G be the global best static of {LRU, S3-FIFO}
  by pair-weighted mean MR on the 159 pairs, and Delta_G = MR_WAK - MR_G.
  (a) WAKMan beats the best static policy if the CI upper bound < 0.
  (b) WAKMan has no material gain over the best static policy if the CI lower bound > -delta,
  decided at delta = 0.02 (primary) and delta = 0.005 (secondary).
  We also report mean regret (MR - MR_best) of WAKMan, LRU and S3-FIFO, with the CI of regret
  differences. The paper's claim "lowest mean regret" is supported only if both
  regret(WAK) - regret(LRU) and regret(WAK) - regret(S3) have CI upper bounds < 0.
- **WK3 (P2 live audit).** d = MR_WAK - R_WAK. Replay misstates the live value of WAKMan's own
  schedule if the CI excludes 0. We report pairs with d > 0, d < 0 and d = 0.
- **WK4 (P6 achievable headroom).** Achievable switching headroom in the {LRU, S3-FIFO} pool is
  not material if the CI upper bound of the P6 gain < delta (0.02 primary, 0.005 secondary). We
  report, descriptively, the share of the mean P6 gain that WAKMan realises,
  (MR_best - MR_WAK) / P6 gain, and the number of pairs where WAKMan is worse than MR_best.

Expected directions, stated in advance: S3-FIFO beats LRU on the held-out corpus in
libCacheSim (Table 8), so we expect WK1 to be supported and WK2(a) not to be. We have no
directional expectation for WK3 or WK4 in this two-policy pool.

## 6. Secondary analyses (exploratory)

- E1 "Warm shadows": the estimator uses the per-window hits of continuously warm, full-trace
  shadow caches, i.e. it follows the previous window's independent-replay winner.
- E2 Interval sensitivity: W in {10,000, 250,000} for the primary rule (warm-up unchanged).
- E3 Pair-level versus trace-cluster versus stratum-cluster intervals for WK1 and WK2.

## 7. Outputs and deviations

- Code: `reproduction/c1_published_switching/`. Results: `results/c1_published_switching/`
  (`pairs.csv`, `summary.json`). Every number reported in the paper comes from `summary.json`.
- Any deviation from this file, including implementation corrections, is logged with its date in
  `results/c1_published_switching/DEVIATIONS.md`. Affected runs are repeated.
