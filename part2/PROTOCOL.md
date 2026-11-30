# Part 2 — Experimental Protocol (pre‑registration draft)

> Status: **design + harness** → **harness executed, results in `RESULTS.md`**.

> No result in this file is claimed before running; the outcome of the executed
> runs is recorded in [`RESULTS.md`](RESULTS.md).

## 0. Hypotheses

- **H1 (attainable gain, real workloads).** On a holdout corpus of real
  applications, the state‑carrying switching oracle attains `g_live` ≥ MUG on at
  least a meaningful fraction of (app, capacity) pairs. *MUG (minimum useful
  gain)* is pre‑registered at **0.02 absolute miss‑ratio** (primary; 0.01 as
  sensitivity), consistent with the current study.
- **H2 (controller captures a share, unseen apps).** A cost‑aware switching
  controller achieves a Holm‑corrected, MUG‑exceeding improvement over the best
  static baseline on **whole‑application test** families.
- **H3 (trigger necessity).** The drift trigger, at equal shadow‑evaluation
  budget, outperforms periodic, random, and fixed‑threshold triggers.
- **H4 (system impact).** The controller reduces minor faults / improves
  throughput or tail latency at similar memory, versus static S3‑FIFO and versus
  Linux MGLRU, in a real system prototype.

## 1. Novelty positioning (short)

Prior work proposes adaptive/learned policies (ARC/CAR, LeCaR, CACHEUS,
Hawkeye/LRB/3L/LPR, S3‑FIFO, SIEVE) or uses set‑dueling / expert weighting
(DIP/ACME). Shadow‑cache switching is known. **New here:** (i) an *exact
independent‑replay DP decomposition* that separates per‑trace selection from
within‑trace switching and is then executed **state‑carrying**, exposing the
gap between replay and reality; (ii) a *constructive counterexample* that
independent replay is not a universal bound; (iii) a rigorous, app‑clustered,
MUG‑based evaluation of whether *drift‑triggered switching* pays off against
strong static baselines, including real MGLRU. Do not claim a new policy; claim a
measurement + a bounded, reproducible decision framework.

## 2. Corpus (real workloads first)

- **Primary evidence = real applications** captured at 4 KiB page granularity via
  `tracer/capture_app_traces.py` (LD_PRELOAD on unmodified binaries) and the
  compiler‑instrumented VM tracer for library workloads.
- Target **≥ 10 independent applications** across sources, e.g.: `sqlite3`
  (OLTP scan / join‑agg / mixed R‑W), `git` (log/diff/grep), `python` ETL,
  `tar`/`gzip` on a tree, recursive `grep`, `cp -r` + `rm`, a C/C++ build
  (`make -jN`), `node`/`npm` install, `ffmpeg`/media transcode if available.
- **Generated/synthetic traces are controls only**, used to isolate a mechanism,
  never to establish the headline claim.
- Keep all binaries + SHA‑256 in a manifest; record kernel, libc, filesystem.

**Capacities.** Fractions `{0.01, 0.05, 0.10, 0.25, 0.50}` of WSS **plus** fixed
absolute capacities `{512, 4096, 16384, 65536}` pages to decouple capacity from
WSS. Windows `{5k, 10k, 25k, 50k}`; `W=100k` sensitivity only.

## 3. Attainable gain (reuse validated scripts)

Run, on the real corpus: (a) global best static across the pool, (b) per‑trace
best static, (c) per‑pair best static, (d) zero‑cost DP oracle, (e) **live
state‑carrying execution** of the DP schedule, (f) Belady MIN. Report the
headroom split as in the current paper. Commands:
```
python3 reproduction/pathA_study/run_study.py   --results-dir results/part2 --mode all
python3 reproduction/pathA_study/run_live_oracle.py --repeats 3
python3 reproduction/pathA_study/run_belady.py
```

## 4. Controller v2 (keep only components that help)

Components (each must beat "off" in an ablation or be dropped):
1. **Gradual‑change detector**: two‑sided CUSUM on the per‑window miss ratio with
   adaptive drift `d = max(d_min, c·σ̂)`; optional Page–Hinkley fallback.
2. **False‑alarm control**: alarm only when the CUSUM statistic exceeds
   `h = h(α_fa)` calibrated on train to a target false‑alarm rate; hysteresis and
   a minimum dwell before re‑arming.
3. **Cost‑aware switch rule**: switch only if the shadow LCB gain over the dwell
   exceeds the **measured** switch cost in miss‑equivalents,
   `c_sw ≈ migration_us · R / window_misses` (use `tests/bench_switchto.cpp` +
   `real_io_bench`). Reject switches whose break‑even horizon exceeds the
   expected dwell.
4. **Bounded monitoring**: cap shadow evals per 1k refs; sampled shadow caches.

Ablate: detector only, +cost rule, +hysteresis, full. Keep the minimal set that
holds the gain.

