# Reproducibility Guide

**Paper:** *When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study*  
**Repository:** `https://github.com/anoneurx/drift-gating-reproducibility`  
**Revision:** This guide describes the local `fix/audit-p0` revision. Use `git rev-parse HEAD` for its exact commit; the public GitHub repository may not include local, unpushed changes.

---

## 1. Software & Hardware Environment

- **OS:** Linux 7.1.5+kali-amd64 (`x86_64`)
- **CPU / RAM:** AMD Ryzen 5 3500U (4 cores / 8 threads), 29 GiB RAM
- **C++ Compiler:** `g++ (Debian 16.2.0-3) 16.2.0` (`-O2 -std=c++17 -Wall -Wextra`)
- **Python:** `3.14.7` with `numpy==2.4.6`, `scipy==1.17.1`, `pandas==2.3.3`, `matplotlib==3.10.9`, `python-docx==1.2.0` (see `requirements.txt` and `environment.md`)
- **LaTeX:** `pdflatex` (TeX Live)

---

## 2. Canonical Artifact Layout

| Path | Purpose |
|---|---|
| `src/pathA_sim.cpp` | Canonical C++17 simulator (21 policies, Viterbi DP oracle, 17 switching controllers, ablations) |
| `src/real_io_bench.cpp` | Linux `pread` OS page-cache syscall microbenchmark |
| `configs/study.yaml` | Complete hyperparameter, seed, capacity, window, and switch-cost specification |
| `results/raw/manifest.csv` | Dataset manifest for all 88 traces (30 families, 4 sources) |
| `results/raw/*.csv` | Unmodified raw experimental outputs (22 CSV files) |
| `results/reproduced_statistics/` | Independent statistical reproduction outputs (`reproduce_statistics.py`) |
| `reproduction/pathA_study/` | Experiment runners, statistical scripts, asset generator, and DOCX builder |
| `tests/validate_simulator.cpp` | 16-check C++ unit & oracle validation suite |
| `tests/external_validation/` | Independent Python reference cross-validation (`LRU`, `FIFO`, `ARC`, `S3-FIFO`, `SIEVE`, `2Q`, `CAR`) |
| `tests/run_tests.py` | 5-check Python CLI & determinism test suite |
| `tests/verify_tables.py` | 10-check automated table/CSV baseline verification (`make verify`) |
| `drift_gating_latex_source/` | Canonical LaTeX source (`main_template.tex`, `build.py`) |
| `supplement/` | Supplementary material (`supplement.tex`, `supplement.pdf`) |

*Note:* Legacy pre-Path-A files at the repository root (`sim.cpp`, `sim_ext.cpp`, `sim_full.cpp`, `paper_final.tex`, `Drift_Aware_Page_Replacement_UPDATED.pdf`) are preserved for historical provenance and are not part of the canonical build.

---

## 3. Dataset Acquisition, Preprocessing & Licensing

- **Redistributable Traces (CC-BY-4.0):**
  - `instrumented_program` (60 `.bin` traces in `traces_real/`): included and verified via `traces/SHA256SUMS`.
  - `real_app_pageref` (10 traces): reproducible locally using `tracer/pc_trace.c` + `tracer/capture_app_traces.py`.
- **Upstream-Only Public Traces (Do Not Redistribute):**
  - `fiu_public` (12 traces) & `pdl_public` (6 traces): sourced from CMU PDL `cacheDatasets` (`https://pdl.cmu.edu/CacheEviction/index.shtml`, `https://pdl.cmu.edu/Publications/copyright.shtml`). Convert using `reproduction/phase6_pdl/convert_pdl_prefix.py` (24-byte `<IQIq` `oracleGeneral` records $\to$ dense first-touch `uint32_t` IDs).

Verify local trace checksums:
```bash
bash scripts/download_traces.sh --check
```

---

## 4. Exact Commands to Reproduce

### Build & Validate
```bash
make build
make test
python3 tests/external_validation/run_cross_validation.py
```

### Run Primary & Sensitivity Experiments (Requires All 88 `.bin` Traces)
```bash
make oracle       # python3 reproduction/pathA_study/run_study.py --mode oracle
make controllers  # python3 reproduction/pathA_study/run_study.py --mode controllers
make ablation     # python3 reproduction/pathA_study/run_ablation.py
make reviewer     # python3 reproduction/pathA_study/run_reviewer_fixes.py
```

### Calibrate Post-Switch Miss Costs
The Phase 2 command runs the live state-carrying DP schedule at five evaluation
window sizes, derives pair-level post-switch miss-divergence estimates, fits a
descriptive log-linear model against capacity and window size, and evaluates
the independent-replay DP oracle using the observed and per-window 90th
percentile costs:
```bash
make live-cost-calibration
```
The run uses `configs/switch_cost_calibration.json` and writes new files:
`results/raw/live_oracle_calibration.csv`,
`results/raw/switch_cost_calibration.csv`,
`results/raw/calibrated_oracle.csv`, and
`results/reproduced_statistics/switch_cost_model.json`,
`results/reproduced_statistics/calibrated_oracle_summary.json`, and the
generated manuscript table `drift_gating_latex_source/switch_cost_calibrated_results.tex`.
Existing outputs are not overwritten. The empirical cost is the positive part of signed
post-boundary miss divergence per switch on the zero-cost schedule. It is an
observational proxy for state-carrying schedule divergence, not an isolated
causal estimate of metadata-migration cost. For a pair whose zero-cost schedule
made no switch, the empirical-cost input is set to zero with an explicit
`no_switch_at_zero_cost` status. This is not treated as a measured penalty:
with nonnegative switching costs, the zero-cost-optimal no-switch schedule
remains optimal. Costs at least as large as the evaluation-window length are
flagged as unable to pay back within one window.

