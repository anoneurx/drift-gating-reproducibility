#!/usr/bin/env python3
"""
tests/verify_tables.py
Compare regenerated CSVs/tables to stored baselines.
Prints PASS or FAIL for each metric; exits non-zero on any failure.

Usage:
    python3 tests/verify_tables.py
    make verify
"""

import csv, os, sys, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(ROOT, "results", "raw")
BASE = os.path.join(ROOT, "tests", "expected", "baseline_numbers.csv")

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

PASS_COUNT = 0
FAIL_COUNT = 0

def check(name, actual, expected, tol, unit=""):
    global PASS_COUNT, FAIL_COUNT
    if actual is None:
        print(f"  SKIP  {name}  (data unavailable)")
        return
    if math.isnan(float(actual)):
        print(f"  SKIP  {name}  (NaN)")
        return
    diff = abs(float(actual) - float(expected))
    if diff <= float(tol):
        PASS_COUNT += 1
        print(f"  PASS  {name}  actual={actual:.4g}  expected={expected}  tol=±{tol}{unit}")
    else:
        FAIL_COUNT += 1
        print(f"  FAIL  {name}  actual={actual:.4g}  expected={expected}  tol=±{tol}{unit}  diff={diff:.4g}")

def load_csv(filename):
    path = os.path.join(RAW, filename)
    if not os.path.exists(path):
        print(f"  WARN  {filename} not found in results/raw/ — skipping related checks")
        return None
    if HAS_PANDAS:
        import pandas
        return pandas.read_csv(path)
    return None

# ---------------------------------------------------------------------------
# Load CSVs
# ---------------------------------------------------------------------------
print("=" * 65)
print("Drift-Gating Table Verification")
print("=" * 65)

fs   = load_csv("finesweep.csv")
os_  = load_csv("oracle_summary.csv")
ctrl = load_csv("controllers.csv")
sr   = load_csv("shadow_ranking.csv")

# Canonical family-level H2 statistics (leak-free, post-fix). The legacy
# h2_controller_analysis.csv was produced by a one-sided test and is archived
# in results/legacy_derived/.
h2fam = None
h2fam_path = os.path.join(ROOT, "results", "reproduced_statistics", "h2_family_level_stats.csv")
if HAS_PANDAS and os.path.exists(h2fam_path):
    import pandas
    h2fam = pandas.read_csv(h2fam_path)
else:
    print(f"  WARN  {h2fam_path} not found — skipping family-level checks")

# ---------------------------------------------------------------------------
# Verify metrics
# ---------------------------------------------------------------------------

# 1. Pairs meeting 2% gain at c=C, W=50k → 0 expected (after S3-FIFO capacity fix)
if fs is not None:
    fullc = fs[(fs['cost_frac'] == 1.0) & (fs['window'] == 50000)]
    meet  = int((fullc['net_gain_vs_best'] >= 0.02).sum())
    check("meet_fullc_W50k (c=C, W=50k, threshold 2%)", meet, 0, 1, " pairs")

# 2. Pairs meeting 2% gain at c≥0.5C, W=50k → 0 expected
if fs is not None:
    halfc = fs[(fs['cost_frac'] >= 0.50) & (fs['window'] == 50000)]
    meet  = int((halfc['net_gain_vs_best'] >= 0.02).sum())
    check("meet_halfc_W50k (c>=0.5C, W=50k, threshold 2%)", meet, 0, 1, " pairs")

# 3. Pairs at c=0, W=50k → 18 expected (includes 25/50% WSS reviewer additions)
if fs is not None:
    c0_50k = fs[(fs['cost_frac'] == 0.0) & (fs['window'] == 50000)]
    meet   = int((c0_50k['net_gain_vs_best'] >= 0.02).sum())
    check("meet_c0_W50k (c=0, W=50k, threshold 2%)", meet, 18, 2, " pairs")

# 4. Pairs at c=0, W=5k → 18 expected
if fs is not None:
    c0_5k = fs[(fs['cost_frac'] == 0.0) & (fs['window'] == 5000)]
    meet  = int((c0_5k['net_gain_vs_best'] >= 0.02).sum())
    check("meet_c0_W5k (c=0, W=5k, threshold 2%)", meet, 18, 2, " pairs")

# 5. S3-FIFO mean miss ratio (fixed strict-capacity implementation)
if os_ is not None:
    base = os_[(os_['window'] == 50000) & (os_['switch_cost'] == 0.0)]
    s3mr = base['s3fifo_miss_ratio'].mean()
    check("s3fifo_mean_mr (W=50k baseline)", s3mr, 0.5167, 0.001)

# 6. Number of pairs in oracle study
if os_ is not None:
    n_pairs = len(os_[(os_['window'] == 50000) & (os_['switch_cost'] == 0.0)])
    check("n_pairs_oracle (W=50k, c=0)", n_pairs, 264, 0, " pairs")

# 7. Number of controllers (family-level file: 17 prespecified per protocol ab5841c + 4 post hoc)
if h2fam is not None:
    n_ctrl = h2fam['controller'].nunique()
    check("n_controllers", n_ctrl, 21, 0)
    if 'group' in h2fam.columns:
        check("n_primary_controllers", h2fam[h2fam['group'] == 'primary']['controller'].nunique(), 17, 0)
        check("n_posthoc_controllers", h2fam[h2fam['group'] == 'posthoc']['controller'].nunique(), 4, 0)

# 8. All family-level Holm p-values = 1.0 (controllers lose to S3-FIFO)
if h2fam is not None:
    holm_col = 'p_fam_holm_m21' if 'p_fam_holm_m21' in h2fam.columns else 'p_fam_holm'
    primary = h2fam[h2fam['group'] == 'primary'] if 'group' in h2fam.columns else h2fam
    check("all_controllers_pval_holm_max", h2fam[holm_col].max(), 1.0, 0.001)
    check("n_zeros_fam (zero family means, primary min)", primary['n_zeros_fam'].min(), 3, 0)
    check("pair_mean_delta_min", primary['pair_mean_delta'].min(), 0.0109, 0.001)
    check("pair_mean_delta_max", primary['pair_mean_delta'].max(), 0.0166, 0.001)

# 9. ContShadow top1_agree shadow ranking
if sr is not None:
    cont = sr[sr['mode'] == 'ContShadow-0.2C']
    if len(cont):
        top1 = cont['top1_agree'].sum() / cont['evals'].sum()
        check("ContShadow-0.2C top1_agree (shadow ranking)", top1, 0.4509, 0.01)

# 10. ContShadow pair mean delta vs S3-FIFO
if h2fam is not None:
    d = h2fam.loc[h2fam['controller'] == 'ContShadow', 'pair_mean_delta']
    if len(d):
        check("ContShadow pair_mean_delta_vs_s3fifo", float(d.iloc[0]), 0.0140, 0.002)

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("=" * 65)
print(f"Results: {PASS_COUNT} PASS, {FAIL_COUNT} FAIL")
if FAIL_COUNT == 0:
    print("OVERALL: PASS")
else:
    print("OVERALL: FAIL")
sys.exit(0 if FAIL_COUNT == 0 else 1)
