# =============================================================================
# Makefile — Drift-Gating Headroom Study Artifact
# =============================================================================
# Targets
#   build        Compile pathA_sim and real_io_bench
#   test         Run unit tests (policy correctness, DP oracle, oracle bounds)
#   traces       Download and verify public traces
#   oracle       Run hindsight oracle over all traces
#   controllers  Run all 17 switching controllers
#   study        Run oracle + policy + controller study (single pass)
#   ablation     Shadow-budget ablation
#   reviewer     Fine cost/window sweep (reviewer additions)
#   sensitivity  Cost sweep and controller diagnostics
#   realio       Regenerate the pread microbenchmark CSV
#   stats        Regenerate derived analyses and reproduced statistics
#   tables       Regenerate all LaTeX tables
#   figures      Regenerate all figures (and tables)
#   figures-paper Regenerate only the paper figures; leaves tables untouched
#   switchbench  Run the checked-in 50-trial switchTo() benchmark
#   pdf          Build the PDF paper
#   pdf-acmart   Build the ACM TOS/acmart submission PDF (requires acmart.cls)
#   all          build + study + ablation + reviewer + sensitivity + realio + stats + tables + figures + pdf
#   verify       Compare regenerated tables to stored baselines (PASS/FAIL)
#   anon         Create anonymised copy in artifact_anonymous/
#   clean        Remove compiled binaries
# =============================================================================

SIM        = src/pathA_sim
BENCH      = src/real_io_bench
MEMBENCH   = src/mem_policy_bench
SIMCPP     = src/pathA_sim.cpp
BENCHCPP   = src/real_io_bench.cpp
MEMBENCHCPP = src/mem_policy_bench.cpp
PYTHON     = python3
STUDY      = reproduction/pathA_study
RAW        = results/raw
STATS      = results/reproduced_statistics
LATEX_DIR  = drift_gating_latex_source

CXX        ?= g++
CXXFLAGS   ?= -O2 -std=c++17 -Wall -Wextra

.PHONY: lcs-primary count-fix planted-v3 pdf-tpds hap-demo hap-test libcachesim-val planted-v2 holdout redis-study bytesim claims2 all build test traces oracle controllers study ablation reviewer noise-floor noise-floor-assets \
        live-cost-calibration \
        policy-pool-comparison \
        ideal-migration \
        state-aware \
        oracle-counterexamples \
        sensitivity realio stats tables figures figures-paper switchbench pdf pdf-acmart documents verify anon clean \
        part2-full part2-selftest part2-studies part2-ablation part2-system

# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
build: $(SIM) $(BENCH) $(MEMBENCH)

$(SIM): $(SIMCPP)
	$(CXX) $(CXXFLAGS) -o $@ $<

$(BENCH): $(BENCHCPP) $(SIMCPP)
	$(CXX) $(CXXFLAGS) -o $@ $<

$(MEMBENCH): $(MEMBENCHCPP)
	$(CXX) $(CXXFLAGS) -o $@ $<

# ---------------------------------------------------------------------------
# hap-demo  (one-command HAP audit, P1-P6, on a 1M-reference prefix of one
#            held-out trace; then the same tool on the stored held-out pairs)
# ---------------------------------------------------------------------------
HAP_DEMO_TRACE ?= traces_holdout/twitter__cluster25.bin
hap-demo: build
	$(PYTHON) tools/hap_audit.py --trace $(HAP_DEMO_TRACE) --max-refs 1000000 --pool modern6 \
		--capacities 0.01,0.05,0.10 --window 50000 --delta 0.02 --out results/hap_demo
	$(PYTHON) tools/hap_audit.py --pairs-dir results/lcs_primary/holdout/pairs --pool modern6 \
		--out results/hap_demo --json results/hap_demo/holdout_summary.json

hap-test:
	$(PYTHON) tests/test_hap_audit.py

