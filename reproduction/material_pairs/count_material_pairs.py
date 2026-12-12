#!/usr/bin/env python3
"""Pair-level materiality of the live-vs-replay error (supervisor review, round 5).

For each corpus and pool, at beta=0 and beam width 4, counts the pairs on which
executing the replay oracle's schedule live differs from its replay value by at least
delta = 0.02 in either direction, and reports the mean, median and 95th percentile of
|live - replay|. Reads existing per-pair results only; no new simulation.
Writes results/material_pairs/summary.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DELTAS = [0.005, 0.01, 0.02]
SOURCES = [
    ("case_study", "controller6", ROOT / "results/raw/state_aware.csv"),
    ("case_study", "modern6", ROOT / "results/raw/state_aware_modern6.csv"),
    ("case_study", "modern5", ROOT / "results/raw/state_aware_modern5.csv"),
    ("holdout", "modern6", ROOT / "results/holdout/raw/state_aware.csv"),
    ("holdout", "modern5", ROOT / "results/holdout/raw/exploratory_modern5_b4"),
    ("independent_umass", "modern5", ROOT / "results/independent/raw/state_aware.csv"),
    ("independent_umass", "modern6", ROOT / "results/independent/raw/state_aware.csv"),
    ("independent2_web_azure", "modern5", ROOT / "results/independent2/raw/state_aware.csv"),
    ("independent2_web_azure", "modern6", ROOT / "results/independent2/raw/state_aware.csv"),
]


LCS = ROOT / "results/lcs_primary"
# libCacheSim-conformant S3-FIFO reruns (reproduction/lcs_primary/run_corpus_lcs.py); primary from round 5
SOURCES_LCS = [
    ("holdout", "modern6", LCS / "holdout/state_aware.csv"),
    ("holdout", "modern5", LCS / "holdout/state_aware.csv"),
    ("holdout", "controller6", LCS / "holdout/state_aware.csv"),
    ("independent_umass", "modern5", LCS / "independent/state_aware.csv"),
    ("independent_umass", "modern6", LCS / "independent/state_aware.csv"),
    ("independent2_web_azure", "modern5", LCS / "independent2/state_aware.csv"),
    ("independent2_web_azure", "modern6", LCS / "independent2/state_aware.csv"),
]
LCS_MODE = len(sys.argv) > 1 and sys.argv[1] == "--lcs"
if LCS_MODE:
    SOURCES = [s for s in SOURCES if s[0] == "case_study"] + [s for s in SOURCES_LCS if s[2].exists()]
SUMMARY = ROOT / ("results/material_pairs/summary_lcs.json" if LCS_MODE else "results/material_pairs/summary.json")


def load(path, pool):
    if path.is_dir():
        d = pd.concat([pd.read_csv(p) for p in sorted(path.glob("*.csv"))], ignore_index=True)
    else:
        d = pd.read_csv(path)
    return d[(d.pool == pool) & (d.beam_width == 4) & np.isclose(d.cost_frac, 0.0)].copy()


def main():
    out = {"delta_primary": 0.02, "beta": 0.0, "beam_width": 4, "rows": []}
    for corpus, pool, path in SOURCES:
        d = load(path, pool)
        diff = (d.independent_live_miss_ratio - d.independent_miss_ratio).to_numpy()
        a = np.abs(diff)
        row = {"corpus": corpus, "pool": pool, "n_pairs": int(len(d)),
               "mean_signed": float(diff.mean()), "mean_abs": float(a.mean()),
               "median_abs": float(np.median(a)), "p95_abs": float(np.quantile(a, 0.95)),
               "max_abs": float(a.max())}
        for dl in DELTAS:
            row[f"n_abs_ge_{dl}"] = int((a >= dl).sum())
            row[f"n_live_worse_ge_{dl}"] = int((diff >= dl).sum())
            row[f"n_live_better_ge_{dl}"] = int((diff <= -dl).sum())
        big = d.assign(diff=diff)[a >= 0.02].sort_values("diff")
        row["pairs_abs_ge_0.02"] = [
            {"trace": t, "cap_frac": float(c), "live_minus_replay": round(float(x), 4)}
            for t, c, x in zip(big.trace, big.cap_frac, big["diff"])]
        out["rows"].append(row)
    dst = SUMMARY
    dst.write_text(json.dumps(out, indent=1))
    for r in out["rows"]:
        print(f"{r['corpus']:24s} {r['pool']:12s} n={r['n_pairs']:3d} mean={r['mean_signed']:+.4f} "
              f"|mean|={r['mean_abs']:.4f} med={r['median_abs']:.4f} p95={r['p95_abs']:.4f} "
              f"max={r['max_abs']:.4f} >=.02: {r['n_abs_ge_0.02']} (worse {r['n_live_worse_ge_0.02']}, "
              f"better {r['n_live_better_ge_0.02']}) >=.01: {r['n_abs_ge_0.01']} >=.005: {r['n_abs_ge_0.005']}")


if __name__ == "__main__":
    main()


def cluster_prop_ci(flags, clusters, seed, B=10_000):
    """Share of pairs flagged, with a trace-cluster percentile bootstrap CI (as analyze_holdout)."""
    df = pd.DataFrame({"v": np.asarray(flags, float), "c": np.asarray(clusters)})
    g = df.groupby("c").v.agg(["sum", "count"])
    s, n = g["sum"].to_numpy(), g["count"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(B, len(g)))
    boot = s[idx].sum(1) / n[idx].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return {"share": float(df.v.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "n_traces_with_flag": int((g["sum"] > 0).sum()), "n_traces": int(len(g))}


def holdout_shares():
    res = {}
    paths = ((("modern6", LCS / "holdout/state_aware.csv"), ("modern5", LCS / "holdout/state_aware.csv"))
             if LCS_MODE else
             (("modern6", ROOT / "results/holdout/raw/state_aware.csv"),
              ("modern5", ROOT / "results/holdout/raw/exploratory_modern5_b4")))
    for pool, path in paths:
        if not path.exists():
            continue
        d = load(path, pool)
        a = (d.independent_live_miss_ratio - d.independent_miss_ratio).abs()
        res[pool] = {
            "abs_ge_0.02": cluster_prop_ci(a >= 0.02, d.trace, [20261212, 1]),
            "abs_ge_0.01": cluster_prop_ci(a >= 0.01, d.trace, [20261212, 2]),
            "by_stratum_abs_ge_0.02": d.assign(f=a >= 0.02, s=d.trace.str.split("__").str[0]).groupby("s").f.sum().astype(int).to_dict()}
    return res


if __name__ == "__main__":
    s = json.loads(SUMMARY.read_text())
    s["holdout_shares_trace_cluster"] = holdout_shares()
    SUMMARY.write_text(json.dumps(s, indent=1))
    print(json.dumps(s["holdout_shares_trace_cluster"], indent=1))
