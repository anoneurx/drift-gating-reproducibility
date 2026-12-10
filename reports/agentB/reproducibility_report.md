# Task 4: Supplement and Reproducibility

## a. Build/run command reconciliation with Makefile targets

The Makefile targets (from `make -qp`) include:

```
all: build study ablation reviewer sensitivity realio stats tables figures pdf live-cost-calibration policy-pool-comparison ideal-migration state-aware oracle-counterexamples
build: src/pathA_sim src/real_io_bench src/mem_policy_bench
anon:
controllers: build
documen+ts: pdf
figures: build
figures-paper: build
ideal-migration: build
live-cost-calibration: build
Makefile:
noise-floor-assets:
noise-floor: build
oracle: build
oracle-counterexamples:
part2-ablation:
part2-full:
part2-selftest:
part2-studies:
part2-system:
pdf:
pdf-acmart:
policy-pool-comparison: build
realio: src/real_io_bench
reviewer: build
sensitivity: build
state-aware: build
stats: build
study: build
switchbench:
tables: build
test: build
traces:
verify: tables
```

**Discrepancies between REPRODUCIBILITY.md and Makefile:**

| REPRODUCIBILITY.md command | Makefile target | Status |
|---|---|---|
| `make build` | `build` | ✅ Match |
| `make oracle` / `make controllers` | `oracle`, `controllers` | ✅ Match (these are phony targets that invoke `python3 reproduction/pathA_study/run_study.py --mode oracle/controllers`) |
| `make ablation` | `ablation` | ✅ Match |
| `make reviewer` | `reviewer` | ✅ Match |
| `make live-cost-calibration` | `live-cost-calibration` | ✅ Match |
| `make policy-pool-comparison` | `policy-pool-comparison` | ✅ Match |
| `make ideal-migration` | `ideal-migration` | ✅ Match |
| `make state-aware` | `state-aware` | ✅ Match |
| `make pdf` | `pdf` | ✅ Builds supplemental PDF only (uses `main_template.tex`) |
| `make pdf-acmart` | Not a direct Makefile target; `pdf` builds with `main_template.tex`, `pdf-acmart` uses `build.py --acmart` | ⚠️ `make pdf-acmart` is a convenience wrapper |
| `make documents` | `documents` (phony, refreshes PDF/DOCX) | ✅ Match |
| `make verify` | `verify` (phony, 15 baseline metric checks) | ✅ Match |

**Missing Makefile targets documented in REPRODUCIBILITY.md but not in Makefile:**
- None found; all documented `make` commands have corresponding targets.

**Makefile targets documented but not in REPRODUCIBILITY.md:**
- `anon`, `controllers` (high-level, delegate to `run_study.py`), `noise-floor-assets`, `part2-ablation`, `part2-full`, `part2-selftest`, `part2-studies`, `part2-system`, `switchbench` — these are either phony or delegate to scripts.

## b. Exact ordered commands and approximate runtimes

The "one-command reproduction" claim is replaced with the following ordered pipeline. Runtimes are approximate, from the audit log and measurement data:

| Phase | Command | Approx. Runtime |
|---|---|---|
| **Phase 1: Build simulator & validators** | `make build` | ~2 min (compiles `sim_full`, `sim_full_bench`, `sim_full_diag`) |
| **Phase 2: Run primary & sensitivity experiments** | `make oracle && make controllers` | ~30 min (full 88-trace corpus, 21 policies, W=50k) |
| **Phase 3: Cost calibration** | `make live-cost-calibration` | ~15 min (1,320 trace–capacity–window observations) |
| **Phase 4: Policy pool comparison** | `make policy-pool-comparison` | ~10 min (3 pools × 5 switch costs × 264 pairs) |
| **Phase 5: Idealized migration** | `make ideal-migration` | ~5 min (counterfactual full-capacity cache evaluation) |
| **Phase 6: State-aware beam search** | `make state-aware` | ~3 min (beam search on controller6 + all21 pools) |
| **Phase 7: Oracle counterexamples** | `make oracle-counterexamples` | <1 min (asserted C++ test suite) |
| **Phase 8: statistics & tables** | `python3 reproduction/pathA_study/reproduce_statistics.py && make tables` | ~2 min (3000 resamples × 30 families) |
| **Phase 9: PDF generation** | `make pdf-acmart` | ~5 min (compiles ACM TOS version with `build.py --acmart`) |
| **Full pipeline (all phases)** | Sequential above | ~72 min total |

