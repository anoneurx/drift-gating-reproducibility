#!/usr/bin/env python3
"""Non-superiority / non-inferiority / equivalence of online controllers vs static S3-FIFO.

delta = MR_controller - MR_S3FIFO  (negative = controller has fewer misses = better).
margin m = 0.02 (the paper's pre-stated materiality threshold).

Decision rules (pre-stated in WORKLOG.md, 2026-12-09, before running):
  pass_non_superiority = ci95_low  > -m   (no controller improves on S3-FIFO by >= m)
  pass_non_inferiority = ci95_high <  m   (no controller is worse than S3-FIFO by >= m)
  pass_equivalence     = both
CIs are two-sided 95% percentile family-cluster bootstrap intervals, so each
one-sided bound is tested at alpha = 0.025 (more conservative than a 90%-CI TOST).

Two estimands are reported and labelled:
  stat = "family_macro" : mean over the 30 workload-family means (each family weight 1)
  stat = "pair_weighted": mean over the 264 trace-capacity pairs (Table 12 estimand)
Both use the same resampled family indices per draw.

RNG: numpy default_rng([20261201, controller_index]), B = 10,000 resamples,
controller_index = position in SEED_ORDER + V2 (frozen 19+2+3 layout).
Groups: 17 primary (protocol commit ab5841c); post hoc = 2 bandit + 2 EW + 3 V2.

Usage: python3 reproduction/pathA_study/tost_controllers.py
Output: results/reproduced_statistics/tost_controllers_vs_s3fifo.csv
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = ROOT / "results" / "raw"
OUT = ROOT / "results" / "reproduced_statistics" / "tost_controllers_vs_s3fifo.csv"

sys.path.insert(0, str(HERE))
from audit_headroom import PRIMARY, POSTHOC, SEED_ORDER, V2  # noqa: E402

BASE_SEED = 20261201
B = 10_000
MARGIN = 0.02
WINDOW = 50_000
EXPECTED_ROWS = 264
KEYS = ["trace", "cap_frac", "window"]


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--controllers", default=str(RAW / "controllers.csv"))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    out_path = Path(args.out)
    ctrl = pd.read_csv(args.controllers)
    pol = pd.read_csv(RAW / "oracle_policy.csv")
    s3 = pol[(pol["policy"] == "S3-FIFO") & (pol["window"] == WINDOW)][
        KEYS + ["miss_ratio"]
    ].rename(columns={"miss_ratio": "s3_mr"})
    if s3.duplicated(KEYS).any():
        raise SystemExit("duplicate S3-FIFO rows per key")

    order = SEED_ORDER + V2  # frozen seed-index order (see audit_headroom.py)
    groups = {n: "primary" for n in PRIMARY}
    groups.update({n: "post_hoc" for n in POSTHOC})
    groups.update({n: "post_hoc_v2" for n in V2})

    rows = []
    for idx, name in enumerate(order):
        sub = ctrl[(ctrl["controller"] == name) & (ctrl["window"] == WINDOW)]
        merged = sub.merge(s3, on=KEYS, how="inner", validate="one_to_one")
        print(f"merged rows {name}: {len(merged)}")
        if len(merged) != EXPECTED_ROWS:
            raise SystemExit(f"{name}: expected {EXPECTED_ROWS} merged rows, got {len(merged)}")
        merged["delta"] = merged["miss_ratio"] - merged["s3_mr"]
        fams = sorted(merged["family"].unique())
        arrays = [merged.loc[merged["family"] == f, "delta"].to_numpy(float) for f in fams]
        fam_mean = np.array([a.mean() for a in arrays])
        fam_sum = np.array([a.sum() for a in arrays])
        fam_n = np.array([len(a) for a in arrays])

        rng = np.random.default_rng([BASE_SEED, idx])
        draws = rng.integers(0, len(fams), size=(B, len(fams)))
        boot_macro = fam_mean[draws].mean(axis=1)
        boot_pair = fam_sum[draws].sum(axis=1) / fam_n[draws].sum(axis=1)

        for stat, point, boot in (
            ("family_macro", float(fam_mean.mean()), boot_macro),
            ("pair_weighted", float(merged["delta"].mean()), boot_pair),
        ):
            lo, hi = np.quantile(boot, [0.025, 0.975])
            rows.append({
                "controller": name,
                "group": groups[name],
                "controller_index": idx,
                "stat": stat,
                "n_pairs": len(merged),
                "n_families": len(fams),
                "delta_mean": point,
                "ci95_low": float(lo),
                "ci95_high": float(hi),
                "margin": MARGIN,
                "pass_non_superiority": bool(lo > -MARGIN),
                "pass_non_inferiority": bool(hi < MARGIN),
                "pass_equivalence": bool(lo > -MARGIN and hi < MARGIN),
                "max_improvement_95": float(max(0.0, -lo)),
                "bootstrap_B": B,
                "seed": f"[{BASE_SEED},{idx}]",
            })

    out = pd.DataFrame(rows)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)

    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        commit = "unknown"
    print(f"\nwrote {out_path} (commit {commit}, B={B}, margin={MARGIN})")
    for stat in ("family_macro", "pair_weighted"):
        s = out[out["stat"] == stat]
        for label, mask in (("primary (17)", s["group"] == "primary"),
                            ("post-hoc (7: 2 bandit + 2 EW + 3 V2)", s["group"] != "primary")):
            g = s[mask]
            worst = g.loc[g["ci95_low"].idxmin()]
            print(f"[{stat}] {label}: n={len(g)} "
                  f"non-superiority {int(g.pass_non_superiority.sum())}/{len(g)}, "
                  f"non-inferiority {int(g.pass_non_inferiority.sum())}/{len(g)}, "
                  f"equivalence {int(g.pass_equivalence.sum())}/{len(g)}; "
                  f"min ci95_low {worst.ci95_low:.4f} ({worst.controller}); "
                  f"min ci95_high {g.ci95_high.min():.4f} "
                  f"({g.loc[g.ci95_high.idxmin(), 'controller']})")


if __name__ == "__main__":
    main()