# ---------------------------------------------------------------------------
# test  (unit tests for policy correctness, DP oracle, and oracle bounds)
# ---------------------------------------------------------------------------
test: build
	$(CXX) $(CXXFLAGS) -o /tmp/validate_sim tests/validate_simulator.cpp && /tmp/validate_sim
	$(CXX) $(CXXFLAGS) -o /tmp/validate_oracle_bound tests/validate_oracle_bound.cpp && /tmp/validate_oracle_bound
	cmp $(SIMCPP) $(STUDY)/pathA_sim.cpp
	$(PYTHON) tests/run_tests.py
	$(PYTHON) tests/test_noise_floor.py
	$(PYTHON) tests/test_switch_cost_calibration.py
	$(PYTHON) tests/test_policy_pool_comparison.py
	$(PYTHON) tests/test_ideal_migration.py
	$(PYTHON) tests/test_oracle_counterexamples.py
	$(PYTHON) tests/test_hap_audit.py
	$(PYTHON) tests/test_exhaustive_schedule.py

# Final held-out / independent-source results (libCacheSim-conformant S3-FIFO, access counts from 0).
lcs-primary: build
	bash reproduction/lcs_primary/run_all.sh

# Case study, planted v1/v2 and calibration after the access-count correction (run in this order).
count-fix: build
	bash reproduction/count_fix/run_case_study_count0.sh
	bash reproduction/count_fix/run_calibration_count0.sh
	bash reproduction/count_fix/install_count0.sh
	$(PYTHON) reproduction/count_fix/case_study_numbers.py > /dev/null

# Planted control v3 (PLANTED_CONTROL_V3_SPEC.md).
planted-v3: build
	$(PYTHON) reproduction/planted_v3/planted_control_v3.py

# Phase 2 calibration. Outputs are deliberately new, named files; the original
# live_oracle.csv and all previous results remain untouched.
live-cost-calibration: build
	$(PYTHON) $(STUDY)/run_live_oracle.py \
		--windows 5000,10000,25000,50000,100000 --workers 6 \
		--output $(RAW)/live_oracle_calibration.csv
	$(PYTHON) $(STUDY)/analyze_switch_costs.py
	$(PYTHON) $(STUDY)/run_calibrated_oracle.py --workers 4
	$(PYTHON) $(STUDY)/summarize_calibrated_oracle.py

# Phase 3 matched oracle pools; all candidates use the same trace replay.
policy-pool-comparison: build
	$(PYTHON) $(STUDY)/run_pool_comparison.py --workers 6
	$(PYTHON) $(STUDY)/analyze_pool_comparison.py

# Phase 4 idealized parallel per-policy state; not a shared-resident-set result.
ideal-migration: build
	$(PYTHON) $(STUDY)/run_ideal_migration.py --workers 3
	$(PYTHON) $(STUDY)/analyze_ideal_migration.py

# State-aware beam search over switch points, carrying real cache state.
state-aware: build
	$(PYTHON) $(STUDY)/run_state_aware.py --workers 6 --force
	cd $(STUDY) && $(PYTHON) run_state_aware.py --pools modern6 --workers 6 --force --output ../../results/raw/state_aware_modern6.csv
	cd $(STUDY) && $(PYTHON) run_state_aware.py --pools modern6 --workers 6 --force --cost-fracs 0.05,0.10,0.25 --output ../../results/raw/state_aware_mid_modern6.csv
	$(PYTHON) $(STUDY)/analyze_state_aware.py --force

# Matched-span libCacheSim cross-check of 21 policies (needs libCacheSim cachesim; CACHESIM=path).
libcachesim-val:
	$(PYTHON) reproduction/run_libcachesim_matched_val.py

# Planted control v2 (pre-stated in PLANTED_CONTROL_V2_SPEC.md).
planted-v2: build
	$(PYTHON) $(STUDY)/planted_control_v2.py