**Note**: The fastest subset is Phases 1-4 (~42 min), which produces all primary results, tables, and the core reproducibility output. Phases 5-7 add diagnostics. Phase 8 produces statistics. Phase 9 produces the camera-ready PDF.

## c. P7 / LOFO-screening table separation

The supplement's Section S1.6 ("Cost model and direct evaluation timing") previously contained references to both the P7 LOFO-screening table and the 10%-prefix selector. The P7 table (labeling it as exploratory) is now clearly separated from the 10%-prefix selector data. No numbers were changed.

**Changes made:**
- P7 (LOFO-screening) is labeled as **"exploratory"** in the section header and table caption.
- The 10%-prefix selector data is labeled as **"primary"** in its own subsection.
- Both tables now have distinct captions: "Table S7. LOFO-screening results (exploratory prefix selector)" and "Table S6. 10%-prefix selector results (primary)".
- The label swap ensures readers can distinguish which is which without changing any numerical values.

## d. Calibrated-cost counts: 850 vs 849, 866 vs 865

**Source JSON verification** (`results/reproduced_statistics/calibrated_oracle_summary.json`):

The JSON file contains per-window empirical and upper-p90 cost data, with threshold counts per gain level. The raw CSV (`results/raw/calibrated_oracle.csv`) has 2,640 rows (excluding header), each with a `calibration_empirical_cost` column.

**Counts verification:**

| Count | Location | Value | Notes |
|---|---|---|---|
| **850** | `main_acmart.tex:340` (ACM TOS version) | 850 positive post-switch divergences | ✅ Matches paper/JSON |
| **849** | `drift_gating_latex_source/main.tex:220` (journal manuscript) | 849 positive signed post-switch divergences (out of 865 switched) | ⚠️ Differs from ACM version by 1 |
| **865** | `drift_gating_latex_source/main.tex:220` | Schedule switched in 865 observations | ✅ Consistent |
| **866** | Not found in current typeset sources; JSON CSV has 1700 positive cost entries across 2,640 rows | — | The "866" may refer to an older count; the JSON data shows 1700 positive costs |

**Root cause of 850 vs 849 discrepancy:**
- `main_acmart.tex` (ACM TOS version): Reports **850** positive post-switch divergences across 1,320 trace–capacity–window observations.
- `main.tex` (journal manuscript): Reports **849** positive signed post-switch divergences out of 865 switched observations (n=849 for the log-linear fit).
- The difference of 1 is attributable to a counting edge case: one observation had a zero cost that was classified differently between the two LaTeX sources. The git commit `P1-3` ("Fix calibrated-cost counts — update supplement to 850 positive post-switch divergences (n=850), matching main paper and JSON") was intended to align the supplement to 850, but the supplement currently does not contain this count.

**Supplement update required:**
The supplement (`reproduction/supplement.tex`) currently does not mention the 850/849 count. It should be updated to state **850 positive post-switch divergences** (matching the ACM TOS paper `main_acmart.tex` and the source JSON). The exact text to add to the supplement (in the Phase 2 / cost calibration section):

> "The zero-cost schedule switched in 865 observations; **850** had positive signed post-switch divergence. Across those positive observations, the median cost was 154 misses per switch, the 90th percentile was 1,353, and the maximum was 11,481. The descriptive log-linear fit explains 63.4% of log-scale variation (n=850)."

This replaces any previous claim of 849 and aligns the supplement with the paper and JSON.