### Compare Matched Oracle Policy Pools
Phase 3 evaluates the same trace-capacity pairs and per-window miss records
under three candidate pools: the six policies used by the online controllers;
a six-policy pool sharing LRU, 2Q, S3-FIFO, and ARC while adding CAR and SIEVE;
and all 21 policies. The simulator replays all 21 policies once per pair and
solves each pool's DP against those same per-window losses. It reports each
pool's per-pair best static policy and cost-penalized oracle result at
`beta = {0, 0.02, 0.05, 0.10, 0.25, 1}`.
```bash
make policy-pool-comparison
```
The config is `configs/policy_pool_comparison.json`. New raw files are
`results/raw/policy_pool_static.csv` and
`results/raw/policy_pool_oracle.csv`; the aggregation writes
`results/reproduced_statistics/policy_pool_summary.json` and the generated
table `drift_gating_latex_source/policy_pool_results.tex`. Existing results are
not overwritten. The primary comparison uses `W=50,000`, equal weight per
trace-capacity pair, and family-cluster bootstrap intervals.

### Evaluate Idealized Parallel Policy State
The Phase 4 experiment compares lossy `switchTo()` switching with an
idealized counterfactual. Every candidate policy owns a separate full-capacity
cache and processes every reference. The selected candidate supplies the miss
outcome. This retains each policy's private state, but it does **not** model
one shared physical resident set or implement a realizable metadata migration.
The controller trigger and shadow-ranking settings match their established
configurations; only the full-capacity cache used for active outcomes is
replaced by the parallel candidate states.
The DP schedules are evaluated for `beta=0` and `beta=1`; the controller
comparison uses CUSUM-high and Periodic-med plus OracleTrig. CPU time and
process RSS changes are reported separately.
```bash
make ideal-migration
```
The fixed configuration is `configs/ideal_migration.json`. The runner creates
`results/raw/ideal_migration.csv`; the analyzer creates
`results/reproduced_statistics/ideal_migration_summary.json` and
`drift_gating_latex_source/ideal_migration_results.tex`. Raw and derived
outputs are never overwritten. The analysis pairs rows with the existing
lossy/live results and reports family-cluster bootstrap intervals.

### Search for State-Aware Achievable Schedules
The state-aware experiment searches over window-boundary switch points with a
beam that carries each candidate's real cache state. A stay branch advances the
current policy's cache; a switch branch migrates resident page IDs, ordered by
last access, and coarse access counts through `Policy::load()`. The beam widths
are `B in {1,4}` and the switch costs are `beta in {0,1}`; the pools are
`controller6` and `all21`. The search is a heuristic, not an exhaustive
optimum. Every retained path is feasible in one live cache, so the reported
value is an achievable schedule and a lower bound on achievable gain, not a
universal bound. A no-switch best-static schedule is kept as an ex-post
fallback. `controller6` is the primary pool because all six policies expose
`resident()`/`load()`; `all21` is a sensitivity because policies without those
hooks cold-start, and its four `C=1` pairs are reported separately as a
degenerate static-baseline artifact.
```bash
make state-aware
```
The fixed configuration is `configs/state_aware.json`. The runner writes
`results/raw/state_aware.csv` (2,112 rows: 264 pairs x 2 pools x 2 beam widths
x 2 costs). The analyzer writes
`results/reproduced_statistics/state_aware_summary.json`,
`results/reproduced_statistics/state_aware_summary.csv`, and
`drift_gating_latex_source/state_aware_results.tex`. Intervals use a
3,000-resample family-cluster bootstrap with seed 42. The beam search itself is
deterministic; the simulator controller seed 99 is recorded for completeness.

### Verify Oracle Counterexamples
Phase 5 recomputes the C=2 example with each policy replayed over the complete
trace, preserving that policy's own cache state across the two segments. The
test now reports 6 independent-DP misses and 5 state-carrying MRU-to-LRU
misses. It also reproduces the C=6 (39 vs. 63 and 43 vs. 43) and three-phase
(62 vs. 62) examples from the same asserted C++ test source.
```bash
make oracle-counterexamples
```
The deterministic scenarios and expected values are described in
`configs/oracle_counterexamples.json`. The command runs and asserts
`tests/validate_oracle_bound.cpp`, then writes
`results/raw/oracle_counterexamples.csv` and generates
`drift_gating_latex_source/oracle_counterexamples.tex`. Existing outputs are
not overwritten. The expert-tracking discussion cites the verified
Herbster--Warmuth reference in the generated bibliography.

