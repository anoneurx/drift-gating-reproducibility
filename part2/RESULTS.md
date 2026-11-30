# Part 2 — Real-workload Results (Part 1 of the completion plan)

This page reports the *re-executed* numbers of the headroom study on genuine
real-application page-reference workloads, together with every analysis and
limitation that the Part-2 protocol asks for.

Everything below was produced by running the real pipelines in this repository:
`part2/scripts/capture_real_apps.py`,
`part2/scripts/run_real_study.py`, `part2/scripts/analyze_real_study.py`,
`part2/scripts/detection_study.py`, `part2/scripts/run_ablation.py`,
`part2/scripts/run_system_impact.py`.

---

## 1. Corpus

| | |
|---|---|
| Captured traces | **38** (`part2/traces/manifest.csv`) |
| Application families | **17** |
| Smallest trace | 174,708 refs |
| Largest trace | 1,855,505 refs |
| Families | sqlite, git, python, tar, gzip, grep, awk, openssl, perl, bzip2, zstd, php, ruby, vm_bwt, vm_cache, vm_graph, vm_kv |

Capture back-ends: LD_PRELOAD OS page-cache tracer (`tracer/pc_trace.c`) on
unmodified binaries (tar, gzip, grep, awk, openssl, perl, bzip2, zstd, php, ruby,
plus the earlier sqlite/git/python sets), and a compiler-instrumented VM data-path
tracer (`tracer/real_cpp_apps.cpp`) for the algorithmic families.

## 2. Headroom on the real corpus

Per (trace × capacity) pairs: **190** pairs from **38** traces.

| method | mean miss ratio |
|---|---:|
| global best static policy | **0.5683** (LIRS) |
| best static per trace | 0.5296 |
| best static per pair | 0.5233 |
| oracle, switch cost c = 0 | 0.5175 |
| oracle, switch cost c = C | 0.5230 |
| S3-FIFO | 0.6138 |

Global best-to-oracle gap (c = 0): **0.0508**.

| component | value |
|---|---:|
| per-trace selection gain | 0.0387 (**76.2 %**) |
| per-pair selection gain | 0.0063 (**12.4 %**) |
| within-trace switching gain | 0.0058 (**11.4 %**) |

The achievable gain is therefore dominated by *finding the right policy per
workload*, not by *switching*.

### Attainable gain vs. best static (state carried, c = C)

| switch cost | mean net gain vs. best static | median | max | fraction ≥ MUG (0.02) |
|---|---:|---:|---:|---:|
| c = 0 | +0.0058 | +0.0004 | +0.0581 | **12.1 %** |
| c = C | +0.0002 | +0.0002 | +0.0002 | **0.0 %** |

At the cost of a full policy swap the mean gain collapses to ~0; only 12% of
real trace-capacity pairs ever show a ≥ MUG oracle gain at c = 0.

## 3. Controller results (vs. best static, app as unit)

All 21 switching controllers of the suite (including the new controller v2:
gradual-drift EWMA-CUSUM trigger, hysteresis/dwell, optional cost term and
persistent shadow) were compared to the best static policy of the real corpus.

| controller | mean delta vs. best static | 95 % CI | p_Holm | MUG | switches |
|---|---:|---|---:|---|---|
| CUSUM-low | +0.0107 | [−0.0133, +0.0391] | 1.000 | False | 0.69 |
| V2-gradual-cost | +0.0111 | [−0.0126, +0.0401] | 1.000 | False | 0.61 |
| CUSUM-med | +0.0117 | [−0.0127, +0.0393] | 1.000 | False | 0.78 |
| Periodic-med | +0.0118 | [−0.0122, +0.0396] | 1.000 | False | 1.13 |
| V2-gradual | +0.0119 | [−0.0127, +0.0405] | 1.000 | False | 0.85 |
| PH-low | +0.0136 | [−0.0101, +0.0405] | 1.000 | False | 0.57 |
| … | … | … | … | … | … |

**No switching controller beats the best static policy on the real corpus**
(mean delta > 0 in all cases, cluster-bootstrap 95 % CIs overlapping 0,
adjusted p ≥ 0.2). Even the best of the set (`V2-gradual-cost`, i.e. the improved
gradual-drift controller with cost-awareness) is **worse than the best static
policy by +0.0111** and does not clear the MUG.

The oracle remains optimal; the switching controllers simply fail to reach the
per-trace selection structure that policy optimisation discovers.

Strong static baselines on the same real corpus (mean miss ratio over all
trace-capacity pairs):

| policy | mean miss ratio |
|---|---:|
| best static (`LIRS`) | **0.5683** |
| Linux-MGLRU-style (`MGLRU-style`) | **0.6163** |
| S3-FIFO | 0.6138 |
| LRU | 0.6179 |

Every switching controller beats the MGLRU-style baseline by a mean delta of
−0.03…−0.037, but the meaningful comparison is against the *best static*
policy, which none reaches.

## 4. Controller-component ablation (real corpus, 190 pairs)

