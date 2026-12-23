#!/usr/bin/env python3
"""Analyse the broadened (exploratory) WAKMan audit -> results/c1_broaden/summary.json.
For each (pool, W, estimator): live minus LRU (the paper's baseline), live minus the pool's
global best static policy (HAP P5 comparison), mean regret vs per-pair best static, and
P2 live minus replay. Intervals: trace-cluster (primary), stratum-cluster, naive pair."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/c1_published_switching"))
from analyze_c1 import cluster_ci, pair_ci  # same bootstrap as C1 (B=10,000)

OUT = ROOT / "results/c1_broaden"
POOLS = {"two": ["LRU", "S3-FIFO"], "modern5": ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]}
VARS = ["cold", "warmup", "warm"]


def three(x, d, seed):
    return {"trace_cluster": cluster_ci(x, d["trace"], seed),
            "stratum_cluster": cluster_ci(x, d["stratum"], seed),
            "naive_pair": pair_ci(x, seed + [1])}


def counts(x):
    return {"positive": int((x > 1e-12).sum()), "negative": int((x < -1e-12).sum()),
            "zero": int((x.abs() <= 1e-12).sum())}


def analyse(d, pool, W, k):
    pol = POOLS[pool]
    mr = {p: d["mr_" + p] for p in pol}
    means = {p: float(mr[p].mean()) for p in pol}
    G = min(means, key=means.get)
    best = pd.concat([mr[p] for p in pol], axis=1).min(axis=1)
    out = {"pool": pol, "window": W, "n_pairs": int(len(d)), "n_traces": int(d.trace.nunique()),
           "mean_static_mr": means, "global_best_static": G,
           "mean_per_pair_best_static": float(best.mean()),
           "mean_regret_static": {p: float((mr[p] - best).mean()) for p in pol}}
    for j, v in enumerate(VARS):
        live, rep = d[f"{v}_live"], d[f"{v}_replay"]
        seed = [20261211, k, j]
        dl, dg, dr = live - mr["LRU"], live - mr[G], live - rep
        tl, tg = three(dl, d, seed + [1]), three(dg, d, seed + [2])
        out[v] = {
            "mean_live_mr": float(live.mean()),
            "delta_vs_LRU": tl | {"counts": counts(dl)},
            "beats_LRU_naive_pair": bool(tl["naive_pair"]["ci_high"] < 0),
            "beats_LRU_trace_cluster": bool(tl["trace_cluster"]["ci_high"] < 0),
            "delta_vs_global_best": tg | {"counts": counts(dg)},
            "beats_global_best": bool(tg["trace_cluster"]["ci_high"] < 0),
            "worse_than_global_best": bool(tg["trace_cluster"]["ci_low"] > 0),
            "mean_regret": float((live - best).mean()),
            "lowest_mean_regret": bool((live - best).mean() < min((mr[p] - best).mean() for p in pol)),
            "live_minus_replay": cluster_ci(dr, d["trace"], seed + [3]) | {"counts": counts(dr)},
            "pairs_never_leave_LRU": int((d[f"{v}_win_nonlru"].astype(int) == 0).sum()),
            "mean_switches": float(d[f"{v}_switches"].astype(float).mean()),
        }
    return out


def crosscheck_c1(d50):
    c1 = pd.read_csv(ROOT / "results/c1_published_switching/pairs.csv")
    m = d50.merge(c1, on=["trace", "cap_frac"], suffixes=("", "_c1"))
    pairs = [("mr_LRU", "mr_lru"), ("mr_S3-FIFO", "mr_s3fifo"), ("cold_live", "mr_wak_live"),
             ("cold_replay", "mr_wak_replay"), ("warm_live", "mr_wakwarm_live"),
             ("warm_replay", "mr_wakwarm_replay")]
    mism = {a: int((np.abs(m[a] - m[b]) > 1e-9).sum()) for a, b in pairs}
    return {"pairs_checked": int(len(m)), "mismatches": mism}


def main():
    res = {"status": "exploratory (broadening of C1; not pre-specified)",
           "system": "WAKMan replay-shadow selection rule (arXiv:2610.36355), reimplemented",
           "estimators": {"cold": "shadows start empty at the interval (as published; C1 primary)",
                          "warmup": "shadows start empty W/4 references before the interval",
                          "warm": "continuously running shadows (C1 E1)"},
           "tie_rule": "lowest pool index (LRU first); equals the C1 pre-specified rule for {LRU,S3-FIFO}",
           "bootstrap": {"B": 10000, "cluster": "trace (primary); stratum and naive pair as sensitivity"},
           "scion": "not audited: its selector is a trained linear model over prefix features and four of its six experts (GDSF, LHD, W-TinyLFU-AV, DynamicAdaptiveClimb) are absent from or fail validation in our simulator; re-selection is evaluated only on spliced traces",
           "configs": {}}
    k = 0
    for f in sorted(OUT.glob("pairs_*_w*.csv")):
        pool, W = f.stem.split("_")[1], int(f.stem.split("_w")[1])
        d = pd.read_csv(f)
        if len(d) < 159:
            res["configs"][f"{pool}_w{W}"] = {"incomplete": int(len(d))}
            continue
        k += 1
        res["configs"][f"{pool}_w{W}"] = analyse(d, pool, W, k)
        if pool == "two" and W == 50000:
            res["crosscheck_vs_c1"] = crosscheck_c1(d)
    (OUT / "summary.json").write_text(json.dumps(res, indent=1))
    for key, c in res["configs"].items():
        if "incomplete" in c:
            print(key, "incomplete", c["incomplete"]); continue
        print(key, "G=", c["global_best_static"])
        for v in VARS:
            x = c[v]; g = x["delta_vs_global_best"]["trace_cluster"]; l = x["delta_vs_LRU"]["trace_cluster"]
            lp = x["delta_vs_LRU"]["naive_pair"]
            print(f"  {v:6s} vsLRU {l['mean']:+.4f} [{l['ci_low']:+.4f},{l['ci_high']:+.4f}] pair[{lp['ci_low']:+.4f},{lp['ci_high']:+.4f}]"
                  f" | vsBest {g['mean']:+.4f} [{g['ci_low']:+.4f},{g['ci_high']:+.4f}] | regret {x['mean_regret']:.4f}"
                  f" | L-R {x['live_minus_replay']['mean']:+.4f} | neverLRU {x['pairs_never_leave_LRU']}")
    if "crosscheck_vs_c1" in res: print("crosscheck", res["crosscheck_vs_c1"])


if __name__ == "__main__":
    main()