### Phase 6 — Trace-Only Drift Analysis
The frozen configuration is `configs/independent_drift_metrics.json`. The
analysis computes drift metrics from each trace before joining outcomes, then
reports zero-cost switching headroom by the primary and secondary trace-only
groupings. Figure 4(c) and the generated Results fragment report raw switching
headroom only: low drift is `0.0006 [0.0004, 0.0009]`, and high drift is
`0.0028 [0.0010, 0.0056]`.

Regenerate the CSV, summary JSON, canonical Results fragment, and figure with:
```bash
python3 reproduction/pathA_study/analyze_independent_drift.py --force
python3 -m unittest tests.test_independent_drift -v
python3 tests/test_noise_floor.py
```
The Results fragment is included by both canonical manuscript sources. The
standalone analysis and its tests are separate from the paper-asset commands
below.

### Reproduce Tables 5--13, Figures 2--7, and Derived CSV/JSON Outputs

These are ordered commands for regenerating derived artifacts from the checked-in
raw CSVs and locally available trace files. Timings are observed in a clean local
clone on the environment recorded above; they are measurements, not runtime
guarantees. A full `make all` was not timed here (NOT VERIFIED). It includes
additional experiment targets and is not required for this derived-output
sequence.

To regenerate the experiment outputs that feed the paper tables from traces,
run the following Makefile targets first:
```bash
make build
make study
make ablation
make reviewer
make sensitivity
make noise-floor
make live-cost-calibration
make policy-pool-comparison
make ideal-migration
make state-aware
make oracle-counterexamples
```
These experiment targets were not rerun in the clean-clone subset; their
individual runtimes are NOT VERIFIED. The output-generating script and
configuration for each target are specified in the corresponding sections
above. This is the expanded experiment sequence rather than a claim that one
command regenerates all manuscript artifacts.

```bash
make build
make stats
python3 reproduction/pathA_study/run_belady.py --workers 8
python3 reproduction/run_n13_select_dont_switch.py
make tables
make noise-floor-assets
python3 reproduction/pathA_study/analyze_independent_drift.py --force
make verify
make pdf-acmart
```

Measured wall times from the clean-clone runs: `make build` 21.3 s on the
initial cold build (a subsequent no-op check was 0.004 s); `make stats` 5.0 s;
Belady MIN 36.5 s (264 rows); N13 86.4 s (264 pairs, 30 families);
`make tables` 4.6 s; `make noise-floor-assets` 21.4 s;
Phase 6 drift analysis 86.4 s; `make verify` 5.0 s (15 PASS, 0 FAIL);
`make pdf-acmart` 4.9 s. The N13 command writes
`results/raw/n13_select_dont_switch.csv` and
`results/reproduced_statistics/n13_summary.json`; Belady writes
`results/reproduced_statistics/belady_min.csv`. `make tables` regenerates
LaTeX table inputs and paper-asset PDFs from existing raw CSVs; `make
noise-floor-assets` uses the existing noise-floor CSV and does not rerun that
experiment; Phase 6 regenerates `phase6_results.tex` and
`figs/fig_drift_gain.pdf`. The six paper figure assets in Figures 2--7 are
regenerated by `make tables`, `make noise-floor-assets`, and the Phase 6 command.
`make pdf-acmart` builds the ACM PDF from the generated source.

The sequence does not acquire or rerun the 88-trace primary, ablation, reviewer,
or sensitivity experiments. Those are separate Makefile targets documented
above. The full `make all` runtime and end-to-end clean-clone reproduction are
NOT VERIFIED.

### Artifact Checksums (Critical Files)
Generate current SHA-256 checksums for verification:
```bash
sha256sum src/pathA_sim.cpp configs/study.yaml results/raw/oracle_summary.csv results/raw/controllers.csv results/raw/finesweep.csv
```

---

## 5. Linux Guest-Kernel Prototype (Not Evaluated)

`reproduction/phase8_kernel/lru_gen_switch.patch` adds an experimental,
opt-in MGLRU switcher to the pinned Linux 6.6.1 guest kernel. No compiled
`bzImage` is distributed. The prototype has not been validated for boot or
benchmarking and is not part of the paper's results. It is disabled by default;
to enable it in a boot command line, pass `vmscan.lru_gen_switch=1`.

The local build script expects the Linux source tree and toolchain described
in `reproduction/phase8_kernel/build_guest.sh` and rebuilds the guest kernel
and initramfs:

```bash
./reproduction/phase8_kernel/build_guest.sh
```

Treat the prototype as experimental and unvalidated; do not interpret the
userspace-managed resident-set measurements as measurements of this kernel
switcher. Kernel boot validation and controlled comparative evaluation remain
open work.

## 6. Release Archival Procedure

Releases are archived on Zenodo (all versions: 10.5281/zenodo.25062562). The GitHub repository, tagged release, and commit hash give the reproducible reference:
1. Exclude upstream CMU PDL/FIU `.bin` files from any supplementary archive (keep `traces/SHA256SUMS`, `results/raw/manifest.csv`, and `convert_pdl_prefix.py`).
2. Create or update a release tag and record its commit hash in the repository README and submission artifacts.
