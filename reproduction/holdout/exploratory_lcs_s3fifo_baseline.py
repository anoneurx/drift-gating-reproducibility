#!/usr/bin/env python3
"""EXPLORATORY (not pre-registered; added after supervisor review 2026-12-10).
HC3 with libCacheSim's own S3-FIFO (commit 9fb64ef, shipped defaults incl. move-to-main-threshold 2;
results/holdout/raw/libcachesim_policies2.csv, matched evaluation span) as the baseline instead of
src/pathA_sim.cpp's S3-FIFO. Same controllers, margin, bootstrap and seeds as analyze_holdout.hc3.
Also: tighter margins (0.01, 0.005) for HC3 with either baseline.
Writes results/holdout/exploratory_lcs_s3fifo_baseline.json."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_holdout as A  # noqa: E402

lcs = pd.read_csv(A.RAW / "libcachesim_policies2.csv", dtype={"cap_frac": str})
lcs = lcs[(lcs.algo == "s3fifo") & (lcs.status == "ok")][["trace", "cap_frac", "eval_mr"]]
out = {"label": "exploratory"}
for pool in ("modern6", "controller6"):
    c = pd.read_csv(A.RAW / f"controllers_{pool}.csv")
    c["cap_frac"] = c.cap_frac.map(lambda v: f"{float(v):.2f}")
    ours = c[c.controller == "S3-FIFO"][["trace", "cap_frac", "miss_ratio"]].rename(columns={"miss_ratio": "ours"})
    base = {"ours": ours.rename(columns={"ours": "b"}), "libcachesim": lcs.rename(columns={"eval_mr": "b"})}
    mm = ours.merge(lcs, on=["trace", "cap_frac"])
    res = {"ours_s3fifo_minus_lcs_s3fifo": A.cluster_ci(mm.ours - mm.eval_mr, mm.trace, [20261210, 31, 0])}
    for bname, b in base.items():
        rows = []
        for j, name in enumerate(A.PRIMARY):
            m = c[c.controller == name].merge(b, on=["trace", "cap_frac"], validate="one_to_one")
            tc = A.cluster_ci(m.miss_ratio - m.b, m.trace, [20261210, 3, j])
            rows.append(tc)
        r = {"n_primary": len(rows), "n_pairs": rows[0]["n_pairs"],
             "delta_range": [min(x["mean"] for x in rows), max(x["mean"] for x in rows)],
             "largest_compatible_improvement": -min(x["ci_low"] for x in rows),
             "ci_above_zero": sum(x["ci_low"] > 0 for x in rows), "ci_below_zero": sum(x["ci_high"] < 0 for x in rows)}
        for d in (0.02, 0.01, 0.005):
            r[f"non_superior_at_{d}"] = sum(x["ci_low"] > -d for x in rows)
            r[f"equivalent_at_{d}"] = sum(x["ci_low"] > -d and x["ci_high"] < d for x in rows)
        res[f"baseline_{bname}"] = r
    out[pool] = res
p = A.ROOT / "results/holdout/exploratory_lcs_s3fifo_baseline.json"
p.write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=1))
