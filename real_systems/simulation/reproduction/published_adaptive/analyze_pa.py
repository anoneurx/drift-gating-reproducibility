#!/usr/bin/env python3
"""Analysis for PREREG_PUBLISHED_ADAPTIVE.md (PA1-PA5) on one or more corpora.

  python3 reproduction/published_adaptive/analyze_pa.py --corpus umass=results/published_adaptive/umass_cells.csv \
      --corpus holdout=results/published_adaptive/holdout_cells.csv --out results/published_adaptive/summary.json
Differences are miss ratios, system minus comparator (negative favors the system).
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

B = 10_000
DELTAS = (0.02, 0.005)
STATIC6 = ["lru", "lfu", "arc", "s3fifo", "sieve", "wtinyLFU"]
EXPERTS = {"lecar": ["lru", "lfu"], "cacheus": ["sr_lru", "cr_lfu"]}


def boot(values, clusters, seed):
    df = pd.DataFrame({"v": np.asarray(values, float), "c": np.asarray(clusters)})
    g = df.groupby("c").v.agg(["sum", "count"])
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(B, len(g)))
    bt = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.quantile(bt, [0.025, 0.975])
    return dict(mean=float(df.v.mean()), ci_low=float(lo), ci_high=float(hi), n_pairs=int(len(df)), n_clusters=int(len(g)))


def cis(d, piv, seed):
    tr = piv.index.get_level_values("trace").to_numpy()
    st = piv.index.get_level_values("stratum").to_numpy()
    return {"naive_pair": boot(d, np.arange(len(d)), seed + [0]),
            "trace_cluster": boot(d, tr, seed + [1]),
            "stratum_cluster_descriptive": boot(d, st, seed + [2]),
            "counts": {"system_better": int((d < 0).sum()), "system_worse": int((d > 0).sum()), "tied": int((d == 0).sum())}}


def analyze(df, name, k0):
    df = df[df.status == "ok"].copy()
    df["eval_mr"] = df.eval_mr.astype(float)
    df["cap_frac"] = df.cap_frac.astype(float)
    piv = df.pivot_table(index=["trace", "stratum", "cap_frac"], columns="algo", values="eval_mr")
    need = sorted(set(STATIC6 + ["lecar", "cacheus", "sr_lru", "cr_lfu"]))
    missing_cells = int(piv[need].isna().sum().sum())
    piv = piv.dropna(subset=need)
    out = {"n_pairs": int(len(piv)), "n_traces": int(piv.index.get_level_values("trace").nunique()),
           "missing_cells_dropped": missing_cells, "caps": sorted(set(piv.index.get_level_values("cap_frac")))}
    means = piv[need].mean()
    out["mean_mr"] = {a: float(means[a]) for a in need}
    g = min(STATIC6, key=lambda a: means[a])
    out["global_best_static6"] = g
    k = k0
    res = {}
    for sysn in ["lecar", "cacheus"]:
        r = {}
        ex = EXPERTS[sysn]
        # PA1 naive: paper's own baseline(s)
        if sysn == "lecar":
            for cap in (0.001, 0.01):
                sub = piv[np.isclose(piv.index.get_level_values("cap_frac"), cap)]
                d = (sub.lecar - sub.arc).to_numpy(); k += 1
                c = cis(d, sub, [20261211, k])
                c["supported_naive"] = bool(c["naive_pair"]["ci_high"] < 0)
                r[f"PA1_lecar_minus_arc_cap{cap}"] = c
        else:
            for base in ("arc", "lecar"):
                d = (piv.cacheus - piv[base]).to_numpy(); k += 1
                c = cis(d, piv, [20261211, k])
                c["supported_naive"] = bool(c["naive_pair"]["ci_high"] < 0)
                r[f"PA1_cacheus_minus_{base}"] = c
        # PA2 adaptive headroom over own experts
        best_pair = piv[ex].min(axis=1)
        d = (piv[sysn] - best_pair).to_numpy(); k += 1
        c = cis(d, piv, [20261211, k])
        tc = c["trace_cluster"]
        c["decisions"] = {str(dl): {"material_adaptive_gain": bool(tc["ci_high"] < -dl),
                                    "no_material_gain": bool(tc["ci_low"] > -dl)} for dl in DELTAS}
        r["PA2_minus_per_pair_best_expert"] = c
        gex = min(ex, key=lambda a: means[a])
        d = (piv[sysn] - piv[gex]).to_numpy(); k += 1
        c = cis(d, piv, [20261211, k]); c["global_best_expert"] = gex
        r["PA2_minus_global_best_expert"] = c
        # PA3 vs global best static of the evaluation
        d = (piv[sysn] - piv[g]).to_numpy(); k += 1
        c = cis(d, piv, [20261211, k]); tc = c["trace_cluster"]
        c["comparator"] = g
        c["reliably_worse"] = bool(tc["ci_low"] > 0)
        c["non_superior"] = {str(dl): bool(tc["ci_low"] > -dl) for dl in DELTAS}
        r["PA3_minus_global_best_static"] = c
        # PA3 per capacity (descriptive)
        r["PA3_by_cap_mean"] = {str(cp): float((piv[sysn] - piv[g])[np.isclose(piv.index.get_level_values("cap_frac"), cp)].mean())
                                for cp in out["caps"]}
        # reversal
        pa1 = [v for kk, v in r.items() if kk.startswith("PA1")]
        r["reversal"] = bool(any(v["supported_naive"] for v in pa1) and r["PA3_minus_global_best_static"]["reliably_worse"])
        res[sysn] = r
    # PA4 small-cache claims
    pa4 = {}
    for cap in (0.001, 0.01):
        sub = piv[np.isclose(piv.index.get_level_values("cap_frac"), cap)]
        others = sub[STATIC6 + ["cacheus"]].min(axis=1)
        d1 = (sub.lecar - sub.arc).to_numpy(); k += 1
        d2 = (sub.lecar - others).to_numpy(); k += 1
        pa4[f"cap{cap}"] = {"lecar_minus_arc": cis(d1, sub, [20261211, k - 1]),
                            "lecar_minus_best_other_per_pair": cis(d2, sub, [20261211, k]),
                            "lecar_best_or_within_0.005_share": float((d2 <= 0.005).mean())}
    res["PA4_small_cache"] = pa4
    # PA5 CACHEUS consistency
    allp = piv[STATIC6 + ["lecar", "cacheus"]]
    gap = piv.cacheus - allp.min(axis=1)
    res["PA5_cacheus_within_0.005_of_best_share"] = float((gap <= 0.005).mean())
    res["PA5_cacheus_strictly_best_share"] = float((gap <= 0).mean())
    res["PA5_published_share"] = 0.87
    out.update(res)
    return out, k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", action="append", required=True, help="name=cells.csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    summary = {"prereg": "PREREG_PUBLISHED_ADAPTIVE.md (commit 8cafaad)", "B": B,
               "note": "differences are system minus comparator miss ratio; negative favors the system"}
    k = 0
    for spec in a.corpus:
        name, path = spec.split("=", 1)
        summary[name], k = analyze(pd.read_csv(path, dtype={"cap_frac": str}), name, k + 100)
    with open(a.out, "w") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps(summary, indent=1)[:6000])


if __name__ == "__main__":
    main()