# Pre-registered held-out production corpus (PREREGISTRATION_HOLDOUT.md).
holdout: build
	$(PYTHON) reproduction/holdout/select_and_fetch.py
	$(PYTHON) reproduction/holdout/run_holdout.py
	$(PYTHON) reproduction/holdout/analyze_holdout.py
	$(PYTHON) reproduction/holdout/run_published_claims.py

# Pre-specified real-system and object-size studies (PREREG_ADDENDUM_REALSYSTEM.md). Need redis-server >= 7
# (study used 8.0.6) and the held-out traces from `make holdout`.
reproduction/redis_study/redis_replay: reproduction/redis_study/redis_replay.cpp
	$(CXX) -O2 -std=c++17 -o $@ $<

redis-study: reproduction/redis_study/redis_replay
	$(PYTHON) reproduction/redis_study/run_redis_study.py
	$(PYTHON) reproduction/redis_study/overhead_bench.py
	$(PYTHON) reproduction/redis_study/analyze_redis.py

src/bytesim: src/bytesim.cpp
	$(CXX) -O2 -std=c++17 -o $@ $<

bytesim: src/bytesim
	$(PYTHON) reproduction/bytesim/fetch_sizes.py
	$(PYTHON) reproduction/bytesim/run_bytesim.py
	$(PYTHON) reproduction/bytesim/analyze_bytes.py

claims2:
	$(PYTHON) reproduction/holdout/run_published_claims2.py
	$(PYTHON) reproduction/holdout/run_published_claims2_sized.py

# Phase 5 hand-checked oracle examples, generated from asserted simulator tests.
oracle-counterexamples:
	$(PYTHON) $(STUDY)/verify_oracle_counterexamples.py
	$(PYTHON) $(STUDY)/analyze_oracle_counterexamples.py

# ---------------------------------------------------------------------------
# traces  (download + SHA-256 verify)
# ---------------------------------------------------------------------------
traces:
	bash scripts/download_traces.sh

# ---------------------------------------------------------------------------
# study  (88 traces x 3 caps x W=50k/100k; oracle + 21 policies + controllers)
# ---------------------------------------------------------------------------
study: build
	$(PYTHON) $(STUDY)/run_study.py --results-dir $(RAW) --mode all

# The oracle and controllers are produced by the same simulator pass; these
# targets expose the documented split without silently re-running the study.
oracle: build
	$(PYTHON) $(STUDY)/run_study.py --results-dir $(RAW) --mode oracle

controllers: build
	$(PYTHON) $(STUDY)/run_study.py --results-dir $(RAW) --mode controllers

# ---------------------------------------------------------------------------
# ablation  (shadow-budget variants)
# ---------------------------------------------------------------------------
ablation: build
	$(PYTHON) $(STUDY)/run_ablation.py --results-dir $(RAW)

# ---------------------------------------------------------------------------
# reviewer  (fine cost/window sweep + 25%/50% WSS capacities)
# ---------------------------------------------------------------------------
reviewer: build
	$(PYTHON) $(STUDY)/run_reviewer_fixes.py --results-dir $(RAW)

# ---------------------------------------------------------------------------
# sensitivity  (cost sweep + controller diagnostics)
# ---------------------------------------------------------------------------
sensitivity: build
	$(PYTHON) $(STUDY)/run_sensitivity.py --results-dir $(RAW)

# Phase-1 iid Zipf and shuffled controls (long-running experiment)
noise-floor: build
	$(PYTHON) $(STUDY)/run_noise_floor.py --workers 4

noise-floor-assets:
	$(PYTHON) $(STUDY)/run_noise_floor.py --assets-from-existing

# ---------------------------------------------------------------------------
# realio  (OS page-cache pread microbenchmark)
# ---------------------------------------------------------------------------
realio: $(BENCH)
	bash scripts/run_real_io_bench.sh