## 5. Trigger necessity (equal budget)

Compare, **at the same number of shadow evaluations per 1k refs**: CUSUM v2,
periodic, random, oracle‑boundary, and no‑switch static. If drift‑CUSUM does not
beat periodic/random at equal budget, the "drift" story is not supported.

## 6. Baselines (validated)

Static: LRU, FIFO, CLOCK, LFU‑A, MRU, 2Q, ARC, CAR, LIRS, CLOCK‑Pro, SIEVE,
S3‑FIFO, W‑TinyLFU, DIP set‑dueling, LeCaR, CACHEUS. Cross‑validate each against
independent reference implementations (`tests/external_validation/`); report any
policy that cannot be validated and drop it from primary claims.
**System baseline:** real Linux **MGLRU** (`/sys/kernel/mm/lru_gen/enabled`) in
the prototype harness (§8).

## 7. Detection evaluation (realistic)

- Place drift onsets at **arbitrary reference offsets**, not epoch‑aligned
  (`--phase-jitter U(0, epoch)`), across scenarios: abrupt, gradual, recurring,
  composite.
- Report per scenario: **precision, recall, detection delay** (median/mean, in
  references and windows), and **false alarms per 1000 references**.
- Use `scripts/detection_metrics.py` (matches alarms to drifts within a
  tolerance; unmatched alarms = false positives).

## 8. System impact (prototype)

- **Implemented**: `src/mem_policy_bench.cpp` (+ `scripts/run_system_impact.py`).
- The userspace prototype manages a resident set via `mmap` + `MADV_DONTNEED` over
  real page traces, supports **LRU** and **CLOCK** (second chance), and can
  alternate the policy (`--switch-every`). Backing mode `anon` (minor faults) and
  `file` (real file + page-cache eviction → major faults, up to ~4 ms page reads).
- Measure per run: **minor faults, major faults, throughput (ops/s), p50/p95/p99
  latency, CPU %/ns‑per‑ref, RSS/metadata bytes**, versus static S3‑FIFO, LRU, and
  MGLRU. ≥ 5 repetitions; report mean ± CI.
- **Executed (real corpus)**: results in `part2/RESULTS.md` §8 and
  `part2/results/system_impact.{csv,json}`. Userspace‑managed residency costs
  ~4.5 µs/ref CPU (mostly eviction syscalls); fault miss rate measured mean 0.573;
  fault latency p99 ≈ 4 µs / p99.9 ≈ 8.5 µs; real major‑fault page reads up to ~4 ms.
- **Not built**: switchable Linux kernel page‑cache policy (MGLRU is present in the
  running kernel, `/sys/kernel/mm/lru_gen/enabled = 0x0007`, but a patch is needed
  for switchability). The userspace prototype stands in for this and is reported
  as such.

## 9. Statistics (application as the unit)

- Independent unit = **application/source**, not (trace × capacity).
- **Cluster bootstrap** (resample families) for 95% CIs; **Holm** across methods;
  two‑sided Wilcoxon on family means; report rank‑biserial.
- **MUG test**: improvement counts only if the CI upper bound is below `−MUG`.
- Justify sample size: with `n` app clusters and within‑app SD `σ`, minimum
  detectable gain `δ ≈ z·σ/√n`; state `n` needed for `δ ≤ MUG`. Use
  `scripts/cluster_stats.py`.

## 10. Reproducibility & DOI

- One command per stage; frozen configs; seeds recorded; selection on train only.
- Zenodo/GitHub release → mint DOI; `CITATION.cff` + README updated with DOI.
- Publish: code, configs, parameter‑selection scripts, analysis scripts, raw CSVs,
  and the trace manifests (traces themselves per their licences; restricted FIU/PDL
  remain download‑only).

## 11. Decision rule (conclusions must match evidence)

Write the contribution as *"switching attains ≤ X on real workloads and a
cost‑aware controller captures Y% of it on unseen apps (Holm‑corrected, MUG)."*
If H1–H4 fail, report the null result honestly — that is still publishable and is
the current paper's strength.

**Execution status (updated after the real-workload runs).** With the real corpus
the decision rule was applied and the honest outcome recorded in
`part2/RESULTS.md`:
- H1 (attainable gain ≥ MUG) — *partially supported*: only **12.1 %** of real
  trace-capacity pairs reach the 0.02 MUG at the live oracle, and the switch-cost
  collapse at c = C leaves ~0.
- H2 (controller captures a share) — *not supported*: no controller, including the
  controller v2, cleared the MUG (holm‑corrected p ≈ 1.0 on the main cluster).
- H3 (trigger necessity) — *not supported at the pre‑registered bar*: drift triggers
  did not beat periodic/random by a Holm‑surviving margin at equal budget.
- H4 (system impact) — *supported qualitatively*: managed residency is real, with
  measurable faults/latency/CPU/RSS and a cross‑validated fault rate.