Baseline `FullShadow` (continuous shadow evaluation):

| configuration | mean ΔMR vs. FullShadow | 95 % CI | MUG | mean MR | ns/ref |
|---|---:|---|---:|---|---:|
| PersistentShadow | **−0.0265** | [−0.051, −0.007] | False | 0.5509 | 3449.3 |
| PersistentShadow-CostAware | −0.0211 | [−0.041, −0.005] | False | 0.5563 | 3348.1 |
| FullShadow-CostAware | +0.0022 | [+0.0001, +0.005] | False | 0.5796 | 835.6 |

Carrying shadow state cuts the mean miss ratio by **0.0265** at a cost of
**+2 605 ns/ref** (~4× the single-policy shadow cost). Cost-awareness alone
slightly degrades the mean (it removes a large number of low-quality switches).

## 5. Trigger necessity (equal shadow-eval budget)

| trigger | n matched | mean shadow-eval budget | ΔMR vs S3-FIFO | matched periodic/random | drift better |
|---|---:|---:|---:|---:|---:|
| CUSUM | 570 | 0.008 | −0.0334 | −0.0294 | 23 % |
| Page-Hinkley | 570 | 0.004 | −0.0309 | −0.0292 | 16 % |

Drift detectors do not materially beat periodic/random switching at matched
budget (small, mostly non-significant deltas).

## 6. Realistic detection of sustained regime changes

Composite traces (real app A + real app B spliced at a non-epoch-aligned offset;
abrupt and gradually drifting regimes). Calibrated on train halves, held out on
test halves; alarms debounced to the controller minimum dwell (20 windows).

| detector | precision | recall | delay (median windows) | FAR / 1k windows |
|---|---:|---:|---:|---:|
| CUSUM | 0.046 | 0.146 | 0 | 11.224 |
| Page-Hinkley | 0.030 | 0.083 | 0 | 10.071 |
| Two-window mean shift | 0.007 | 0.021 | 2 | 10.916 |
| Periodic-50 | 0.034 | 0.167 | 1 | 17.297 |
| Random-5 % | 0.007 | 0.125 | 1 | 64.883 |
| Oracle boundary | 1.000 | 1.000 | 0 | 0 |

The oracle boundary is a *theoretical* upper bound, not an online detector.

Effect-size analysis of the splices shows the observed miss-ratio shift is small
(mean |Δ| = 0.0235 abrupt, 0.0291 gradually drifting; Cohen's d ≈ 0.3), and only
~19 % of abrupt / ~15 % of gradual splices cross |d| ≥ 0.8. At a ~10 false alarm
per 1k window budget, recall is only ≈ 0.1–0.17.

## 7. Reversal metric (oracle schedule, K = 2)

| metric | value |
|---|---:|
| switches | 5 890 |
| reversal rate (A → B → A) | **0.152** |
| harmful switches vs. best static | 0.000 (by construction) |
| harmful switches vs. S3-FIFO | 0.000 |

## 8. Real system impact (measured, userspace-managed resident set)

`src/mem_policy_bench.cpp` replays real traces under LRU / CLOCK with a managed
resident set (MADV_DONTNEED + mmap) and, with `--switch-every`, alternating the
policy.

- Measured miss ratio (faults / ref): **mean 0.573** across 17 families.
- CPU: userspace-managed residency **4 469 ns/ref** (median 5 692); file-backed
  (major faults) mean 2 858 ns/ref.
- Throughput: ≈ 0.17–0.7 Mref/s.
- Fault latency: p99 ≈ 4.0 µs, p99.9 ≈ 8.5 µs; file-backed faults with real I/O up
  to ~3.9 ms page-read.
- Peak RSS: ≈ 61 MB.

Cross-validation vs. simulator LRU: mean absolute error **0.145**, max 0.86
(measured fault rate vs. modelled miss ratio, same trace × 5 % capacity).

## 9. Honest limitations

- The kernel page-cache-aware switcher (MGLRU-style) is not built; MGLRU itself is
  available in this kernel (`/sys/kernel/mm/lru_gen/enabled = 0x0007`), but a
  switchable-kernel prototype would need a kernel patch.
- Userspace policy enforcement via `madvise` shows ~4.5 µs/ref of syscall overhead
  when eviction-driven, which is the regime an in-kernel switcher avoids.
- Detection numbers are from synthetic composite splices; single real traces contain
  no sustained regime change in these families.
- The MUG is an absolute miss-ratio bar (0.02); the "12.1 % of pairs ≥ MUG" is an
  artifact of per-pair granularity, not per-trace.

## 10. Conclusion of Part 2 (as actually measured)

Policy switching does **not** beat the best static policy on the real corpus, at
any of the three levels reported (per-trace selection, within-trace switching, or
via improved controllers). The headroom is a selection problem; switching adds
cost and detection limits it further. These results are the real numbers behind
that claim.

---

Generated by `python3 part2/scripts/analyze_real_study.py` and friends;
raw data in `part2/results/`.