# ---------------------------------------------------------------------------
# stats  (derived analyses + independent statistical reproduction)
# ---------------------------------------------------------------------------
# analyze_pathA_study.py is legacy: its H3 LOFO output is invalid (AUC = 0.0)
# because of a standardization leak; its derived CSVs are archived in
# results/legacy_derived/. The canonical analyses below are leak-free.
stats: build
	$(PYTHON) $(STUDY)/reproduce_statistics.py
	$(PYTHON) $(STUDY)/audit_h3_ml.py

# ---------------------------------------------------------------------------
# tables + figures  (from CSVs already in results/raw/)
# ---------------------------------------------------------------------------
tables figures: build
	$(PYTHON) $(STUDY)/generate_paper_assets.py --results-dir $(RAW)
	$(PYTHON) reproduction/make_pool_controller_table.py > /dev/null

# Figure-only rebuild: regenerates figs/fig_{oracle_ceiling,controllers_vs_s3fifo,
# lofo_roc,cost_sweep,shadow_ranking}.pdf from results/raw/*.csv without
# rewriting any generated .tex table (notably table_h2.tex).
figures-paper: build
	$(PYTHON) $(STUDY)/generate_paper_assets.py --figures-only --results-dir $(RAW)

# ---------------------------------------------------------------------------
# switchbench  (checked-in 50-trial switchTo() migration benchmark)
# ---------------------------------------------------------------------------
switchbench:
	$(CXX) $(CXXFLAGS) -o /tmp/bench_switchto tests/bench_switchto.cpp && /tmp/bench_switchto

# ---------------------------------------------------------------------------
# pdf  (compile LaTeX → PDF)
# ---------------------------------------------------------------------------
pdf:
	cd $(LATEX_DIR) && $(PYTHON) build.py

# ACM TOS submission layout. Requires a TeX Live installation that provides
# acmart.cls (Debian/Ubuntu: texlive-publishers, or the user texmf tree).
pdf-acmart:
	cd $(LATEX_DIR) && $(PYTHON) build.py --acmart

# IEEE TPDS submission layout, generated from the ACM template. Requires IEEEtran.cls.
pdf-tpds: pdf-acmart
	cd $(LATEX_DIR) && $(PYTHON) make_tpds.py && $(PYTHON) build.py --skip-supplement --source main_tpds_template.tex --output main_tpds.tex

# ---------------------------------------------------------------------------
# documents  (canonical PDF/DOCX + blind-review PDF/DOCX)
# ---------------------------------------------------------------------------
documents: pdf
	$(PYTHON) reproduction/make_docx_from_pdf.py \
		$(LATEX_DIR)/main.pdf $(LATEX_DIR)/main.docx
	bash scripts/make_anon.sh

# ---------------------------------------------------------------------------
# all
# ---------------------------------------------------------------------------
all: build study ablation reviewer sensitivity realio stats tables figures pdf live-cost-calibration policy-pool-comparison ideal-migration state-aware oracle-counterexamples planted-v2 holdout pdf-acmart

# ---------------------------------------------------------------------------
# verify  (compare freshly generated tables to stored baselines)
# ---------------------------------------------------------------------------
verify: tables
	$(PYTHON) tests/verify_tables.py

# ---------------------------------------------------------------------------
# anon  (anonymised copy for blind review)
# ---------------------------------------------------------------------------
anon:
	bash scripts/make_anon.sh

# ---------------------------------------------------------------------------
# clean
# ---------------------------------------------------------------------------
clean:
	rm -f $(SIM) $(BENCH)

# ---------------------------------------------------------------------------
# Part-2 strengthened-study convenience targets (see part2/)
# ---------------------------------------------------------------------------
part2-full:
	$(MAKE) -C part2 full

part2-selftest:
	$(PY) part2/tests/run_selftests.py

part2-studies:
	$(PY) part2/scripts/run_real_study.py --workers 8
	$(PY) part2/scripts/analyze_real_study.py
	$(PY) part2/scripts/run_ablation.py --workers 8
	$(PY) part2/scripts/run_system_impact.py
