#!/usr/bin/env python3
"""95% intervals for every "pairs with |live - replay| >= 0.02" count quoted in the paper, from stored results only.
Percentile bootstrap over traces (10,000 resamples) and, for the held-out corpus, over the 9 strata (sensitivity).
Zero counts get the exact one-sided 95% bound on the share of affected traces. Post hoc, descriptive.
Writes results/material_pairs/share_intervals.json."""
import json
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; L = ROOT / "results/lcs_primary"

def ci(f, c, k):
    g = [x.to_numpy(float) for _, x in pd.Series(np.asarray(f, float)).groupby(np.asarray(c))]
    s, n = np.array([x.sum() for x in g]), np.array([len(x) for x in g])
    i = np.random.default_rng([20261213, k]).integers(0, len(g), (10_000, len(g)))
    return [round(100 * float(q), 1) for q in np.percentile(s[i].sum(1) / n[i].sum(1), [2.5, 97.5])]

def sa(d, pool):
    x = pd.read_csv(d / "state_aware.csv"); x = x[(x.pool == pool) & (x.beam_width == 4) & np.isclose(x.cost_frac, 0)]
    return x.assign(e=(x.independent_live_miss_ratio - x.independent_miss_ratio).abs())

out = {}
def add(name, x, k, strata=False):
    f = x.e >= 0.02 - 1e-12; nt = x.trace.nunique()
    r = dict(pairs=int(f.sum()), n=len(x), share_pct=round(100 * f.mean(), 1), traces=int(x[f].trace.nunique()), n_traces=int(nt))
    if f.sum(): r["trace_ci_pct"] = ci(f, x.trace, k)
    else: r["trace_share_upper95_pct"] = round(100 * (1 - 0.05 ** (1 / nt)), 1)
    if strata and f.sum(): r["stratum_ci_pct"] = ci(f, x.stratum, k + 100)
    out[name] = r
add("heldout_modern6", sa(L / "holdout", "modern6"), 1, True)
add("heldout_modern5", sa(L / "holdout", "modern5"), 2, True)
u, w = sa(L / "independent", "modern5"), sa(L / "independent2", "modern5")
add("umass_modern5", u, 3); add("web_azure_modern5", w, 4); add("independent_both", pd.concat([u, w]), 5)
first = ROOT / "results/holdout/raw"
if (first / "state_aware.csv").exists(): add("heldout_modern6_first_run", sa(first, "modern6"), 6)
add("heldout_modern6_s3fifo_only", sa(ROOT / "results/lcs_primary_count1/holdout", "modern6"), 7)
b = pd.read_csv(ROOT / "results/bytesim/rows.csv"); b = b[b.objective == "byte"]; add("byte_capacity", b.assign(e=(b.live - b.replay).abs()), 8)
r = pd.read_csv(ROOT / "results/redis_study/pairs.csv"); add("redis", r.assign(e=r.live_minus_RA.abs()), 9)
(ROOT / "results/material_pairs/share_intervals.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))
