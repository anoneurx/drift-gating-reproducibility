#!/usr/bin/env python3
"""Analyse C1 (PREREG_C1_PUBLISHED_SWITCHING.md) -> results/c1_published_switching/summary.json."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/c1_published_switching"
B = 10000


def cluster_ci(values, clusters, seed):
    df = pd.DataFrame({"v": np.asarray(values, float), "c": np.asarray(clusters)})
    g = df.groupby("c").v.agg(["sum", "count"])
    sums, cnts = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(B, len(g)))
    boot = sums[idx].sum(1) / cnts[idx].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return dict(mean=float(df.v.mean()), ci_low=float(lo), ci_high=float(hi),
                n_pairs=int(len(df)), n_clusters=int(len(g)))


def pair_ci(values, seed):
    v = np.asarray(values, float)
    rng = np.random.default_rng(seed)
    boot = v[rng.integers(0, len(v), size=(B, len(v)))].mean(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return dict(mean=float(v.mean()), ci_low=float(lo), ci_high=float(hi), n=int(len(v)))


def three(values, d, k):
    return {"trace_cluster": cluster_ci(values, d["trace"], [20261211, k]),
            "stratum_cluster": cluster_ci(values, d["stratum"], [20261211, k]),
            "naive_pair": pair_ci(values, [20261211, k, 1])}


def counts(x):
    return {"positive": int((x > 0).sum()), "negative": int((x < 0).sum()), "zero": int((x == 0).sum())}


def analyse(d, light=False, k0=0):
    best = np.minimum(d.mr_lru, d.mr_s3fifo)
    G = "S3-FIFO" if d.mr_s3fifo.mean() <= d.mr_lru.mean() else "LRU"
    mrG = d.mr_s3fifo if G == "S3-FIFO" else d.mr_lru
    r = {"n_pairs": int(len(d)), "n_traces": int(d.trace.nunique()),
         "mean_mr": {"LRU": float(d.mr_lru.mean()), "S3-FIFO": float(d.mr_s3fifo.mean()),
                     "WAKMan_live": float(d.mr_wak_live.mean()), "per_pair_best_static": float(best.mean())},
         "global_best_static": G}
    dl = d.mr_wak_live - d.mr_lru
    dg = d.mr_wak_live - mrG
    r["WK1_delta_vs_LRU"] = three(dl, d, k0 + 1) | {"counts": counts(dl)}
    tc = r["WK1_delta_vs_LRU"]["trace_cluster"]
    r["WK1_supported"] = bool(tc["ci_high"] < 0)
    r["WK2_delta_vs_global_best"] = three(dg, d, k0 + 2) | {"counts": counts(dg)}
    tc = r["WK2_delta_vs_global_best"]["trace_cluster"]
    r["WK2a_beats_best_static"] = bool(tc["ci_high"] < 0)
    r["WK2b_no_material_gain"] = {"delta_0.02": bool(tc["ci_low"] > -0.02),
                                  "delta_0.005": bool(tc["ci_low"] > -0.005)}
    reg = {"WAKMan": d.mr_wak_live - best, "LRU": d.mr_lru - best, "S3-FIFO": d.mr_s3fifo - best}
    r["mean_regret"] = {k: float(v.mean()) for k, v in reg.items()}
    r["max_regret"] = {k: float(v.max()) for k, v in reg.items()}
    r["regret_diff_vs_LRU"] = cluster_ci(reg["WAKMan"] - reg["LRU"], d.trace, [20261211, k0 + 3])
    r["regret_diff_vs_S3FIFO"] = cluster_ci(reg["WAKMan"] - reg["S3-FIFO"], d.trace, [20261211, k0 + 4])
    r["lowest_mean_regret_claim_supported"] = bool(
        r["regret_diff_vs_LRU"]["ci_high"] < 0 and r["regret_diff_vs_S3FIFO"]["ci_high"] < 0)
    r["pairs_wak_worse_than_per_pair_best"] = int((d.mr_wak_live > best + 1e-12).sum())
    never = d.wak_windows_s3fifo == 0
    big = d.C >= d.window
    r["diagnosis_cold_shadow_ties"] = {"pairs_C_ge_W": int(big.sum()),
        "pairs_never_s3fifo": int(never.sum()),
        "pairs_never_s3fifo_with_C_ge_W": int((never & big).sum()),
        "pairs_never_s3fifo_with_C_lt_W": int((never & ~big).sum()),
        "pairs_always_s3fifo": int((d.wak_windows_s3fifo == d.nwin).sum())}
    r["switches_per_pair_mean"] = float(d.wak_switches.mean())
    r["share_windows_s3fifo"] = float(d.wak_windows_s3fifo.sum() / d.nwin.sum())
    dd = d.mr_wak_live - d.mr_wak_replay
    r["WK3_live_minus_replay"] = three(dd, d, k0 + 5) | {"counts": counts(dd)}
    tc = r["WK3_live_minus_replay"]["trace_cluster"]
    r["WK3_supported"] = bool(tc["ci_low"] > 0 or tc["ci_high"] < 0)
    if not light:
        r["P1_gain"] = cluster_ci(d.p1_gain, d.trace, [20261211, k0 + 6])
        r["WK4_P6_gain"] = three(d.p6_gain, d, k0 + 7)
        tc = r["WK4_P6_gain"]["trace_cluster"]
        r["WK4_not_material"] = {"delta_0.02": bool(tc["ci_high"] < 0.02),
                                 "delta_0.005": bool(tc["ci_high"] < 0.005)}
        r["P6_pairs_ge_0.02"] = int((d.p6_gain >= 0.02).sum())
        r["P6_raw_beam_below_static_pairs"] = int((d.p6_gain_raw < 0).sum())
        wak_gain = best - d.mr_wak_live
        r["WAKMan_gain_vs_per_pair_best"] = cluster_ci(wak_gain, d.trace, [20261211, k0 + 8])
        r["share_of_P6_realised"] = (float(wak_gain.mean() / d.p6_gain.mean())
                                     if d.p6_gain.mean() > 0 else None)
        # E1 warm shadows
        e1 = {}
        e1["mean_mr_live"] = float(d.mr_wakwarm_live.mean())
        e1["delta_vs_global_best"] = cluster_ci(d.mr_wakwarm_live - mrG, d.trace, [20261211, k0 + 9])
        e1["live_minus_replay"] = cluster_ci(d.mr_wakwarm_live - d.mr_wakwarm_replay, d.trace,
                                             [20261211, k0 + 10])
        e1["delta_vs_LRU"] = cluster_ci(d.mr_wakwarm_live - d.mr_lru, d.trace, [20261211, k0 + 11])
        r["E1_warm_shadows"] = e1
    return r


def main():
    d = pd.read_csv(OUT / "pairs.csv")
    assert len(d) == 159, len(d)
    s = {"prereg": "PREREG_C1_PUBLISHED_SWITCHING.md (commit b5cfdc0)",
         "system": "WAKMan rule (arXiv:2610.36355v1), reimplemented; pool {LRU, S3-FIFO}",
         "primary_W50000": analyse(d)}
    for name, W in (("pairs_w10000.csv", 10000), ("pairs_w250000.csv", 250000)):
        p = OUT / name
        if p.exists():
            e = pd.read_csv(p)
            if len(e) == 159:
                s[f"E2_W{W}"] = analyse(e, light=True, k0=100 + W // 10000)
    (OUT / "summary.json").write_text(json.dumps(s, indent=2))
    print(json.dumps(s, indent=1)[:6000])


if __name__ == "__main__":
    main()
