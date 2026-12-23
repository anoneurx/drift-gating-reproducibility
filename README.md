# Auditing Policy-Switching Headroom in Cache Replacement: A Reproducible Evaluation Protocol
### Artifact for the *Cluster Computing* (Springer) submission (manuscript: `submission/Cluster_Computing_Springer/CC_manuscript.pdf`; Online Resource 1: `submission/Cluster_Computing_Springer/ESM_1.pdf`)

> **Continued elsewhere.** The combined paper on policy switching in Redis, Valkey, Linux and simulation, with a copy of the simulator, plans and results it uses, is in [anoneurx/runtime-policy-switching](https://github.com/anoneurx/runtime-policy-switching). This repository keeps the full history and archive of the simulation study.

> **Repository name.** The name `drift-gating-reproducibility` is historical: the project began as a study of drift-gated policy switching. The paper it accompanies is *Auditing Policy-Switching Headroom in Cache Replacement: A Reproducible Evaluation Protocol*, and the URL is kept so that archived links (Software Heritage) stay valid.

## 1. Summary

The paper contributes the **Headroom Audit Protocol (HAP)**, a seven-step method (P1-P7) for deciding whether switching between
cache-replacement policies beats the best static policy: an independent-replay DP oracle (P1), a live state-carrying audit (P2),
noise-floor controls (P3), a headroom decomposition (P4), family-cluster inference with non-superiority/equivalence margins (P5),
a state-aware beam search that returns achievable schedules (P6), and an optional prefix selector (P7). Three propositions show
that independent replay bounds state-carrying execution in neither direction and that the beam value is an achievable lower bound.

HAP is validated on (i) an 88-trace case study (exploratory), (ii) three pre-stated planted controls with known ground truth, and
(iii) a **pre-specified confirmation on 53 held-out production traces** (`PREREGISTRATION_HOLDOUT.md`, fixed by public git
push before any held-out trace was downloaded).

## 2. Key Results

> **Corrections (2026-12-12/13).** Two changes were made after the pre-specified runs, and every affected run was repeated: the S3-FIFO implementation now makes libCacheSim's choices, and the access counts handed over at a switch (P2, P6, WAKMan audit) now start at 0 instead of 1. Current results: `results/lcs_primary/`. Results as first run: `results/holdout/`, `results/independent{,2}/`, `results/c1_*`, `results/c3_ghost_migration/`, `results/count1_superseded/`; intermediate: `results/lcs_primary_count1/`. Before/after table: Supplement, "Two Changes After the Pre-Specified Runs".

| # | Finding | Source |
|---|---------|--------|
| 1 | Held-out confirmation (pre-specified HC1-HC5) on 53 traces / 159 pairs: live execution of the replay schedule misses its replay value by at least 0.02 on **24 of 159 pairs** (15%, 95% CI 9-23%, up to 0.087; post-hoc count, 29 as first run, 49 with the conformant S3-FIFO only); the mean error is small (+0.0085 [0.0057, 0.0115]). All 5 rules met; beam gain 0.0030; 17/17 controllers non-superior to S3-FIFO. Secondary S1 (controller6): HC1-HC3 hold, HC4 does not (CI includes 0) | `results/lcs_primary/holdout/summary.json`, `results/material_pairs/summary_lcs.json` |
| 1a | Two independent sources (pre-specified): UMass SPC 6/6 rules, web logs + Azure Functions 5/6; 0 of 165 pairs reach a 0.02 replay error | `results/lcs_primary/independent{,2}/summary.json` |
| 1b | Redis 8.0.6 real-system check (pre-specified addendum, not blind to corpus): RS1-RS4 all supported on 159 pairs (live-minus-replay +0.0045 [0.0027, 0.0065]; live switching worse than best static, -0.0028 [-0.0047, -0.0012]; same-policy noise gain never reaches 0.02); CONFIG SET costs ~ a PING | `results/redis_study/summary.json`, `overhead_summary.json` |
| 1c | Object-size check (byte capacity, 5 policies): BH1, BH2 supported (live-minus-replay +0.0049 byte MR; beam gain 0.0021 [0.0002, 0.0045]); best static differs between byte and object MR on 20.8% of pairs | `results/bytesim/summary.json` |
| 1d | P5 on S3-FIFO/SIEVE claims (libCacheSim, unit size and with sizes): S3-FIFO < LRU and < W-TinyLFU in all settings; SIEVE vs ARC reverses with object sizes; on byte MR the naive interval accepts SIEVE < ARC but the trace-cluster interval does not | `results/holdout/published_claims2.json`, `published_claims2_sized.json` |
| 2 | Planted control v2 (pre-stated): sensitivity PV1 passed 18/18, specificity PV3 passed; independent replay missed achievable gain of 0.11-0.15 that only the state-aware search (P6) found | `results/planted_control_v2/summary.json` |
| 2b | Planted control v3 (exact optimum as ground truth): all five criteria passed; replay reported false headroom on 18/18 traces and the live audit rejected all 18 | `results/planted_control_v3/summary.json` |
| 3 | Planted control v1 (pre-stated): primary criterion failed (6/24); reported as-is | `results/planted_control/planted_summary.json` |
| 4 | 88-trace case study: state-aware achievable gain over best static 0.0034 (controller6), 0.0034 (modern6), 0.0031 (modern5) at zero switch cost; the mean replay error is not significant in these pools and reaches 0.02 on 2-3 of 264 pairs | `results/reproduced_statistics/state_aware_summary.csv`, `case_study_numbers.json` |
| 5 | 17 pre-specified controllers: none improves on static S3-FIFO by 0.02 or more (95% family-cluster non-superiority); equivalence not shown in controller6 | `results/reproduced_statistics/tost_controllers_vs_s3fifo.csv` |
| 6 | Third-party check (libCacheSim, matched span): LRU, FIFO, CLOCK, ARC, SIEVE, 2Q, MRU 18/18; S3-FIFO 13/18 (original version, case study) and 18/18 (version used for the held-out and independent studies); CAR 2/18 | `results/raw/libcachesim_matched_validation.csv` |

All numbers in the manuscript map to files in `claims_to_sources.csv`; `python3 check_paper_numbers.py` and `make verify` check them.

### HAP audit tool (one command)

`tools/hap_audit.py` runs HAP steps P1-P6 and prints one line per step of the paper's Table 1: the value, its 95%
cluster-bootstrap interval, the step's validity condition, and the decision the rule licenses. It calls the
simulator `src/pathA_sim` (run `make build` first) and reimplements no policy.

```bash
# Audit a trace (raw little-endian uint32 IDs, e.g. traces_holdout/*.bin)
python3 tools/hap_audit.py --trace traces_holdout/msr__msr_proj_0.bin --pool modern6 \
    --capacities 0.01,0.05,0.10 --window 50000 --delta 0.02 --out results/my_audit
#   options: --families map.csv (columns trace,family; cluster = family), --max-refs N,
#            --skip-controllers (no P5), --skip-p3 (no Zipf control)

# Audit existing per-pair results without simulating (reproduces HC1-HC5 of the held-out study)
python3 tools/hap_audit.py --pairs-dir results/lcs_primary/holdout/pairs --pool modern6

make hap-demo   # 1M-reference prefix of one held-out trace (about 1 min), then the stored held-out pairs
make hap-test   # checks that the tool reproduces results/lcs_primary/holdout/summary.json (HC1-HC5)
```

With fewer than 20 clusters (for example a single trace) the tool still reports every step, but it marks the
intervals as not reliable and makes no CI-based decision for a single cluster.

## 3. Requirements

| Item | Minimum | Tested on |
|------|---------|-----------|
| Compiler | g++ 14, C++17 | g++ 16.2.0 |
| OS | Linux | Ubuntu 24.04 |
| Python | 3.11 | 3.14.7 |
| numpy | 1.24 | 2.4.6 |
| scipy | 1.10 | 1.17.1 |
| pandas | 1.5 | 2.3.3 |
| matplotlib | 3.6 | 3.10.9 |
| python-docx | 0.8 | 1.2.0 |
| pdflatex | TeX Live 2022 | TeX Live 2024 |
| RAM | 4 GB | 32 GB |
| Disk | 2 GB (without traces) | — |
| CPU | x86-64 | Intel/AMD, 8+ cores recommended |

**Expected runtime:** ~4–8 hours for the 88-trace study on 8 cores; the held-out study (`make holdout`) needs ~15-20 CPU-hours, ~1.5 GB of downloads, and up to ~10 GB RAM per libCacheSim run. The real-system/object-size studies (`make redis-study bytesim claims2`; needs `redis-server` 8.x) take ~4 h for Redis (paced replay, 5 workers) plus ~2.5 h on 8 cores for the rest, and re-download sized trace prefixes (~1 GB).

---

## 4. Quick Start (< 5 minutes)

```bash
# 1. Clone
# Run commands from the extracted artifact root.

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Build the simulator
make build
# → creates src/pathA_sim and src/real_io_bench

# 4. Smoke-test on one trace (the FIU homes trace, already in results/raw/)
./src/pathA_sim \
    --trace reproduction/public_split/fiu_homes_test.bin \
    --label fiu_homes_test --family fiu_homes --source fiu_public \
    --cap-frac 0.01 --C 2455 --np 2455 --window 50000 \
    --out-prefix /tmp/smoke_test --mode oracle

# 5. Unit tests
make test
```

> **Note:** The FIU trace must be downloaded first; see Section 7.

---

## 5. Full Reproduction

```bash
make all
```

This runs, in order:

1. `oracle` — hindsight DP oracle (all traces × caps × W × costs)
2. `controllers` — 17 online controllers
3. `ablation` — shadow-budget variants
4. `reviewer` — fine cost/window sweep + 25/50% WSS
5. `tables` — regenerate all LaTeX tables
6. `figures` — regenerate all figures
7. `pdf` — build the paper PDF

**Outputs:**

| Path | Contents |
|------|----------|
| `results/raw/*.csv` | Raw simulation data (22 CSV files) |
| `drift_gating_latex_source/table_*.tex` | LaTeX tables |
| `drift_gating_latex_source/figs/*.pdf` | Figures |
| `drift_gating_latex_source/main.pdf` | Canonical compiled manuscript |
| `drift_gating_latex_source/main.docx` | Word copy of the canonical manuscript |
| `artifact_anonymous/drift_gating_latex_source/main.pdf` | Anonymized manuscript for double-blind submission (`make anon`) |
| `artifact_anonymous/drift_gating_latex_source/main.docx` | Word copy of the anonymized manuscript (`make anon`) |

Run `make documents` to rebuild the canonical manuscript and supplement PDFs, the named Word copy, and the blind-review PDF/DOCX package. The anonymous package is generated locally in the ignored `artifact_anonymous/` directory; review it before uploading to a journal portal.

The IEEE TPDS submission layout is built with `make pdf-tpds` (it runs `make_tpds.py`, which generates `main_tpds_template.tex` from the ACM template, then `build.py`; requires `IEEEtran.cls`). The ACM layout is built separately with `make pdf-acmart` (or `python3 build.py --acmart` from `drift_gating_latex_source/`). This requires `acmart.cls`; on Debian/Ubuntu install `texlive-publishers`, or place the class in your user `texmf` tree. It writes `main_acmart.tex` and `main_acmart.pdf` and leaves the article build unchanged.

Verify that regenerated tables match stored baselines:

```bash
make verify   # prints PASS/FAIL for each key metric
```

### Part 2 — real-workload / strengthened-study pipeline

The strengthened study (real corpora + controller v2 + detection + system impact)
lives in [`part2/`](part2/):

```bash
cd part2
make full            # capture_real_apps -> run_real_study -> analyze -> ablation -> system bench
make selftest        # 4/4 analyser self-tests
make run_ablation   # controller-component ablation
make run_system     # userspace mmap policy system bench
```

Real-corpus results: [`part2/RESULTS.md`](part2/RESULTS.md) and
[`part2/results/`](part2/results/) (oracle/policy/controllers/windows/ablation/
detection/reversal/system-impact CSVs).

---

## 6. Paper → Script → Output Mapping

| Paper Item | Generating Script | Output File |
|------------|-------------------|-------------|
| Table I (trace sources) | `reproduction/pathA_study/generate_paper_assets.py` | `drift_gating_latex_source/table_sources.tex` |
| Table II (hyperparameters) | — (manual / `configs/study.yaml`) | `configs/study.yaml` |
| Table III (H1 oracle ceiling) | `generate_paper_assets.py` | `drift_gating_latex_source/table_h1.tex` |
| Phase 6 trace-only drift results | `reproduction/pathA_study/analyze_independent_drift.py` | `results/raw/independent_drift.csv`, `results/reproduced_statistics/independent_drift_summary.json`, `drift_gating_latex_source/phase6_results.tex`, `drift_gating_latex_source/figs/fig_drift_gain.pdf` |
| Table IV (family breakdown) | `generate_paper_assets.py` | `drift_gating_latex_source/table_all_families.tex` |
| Table V (cost sweep) | `generate_paper_assets.py` | `drift_gating_latex_source/table_cost_sweep.tex` |
| Table VI (fine sweep grid) | `generate_paper_assets.py` | `drift_gating_latex_source/table_finesweep.tex` |
| H2 controllers (`table_h2.tex`) | `generate_paper_assets.py` | `drift_gating_latex_source/table_h2.tex` |
| Controller diagnostics (`table_ctrl_diag.tex`) | `generate_paper_assets.py` | `drift_gating_latex_source/table_ctrl_diag.tex` |
| Table IX (shadow ablation) | `generate_paper_assets.py` | `drift_gating_latex_source/table_ablation.tex` |
| Table X (pread benchmark) | `reproduction/pathA_study/run_reviewer_fixes.py` | `results/raw/real_io_bench.csv` |
| Table XI (H3 feature weights) | `generate_paper_assets.py` | `drift_gating_latex_source/table_feat_weights.tex` |
| Fig. 1 (oracle ceiling) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_oracle_ceiling.pdf` |
| Fig. 2 (cost sweep) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_cost_sweep.pdf` |
| Fig. 3 (controllers vs S3-FIFO) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_controllers_vs_s3fifo.pdf` |
| Fig. 4 (shadow ranking accuracy) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_shadow_ranking.pdf` |
| Fig. 5 (shadow ablation) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_shadow_ablation.pdf` |
| Fig. 6 (LOFO ROC curve) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_lofo_roc.pdf` |
| Fig. 7 (window timeline) | `generate_paper_assets.py` | `drift_gating_latex_source/figs/fig_window_timeline.pdf` |
| Table S1 (all families) | `generate_paper_assets.py` | `supplement/table_all_families.tex` |
| Table S2 (feature weights) | `generate_paper_assets.py` | `supplement/table_feat_weights.tex` |

---

## 7. Traces

### In-repository (no download needed)

| Family | Count | Location | License |
|--------|-------|----------|---------|
| Instrumented kernels (`bfs`, `dfs`, `sqlite`, `redis`, …) | 60 | `traces_real/` | MIT (this repo) |
| Real-app traces (`git_repo`, `npm_install`, …) | 10 | `reproduction/app_traces/bins/` | MIT (this repo) |

### Must be downloaded separately

| Family | Source | URL | Redistribution |
|--------|--------|-----|----------------|
| FIU WebSearch (homes, mail, webserver, webvm) | Koller & Rangaswami 2010 | `https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/` | Non-commercial research only |
| PDL traces | CMU PDL | `https://ftp.pdl.cmu.edu/pub/datasets/` | Non-commercial research only |

**Download and convert FIU traces:**

```bash
bash scripts/download_traces.sh   # follows prompts for restricted traces
# or manually:
wget https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/fiu.tar.gz
tar xf fiu.tar.gz -C /tmp/fiu
python3 reproduction/split_public_traces.py   # converts to uint32 binary format
```

**Verify checksums:**

```bash
bash scripts/download_traces.sh --check
# or:
sha256sum -c traces/SHA256SUMS
```

### Trace format

Binary little-endian `uint32` page IDs, one per 4 bytes. No header. The simulator reads with `fread`.

---

## 8. Configuration

All hyperparameters are in [`configs/study.yaml`](configs/study.yaml):

```yaml
windows:    [10000, 25000, 50000, 100000]
cap_fracs:  [0.01, 0.05, 0.10]           # main study; reviewer adds 0.25, 0.50
cost_fracs: [0.0, 0.10, 0.25, 0.50, 1.0] # fine sweep adds 0.02,0.05,0.15,0.20
threshold:  0.02                           # 2% net gain threshold (H1)
warmup_frac: 0.10                          # 10% of trace discarded as warmup
```

---

## 9. Seeds and Determinism

| Component | Seed | Location | Notes |
|-----------|------|----------|-------|
| `LRBStyle` RNG | `4242` (`RNG`) | `src/pathA_sim.cpp` line 992 | Hardcoded; not a CLI flag yet |
| `SwitchingController` RNG | `99` (`trigRng`) | `src/pathA_sim.cpp` line 1270 | Used by `Random-*` triggers |
| Cluster bootstrap (Python) | `42` | `generate_paper_assets.py` line 148 | `np.random.default_rng(42)` |
| DP oracle | deterministic | — | Viterbi DP has no randomness |

The DP oracle and all static-policy miss ratios are fully deterministic. Controller results use seed 4242; re-running the simulator binary with identical arguments produces identical CSV output.

The controller RNG seeds are hardcoded as documented above; a `--seed` CLI flag is not yet implemented.

**Note:** `libCacheSim` was unavailable in the test environment; the Python references are independent implementations.

---

## 10. Known Limitations and Q1 Evidence Status

As disclosed in the paper:

1. **Independent-replay model** — each policy runs with its own warm cache. A real switch would incur additional cold-start misses/state transfer effects. The DP is optimal in independent replay but is not a universal bound on arbitrary finite-cache state-carrying executions. Live state-carrying execution (`results/raw/live_oracle.csv`) raises mean miss ratio from 0.5062 (independent) to 0.5120 at c=0 (higher on 151/264 pairs). Belady MIN achieves 0.4211 mean MR across 264 primary pairs, a gap of 0.0868 vs. per-pair best static (0.5078); fewer misses on 235/264 pairs (29 ties).

2. **Trace corpus** — 68% instrumented kernels average ~0.3M refs; only 28 traces (84 trace–capacity pairs at 3 capacities) lie outside the instrumented programs (real_app: 10, FIU: 12, PDL: 6). FIU/PDL traces treat `oid` as unit-size, ignoring `_sz`; LD_PRELOAD tracer omits post-map page faults. No object-size or byte miss ratio results are evaluated.

3. **External cross-validation** — Only 7 of 21 policies are cross-checked against our own independent Python references (not libCacheSim or original author code): LRU, FIFO, ARC, SIEVE, 2Q, CAR bit-for-bit; S3-FIFO within 0.00–0.52 pp (worst +463 misses on bfs_s101 at C=11, 0.17 pp). The remaining 14 policies (including the 4 "-style" approximations) are unvalidated externally and remain in the 21-policy pool.

4. **Controller pool** — the 17 primary controllers choose from a **6-policy pool** (LRU, LFU-A, 2Q, MRU, S3-FIFO, ARC) that **excludes CAR and SIEVE**. Only ContShadow-21 includes all 21 policies (and degrades to +0.0216).

5. **Switching cost** — migration/end-to-end switchTo() microbenchmarks and real-IO syscall benchmark are reported; live oracle shows +1,213 extra misses per switched window (global mean across the 264 primary pairs at c=0; FIU-homes alone gives 1,213 extra-total / 1,163 after-switch). Migration latency medians: 9.22μs (C=64), 23.68μs (C=512), 241.82μs (C=4096), 648.90μs (C=16,384).

6. **Statistical interpretation** — Holm p=1.000 for 17 controllers does NOT establish equivalence; it means none shows a statistically reliable improvement at this sample size. PersistentShadow's p_raw=0.055 gives p_fam_Holm=0.218 across 4 ablations (1.000 when corrected across all 21 tests).

7. **Pre-registration** — windows/thresholds were not externally preregistered; W=100k sensitivity is now verified under strict-capacity S3-FIFO and consistent with the primary analysis (see `results/raw/oracle_summary_w100000.csv`).

**Other 10 pool policies** — no third-party/author-code validation; four ``-style'' approximations (3L-style, LPR-style, LRB-style, MGLRU-style) are excluded from primary validation claims as implementation approximations.

**Kernel-level MGLRU switcher status** — an experimental, opt-in Linux 6.6.1 patch is retained in `reproduction/phase8_kernel/lru_gen_switch.patch`; no compiled kernel image is distributed. The prototype has not been validated for boot or benchmarking and is not part of the paper's results. Rebuild steps and limitations are documented in `REPRODUCIBILITY.md`.

Run the cross-validation with:

```bash
python3 tests/external_validation/run_cross_validation.py
```

> **Note:** `libCacheSim` was unavailable in the offline environment; the Python references are an independent implementation, not a third-party library.

Run the unit tests with:

```bash
make test
# or:
python3 tests/run_tests.py
```

---

## 12. Citation

```bibtex
@article{anon2025driftgating,
  title   = {When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study},
  author  = {Anonymous Authors},
  year    = {2025},
  note    = {Manuscript under double-blind review; artifact link withheld. \url{repository link withheld for double-blind review}}
}
```

**License:** Code is MIT (see [LICENSE](LICENSE)). Trace data redistributed under their original licenses (see [traces/README.md](traces/README.md)).

## 13. Release / Archive Status

The release `v3.3-cc` is the snapshot that matches the *Cluster Computing* manuscript; `python3 submission/Cluster_Computing_Springer/source/make_cc.py` rebuilds that manuscript and its Online Resource 1. The release `v3.2-jsa` holds the same results in an Elsevier layout. Every release is archived on Zenodo; https://doi.org/10.5281/zenodo.25062562 always resolves to the newest archived version. The earlier releases `v3.1-tpds` and `v3.0-tpds` (10.5281/zenodo.25141199) were prepared for an IEEE TPDS layout of the same paper; they have the same raw results and an earlier draft of the text.

**Commit hashes.** On 2026-12-16 the author metadata in this repository's history was rewritten, which changed every commit hash. The paper and its supplement cite the original hashes, which Software Heritage and the GitHub push log (`results/provenance/`) record. The same commits, with the same file contents and dates, now have these hashes:

| Cited in the paper | In this repository | Commit |
|---|---|---|
| `ab5841c` | `646ba1b` | Path A study protocol, pre-specified before the first run (2026-11-26) |
| `625925b` | `9e89e25` | Held-out confirmation and planted-control pre-specification (2026-12-09) |
| `827ccc0` | `591b0d1` | Held-out confirmation run, 53 production traces (2026-12-10) |
| `b5cfdc0` | `5231a1d` | Pre-specification of the WAKMan audit (C1) (2026-12-10) |
| `42920dd` | `b132f68` | Snapshot used for the reproducibility timings (2026-12-11) |

---

## 14. Contact

> **Corresponding author:** Mohsin Ghaffar Ghouri (mohsin.ghouri@umt.edu.pk), Department of Artificial Intelligence, School of Artificial Intelligence (SAI), University of Management and Technology (UMT), Lahore, Pakistan
> **Co-authors:** Muhammad Qasim (itskashie@anoneurx.com), University of Management and Technology (UMT) and Anoneurx Research Lab, Lahore, Pakistan; Hunain Tahir and Hussain Ahmad, University of Management and Technology (UMT), Lahore, Pakistan
> **Funding:** none (no external funding)
> **Manuscript:** "Auditing Policy-Switching Headroom in Cache Replacement: A Reproducible Evaluation Protocol"
> **Submission status:** Prepared for submission to *Cluster Computing* (Springer)

---

## Appendix: Repository Structure

```
.
├── Makefile                  # build / test / verify / all targets
├── README.md                 # this file
├── LICENSE                   # MIT (code) + data license notes
├── CITATION.cff              # machine-readable citation
├── environment.md            # exact compiler/Python versions used
├── requirements.txt          # Python dependencies
├── configs/
│   └── study.yaml            # all hyperparameters (Table II)
├── src/
│   ├── pathA_sim.cpp         # C++17 simulator (oracle + controllers)
│   └── real_io_bench.cpp     # pread latency benchmark
├── tracer/                   # LD_PRELOAD page-access tracer
├── scripts/
│   ├── download_traces.sh    # download + SHA-256 verify traces
│   ├── run_all.sh            # full end-to-end reproduction
│   └── make_anon.sh          # create anonymised copy
├── traces/
│   ├── README.md             # sources, licenses, download steps
│   └── SHA256SUMS            # checksums for all 88 traces
├── traces_real/              # 60 instrumented-kernel .bin traces
├── results/
│   ├── raw/                  # 22 CSV files (oracle, controllers, ablation, …)
│   └── tables/               # LaTeX table .tex files (copies)
├── figures/                  # figure PDFs + generating script
├── tests/
│   ├── run_tests.py          # unit tests (policy correctness, oracle bound)
│   ├── verify_tables.py      # `make verify` baseline comparisons
│   └── expected/
│       └── baseline_numbers.csv
├── supplement/               # Tables S1, S2 (supplement.tex, supplement.pdf)
├── reproduction/
│   └── pathA_study/          # canonical study scripts
│       ├── run_study.py      # oracle + controller sweep
│       ├── run_reviewer_fixes.py  # fine sweep + benchmark
│       ├── run_ablation.py   # shadow-budget ablation
│       └── generate_paper_assets.py  # tables + figures
└── drift_gating_latex_source/
    ├── build.py              # LaTeX → PDF compiler (`--acmart` for the ACM TOS layout)
    ├── main_template.tex     # article-format source
    ├── main_acmart_template.tex  # ACM TOS/acmart submission source
    └── figs/                 # figure PDFs (output of generate_paper_assets.py)
```
