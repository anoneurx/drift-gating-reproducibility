#!/usr/bin/env python3
"""Naive (pair-level i.i.d.) inference for controllers vs S3-FIFO, for the
naive-vs-HAP contrast. Treats the 264 trace-capacity pairs as independent,
which HAP (P5) says is wrong because pairs cluster in 30 workload families.

delta = MR_controller - MR_S3FIFO (negative = controller better).
(a) i.i.d. pair bootstrap 95% percentile CI of the mean, B=10,000,
    RNG default_rng([20261201, k]); k = index in SEED_ORDER (frozen 19+2 layout).
(b) two-sided Wilcoxon signed-rank test on the 264 pair deltas.

Usage: python3 reproduction/pathA_study/naive_pair_inference.py
Output: results/reproduced_statistics/naive_pair_inference.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.stats as stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from audit_headroom import PRIMARY, POSTHOC, SEED_ORDER  # noqa: E402

KEYS = ["trace", "cap_frac", "window"]
B = 10_000


def main():
    ctrl = pd.read_csv(ROOT / "results/raw/controllers.csv")
    pol = pd.read_csv(ROOT / "results/raw/oracle_policy.csv")
    s3 = pol[pol.policy == "S3-FIFO"][KEYS + ["miss_ratio"]].rename(columns={"miss_ratio": "s3_mr"})
    rows = []
    for k, name in enumerate(SEED_ORDER):
        m = ctrl[ctrl.controller == name].merge(s3, on=KEYS, validate="one_to_one")
        assert len(m) == 264, (name, len(m))
        d = (m.miss_ratio - m.s3_mr).to_numpy(float)
        rng = np.random.default_rng([20261201, k])
        boot = d[rng.integers(0, len(d), size=(B, len(d)))].mean(axis=1)
        lo, hi = np.quantile(boot, [0.025, 0.975])
        p = stats.wilcoxon(d, alternative="two-sided", zero_method="wilcox").pvalue
        rows.append(dict(controller=name, group="primary" if name in PRIMARY else "post_hoc",
                         n_pairs=len(d), delta_mean=d.mean(), delta_median=float(np.median(d)),
                         n_pos=int((d > 0).sum()), n_neg=int((d < 0).sum()), n_zero=int((d == 0).sum()),
                         iid_ci95_low=lo, iid_ci95_high=hi, iid_ci_excludes_zero=bool(lo > 0 or hi < 0),
                         wilcoxon_pair_p=p, seed=f"[20261201,{k}]", B=B))
    out = pd.DataFrame(rows)
    path = ROOT / "results/reproduced_statistics/naive_pair_inference.csv"
    out.to_csv(path, index=False)
    prim = out[out.group == "primary"]
    print(f"wrote {path.relative_to(ROOT)}")
    print(f"primary: iid CI excludes zero {int(prim.iid_ci_excludes_zero.sum())}/{len(prim)}; "
          f"pair Wilcoxon p<0.05 {int((prim.wilcoxon_pair_p < 0.05).sum())}/{len(prim)}")
    print(out[["controller", "delta_mean", "delta_median", "n_pos", "n_neg", "n_zero",
               "iid_ci95_low", "iid_ci95_high", "wilcoxon_pair_p"]].round(4).to_string())


if __name__ == "__main__":
    main()
