# Pre-registration addendum: real-system (Redis), object-size, and second published-claim studies

Written and pushed 2026-12-10, before any outcome of the analyses below was computed. The held-out corpus
(53 traces, `results/holdout/manifest.csv`) has already been used for the confirmatory study registered in
`PREREGISTRATION_HOLDOUT.md`, so these analyses are **pre-specified but not blind to the corpus**. The paper
labels them that way.

**Seen before writing this file (engineering pilot only).** One trace (`msr__msr_prxy_1`) at caps 0.01 and
0.05 was used to test the Redis client and the capacity calibration. The pilot saw one static `allkeys-lru`
run (window miss counts) and calibration DBSIZE values. No switching or live run was made. This trace stays
in the study.

## A. Real-system study: HAP P1/P2/P3 on redis-server

**System.** redis-server 8.0.6 (Debian build, jemalloc). The server is fresh for every run: unix socket, no
persistence, `--maxmemory-policy` set at start, all other parameters at defaults (`maxmemory-samples 5`,
`lfu-log-factor 10`, `lfu-decay-time 1`, `hz 10`).

**Client.** `reproduction/redis_study/redis_replay.cpp`.
- Each request is `SET <8-hex-char id> 1 NX GET`: a nil reply is a miss (the key is inserted) and a bulk
  reply is a hit (the key is touched).
- Requests are pipelined in batches of 1000 and paced at 100,000 requests/s.
- At each window boundary where the scheduled policy changes, the client sends
  `CONFIG SET maxmemory-policy`.

**Capacity.** `maxmemory` is calibrated per pair (`calibrate_live`): static `allkeys-lru` replays of the
trace's warm-up plus 2 windows are iterated until DBSIZE is within 1% (or 5 keys) of C. Here
C = round(f x WSS) with f in {0.01, 0.05, 0.10}, as in the held-out study. Achieved DBSIZE per window is
recorded and reported.

**Pool and windows.** The pool is P = {allkeys-lru, allkeys-lfu, allkeys-random}. The window is W = 50,000.
Warm-up is min(100,000, n/10), as in `src/pathA_sim.cpp`. Pairs are all 53 traces x 3 capacities.

**Runs per pair.**
- Every policy in P runs static, twice, on independent fresh servers (repeats A and B).
- The beta=0 replay-oracle schedule from repeat A, s*(w) = argmin_p m_{p,A}(w) (ties broken in the order of
  P), then runs once live.

**Quantities per pair** (miss ratios over the evaluation span N):
- R_A = sum_w min_p m_{p,A}(w) / N is the replay oracle value.
- R_B = sum_w m_{s*(w),B}(w) / N is the same schedule's replay value on the independent repeat.
- L is the live miss ratio of s*.
- S_A = min_p MR_{p,A}, with argmin p^.
- S_B = MR_{p^,B} is the best static policy (chosen on A), evaluated on B.

**Inference.** Means over pairs use a trace-cluster bootstrap with B = 10,000 and
rng = numpy default_rng([20261210, 7, k]), with k the hypothesis number. The 9 strata are a sensitivity
clustering. delta = 0.02.

**Hypotheses.**
- **RS1 (P2, naive).** L - R_A differs from 0 (95% CI excludes 0). Direction is reported.
- **RS2 (P2, net of selection on noise).** L - R_B differs from 0 (95% CI excludes 0).
- **RS3 (achievable gain).** S_B - L, live switching gain over the best static policy, has an upper 95% CI
  bound < delta.
- **RS4 (P3, real-system noise floor).** For the pool {allkeys-lru repeat A, allkeys-lru repeat B} (the same
  policy twice), the replay-oracle "gain" min(MR_A, MR_B) - sum_w min(m_A(w), m_B(w)) / N reaches delta on at
  most 5% of pairs. The noise gain distribution is reported next to the oracle gain G = S_A - R_A.

**Descriptive (no decision rule).**
- Achieved DBSIZE / C.
- Redis `allkeys-lru` vs simulator LRU miss ratio, per pair.
- **Overhead microbenchmark.** For the median-WSS trace of each stratum at f = 0.05, unpaced:
  - throughput of static `allkeys-lru` vs a schedule that alternates lru/lfu every window, 3 repeats each;
  - latency of 1,000 unpipelined `CONFIG SET maxmemory-policy` calls on the loaded cache (median and p99).

## B. Object-size study (byte miss ratio)

**Data.** The same 53 objects and the same first 5,000,000 records, re-streamed keeping the object-size
field. Each object's size is fixed at its size on first appearance. Objects larger than the cache are never
admitted, and each request for one counts as a miss.

**Simulator.** A new size-aware simulator, `src/bytesim.cpp`.
- Pool size5 = {LRU, CLOCK, 2Q, S3-FIFO, SIEVE}. Byte-capacity versions follow the libCacheSim designs:
  - S3-FIFO: small FIFO of 10% of bytes, ghost of main-queue object count, main FIFO with reinsertion if
    freq > 0.
  - 2Q: A1in of 25% of bytes, A1out ghost of 50% of main object count, Am LRU.
  - CLOCK and SIEVE: one reference bit.
- ARC and CAR are left out because their byte generalisations are not standard.
- Capacity is f x byte-WSS, with f in {0.01, 0.05, 0.10}.
- W = 50,000 requests, with the same warm-up rule.

**Switching semantics** (live execution and beam branches). The new policy starts empty. The old policy's
resident objects are inserted in order of last access (oldest first), with each object's access count since
warm-up start carried as its frequency. Insertion stops when the new policy is full. Per-window misses are
counted from the first request of the window.

**Metrics.** Byte miss ratio is primary; object miss ratio is secondary.

**Hypotheses.** The same bootstrap is used, with rng [20261210, 8, k].
- **BH1 (P2).** Live minus replay (beta=0 replay-oracle schedule) byte miss ratio has a 95% CI that excludes
  0. Direction is reported.
- **BH2 (P6).** The beam (width 4, beta=0) gain over the per-pair best static policy (byte MR) has an upper
  95% CI bound < delta.
- **Descriptive.** The share of pairs where the best static policy by byte MR differs from the best by
  object MR; and BH1/BH2 on object MR.

## C. Second published-claim audit (HAP P5 on modern static-policy claims)

The audit uses libCacheSim commit 9fb64ef and the same matched-span procedure and trace conversion as S3
(`reproduction/holdout/run_published_claims.py`), with `--ignore-obj-size` on all 159 pairs. It adds the
policies `s3fifo`, `sieve` and `wtinyLFU`; LRU and ARC are reused from S3.

**Comparisons.** S3-FIFO - ARC, S3-FIFO - LRU, S3-FIFO - wTinyLFU, SIEVE - ARC, SIEVE - LRU. For each, the
audit reports a naive pair-level iid CI, a trace-cluster CI and a stratum-cluster CI
(rng [20261210, 9, k, j]). A claim "X has lower miss ratio than Y" is called supported if the trace-cluster
upper bound is < 0. A secondary version without `--ignore-obj-size` runs on the size-carrying traces from B.

## Reporting

Every hypothesis above is reported, whatever the outcome. Any deviation goes to `results/holdout/DEVIATIONS.md`.
