#!/usr/bin/env python3
"""Pre-specified analysis of the independent-source corpus (PREREG_INDEPENDENT_SOURCE2.md, Sec. 3-4).

Cluster = trace (one ASU, 3 capacities each); sensitivity cluster = file (5 strata, descriptive).
Percentile bootstrap, B = 10,000, numpy default_rng([20261212, k]).
Same estimators as reproduction/holdout/analyze_holdout.py; primary pool modern5.
Writes results/independent/summary.json and results/independent/kc3_controllers.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results/independent2"
RAW = RES / "raw"
B = 10_000
DELTA = 0.02
MARGINS = (0.02, 0.01, 0.005)
PRIMARY = ["ADWIN-high", "ADWIN-low", "ADWIN-med", "CUSUM-high", "CUSUM-low", "CUSUM-med",
           "ContShadow", "OracleTrig", "PH-high", "PH-low", "PH-med", "Periodic-high",
           "Periodic-low", "Periodic-med", "Random-high", "Random-low", "Random-med"]
POOL_POLICIES = {"modern5": ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"],
                 "modern6": ["LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"]}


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


DOMAIN = {}


def both(values, frame, seed):
    return {"trace_cluster": cluster_ci(values, frame["trace"], seed),
            "source_cluster_descriptive": cluster_ci(values, frame["stratum"], seed),
            "domain_cluster_descriptive": cluster_ci(values, frame["trace"].map(DOMAIN), seed)}


def state_aware(pool, beta):
    sa = pd.read_csv(RAW / "state_aware.csv")
    return sa[(sa.pool == pool) & (sa.beam_width == 4) & np.isclose(sa.cost_frac, beta)].copy()


def ic1(pool, beta, k=1):
    d = state_aware(pool, beta)
    diff = d.independent_live_miss_ratio - d.independent_miss_ratio
    r = both(diff, d, [20261212, k])
    r["counts"] = {"live_worse": int((diff > 0).sum()), "live_better": int((diff < 0).sum()),
                   "tied": int((diff == 0).sum())}
    tc = r["trace_cluster"]
    r["mean_replay_mr"] = float(d.independent_miss_ratio.mean())
    r["mean_live_mr"] = float(d.independent_live_miss_ratio.mean())
    r["mean_best_static_mr"] = float(d.best_static_miss_ratio.mean())
    r["live_gain_vs_best_static"] = cluster_ci(d.best_static_miss_ratio - d.independent_live_miss_ratio,
                                               d.trace, [20261212, k, 1])
    r["supported"] = bool(tc["ci_low"] > 0 or tc["ci_high"] < 0)
    return r


def ic2(pool, beta, k=2):
    d = state_aware(pool, beta)
    g = d.stateaware_gain_vs_best_static
    r = both(g, d, [20261212, k])
    r["pairs_ge_delta"] = int((g >= DELTA).sum())
    r["max_pair_gain"] = float(g.max())
    r["upper_bound_below"] = {str(m): bool(r["trace_cluster"]["ci_high"] < m) for m in MARGINS}
    r["supported"] = bool(r["trace_cluster"]["ci_high"] < DELTA)
    return r


def beam_vs_replay(pool, k=6):
    d = state_aware(pool, 0.0)
    diff = d.stateaware_objective_ratio - d.independent_miss_ratio
    r = both(diff, d, [20261212, k])
    r["counts"] = {"beam_better": int((diff < -1e-12).sum()), "beam_worse": int((diff > 1e-12).sum()),
                   "tied": int((diff.abs() <= 1e-12).sum())}
    return r


def ic3():
    c = pd.read_csv(RAW / "controllers_modern6.csv")
    s3 = c[c.controller == "S3-FIFO"][["trace", "cap_frac", "miss_ratio"]].rename(columns={"miss_ratio": "s3"})
    rows = []
    for j, name in enumerate(PRIMARY):
        m = c[c.controller == name].merge(s3, on=["trace", "cap_frac"], validate="one_to_one")
        delta = m.miss_ratio - m.s3
        tc = cluster_ci(delta, m.trace, [20261212, 3, j])
        sc = cluster_ci(delta, m.stratum, [20261212, 3, j])
        rows.append(dict(controller=name, n_pairs=tc["n_pairs"], n_traces=tc["n_clusters"],
                         delta_mean=tc["mean"], ci_low=tc["ci_low"], ci_high=tc["ci_high"],
                         source_ci_low=sc["ci_low"], source_ci_high=sc["ci_high"],
                         **{f"non_superiority_{m}": bool(tc["ci_low"] > -m) for m in MARGINS},
                         **{f"equivalence_{m}": bool(tc["ci_low"] > -m and tc["ci_high"] < m) for m in MARGINS}))
    df = pd.DataFrame(rows)
    return df, {"n_primary": int(len(df)),
                **{f"non_superiority_{m}": int(df[f"non_superiority_{m}"].sum()) for m in MARGINS},
                **{f"equivalence_{m}": int(df[f"equivalence_{m}"].sum()) for m in MARGINS},
                "ci_below_zero (controller better)": int((df.ci_high < 0).sum()),
                "ci_above_zero (controller worse)": int((df.ci_low > 0).sum()),
                "largest_compatible_improvement": float(-df.ci_low.min()),
                "delta_range": [float(df.delta_mean.min()), float(df.delta_mean.max())],
                "supported": bool(df[f"non_superiority_{DELTA}"].all())}


def ic4(pool, k=4):
    pol = pd.read_csv(RAW / "policy.csv")
    pol = pol[pol.policy.isin(POOL_POLICIES[pool])]
    piv = pol.pivot_table(index=["trace", "cap_frac"], columns="policy", values="miss_ratio")
    glob = piv.mean().idxmin()
    per_trace_policy = piv.groupby(level="trace").mean().idxmin(axis=1)
    d = state_aware(pool, 0.0).set_index(["trace", "cap_frac"])
    rows = []
    for (t, cf), r in piv.iterrows():
        oracle = float(d.loc[(t, cf), "independent_miss_ratio"])
        g_mr, t_mr, p_mr = r[glob], r[per_trace_policy[t]], r.min()
        rows.append(dict(trace=t, cap_frac=cf, stratum=d.loc[(t, cf), "stratum"],
                         T=g_mr - t_mr, P=t_mr - p_mr, S=p_mr - oracle, total=g_mr - oracle))
    f = pd.DataFrame(rows)
    out = {"global_best_static": glob}
    for comp in ("total", "T", "P", "S"):
        out[comp] = cluster_ci(f[comp], f.trace, [20261212, k, ord(comp[0])])
    out["T_minus_S"] = both(f["T"] - f["S"], f, [20261212, k])
    tot = out["total"]["mean"]
    out["shares_pct"] = {c: (100 * out[c]["mean"] / tot if tot else None) for c in ("T", "P", "S")}
    out["supported"] = bool(out["T_minus_S"]["trace_cluster"]["ci_low"] > 0)
    return out


def ic5(pool):
    p3 = pd.read_csv(RAW / "p3_control.csv")
    p3 = p3[(p3.pool == pool) & np.isclose(p3.cost_frac, 0.0)]
    gain = p3.best_static_miss_ratio - p3.independent_miss_ratio
    share = float((gain >= DELTA).mean())
    return {"n_control_pairs": int(len(p3)), "n_ge_delta": int((gain >= DELTA).sum()),
            "share_ge_delta": share, "max_gain": float(gain.max()), "mean_gain": float(gain.mean()),
            "supported": bool(share <= 0.05)}


def iw(k=7):
    w = pd.read_csv(RAW / "wakman.csv")
    out = {}
    for name, col in (("vs_S3FIFO", "mr_s3fifo"), ("vs_LRU", "mr_lru")):
        delta = w.mr_wak_live - w[col]
        r = both(delta, w, [20261212, k, len(out)])
        r["counts"] = {"wak_worse": int((delta > 0).sum()), "wak_better": int((delta < 0).sum()),
                       "tied": int((delta == 0).sum())}
        out[name] = r
    tc = out["vs_S3FIFO"]["trace_cluster"]
    out["IWb_no_material_gain"] = {str(m): bool(tc["ci_low"] > -m) for m in MARGINS}
    out["IWa_reliably_worse"] = bool(tc["ci_low"] > 0)
    warm = w.mr_wakwarm_live - w.mr_s3fifo
    out["warm_shadows_vs_S3FIFO"] = cluster_ci(warm, w.trace, [20261212, k, 9])
    out["live_minus_replay"] = cluster_ci(w.mr_wak_live - w.mr_wak_replay, w.trace, [20261212, k, 10])
    out["pairs_never_s3fifo"] = int((w.wak_windows_s3fifo == 0).sum())
    out["mean_mr"] = {"LRU": float(w.mr_lru.mean()), "S3-FIFO": float(w.mr_s3fifo.mean()),
                      "WAKMan_live": float(w.mr_wak_live.mean())}
    out["supported"] = out["IWb_no_material_gain"][str(DELTA)]
    return out


PA_STATIC = ["lru", "lfu", "arc", "s3fifo", "sieve", "wtinyLFU"]


def naive_ci(values, seed):
    v = np.asarray(values, float)
    rng = np.random.default_rng(seed)
    boot = v[rng.integers(0, len(v), size=(B, len(v)))].mean(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return dict(mean=float(v.mean()), ci_low=float(lo), ci_high=float(hi), n=int(len(v)))


def verdict(ci, claim_negative=True):
    if ci["ci_high"] < 0:
        return "supported" if claim_negative else "reversed"
    if ci["ci_low"] > 0:
        return "reversed" if claim_negative else "supported"
    return "not shown"


def pa():
    d = pd.read_csv(RAW / "libcachesim_pa.csv")
    piv = d.pivot_table(index=["trace", "cap_frac"], columns="algo", values="eval_mr").dropna(
        subset=PA_STATIC + ["lecar", "cacheus"]).reset_index()
    man = pd.read_csv(RES / "manifest.csv")
    piv["stratum"] = piv.trace.map(dict(zip(man.trace, man.family)))
    out = {"n_pairs": int(len(piv)), "n_traces": int(piv.trace.nunique())}
    glob = piv[PA_STATIC].mean().idxmin()
    out["global_best_static"] = glob
    out["mean_mr"] = {a: float(piv[a].mean()) for a in PA_STATIC + ["lecar", "cacheus"] + [x for x in ("sr_lru", "cr_lfu") if x in piv]}
    out["PA1_naive_vs_LRU"] = {}
    for k, s_ in enumerate(("lecar", "cacheus")):
        ci = naive_ci(piv[s_] - piv.lru, [20261212, 40, k])
        out["PA1_naive_vs_LRU"][s_] = {**ci, "claim_beats_LRU": verdict(ci)}
    e = piv.lecar - piv[["lru", "lfu"]].min(axis=1)
    ci = both(e, piv, [20261212, 41])
    out["PA2_lecar_vs_best_expert"] = {**ci, "naive_pair": naive_ci(e, [20261212, 41, 1]),
                                      "verdict": verdict(ci["trace_cluster"])}
    if {"sr_lru", "cr_lfu"} <= set(piv.columns):
        sub = piv.dropna(subset=["sr_lru", "cr_lfu"])
        e2 = sub.cacheus - sub[["sr_lru", "cr_lfu"]].min(axis=1)
        out["PA2_cacheus_vs_best_expert_descriptive"] = {
            **both(e2, sub, [20261212, 42]), "n_pairs_with_both_experts": int(len(sub)),
            "note": "sr_lru from the expert build crashed (SIGSEGV) on some pairs; those pairs are excluded",
            "verdict": verdict(cluster_ci(e2, sub.trace, [20261212, 42]))}
    out["PA3_vs_global_best_static"] = {}
    for k, s_ in enumerate(("lecar", "cacheus")):
        ci = both(piv[s_] - piv[glob], piv, [20261212, 43, k])
        out["PA3_vs_global_best_static"][s_] = {**ci, "naive_pair": naive_ci(piv[s_] - piv[glob], [20261212, 43, k, 1]),
                                                "verdict": verdict(ci["trace_cluster"])}
    small = piv[np.isclose(piv.cap_frac.astype(float), 0.01)]
    ci = cluster_ci(small.lecar - small.arc, small.trace, [20261212, 44])
    out["PA4_small_cache_lecar_vs_arc"] = {"trace_cluster": ci,
                                           "naive_pair": naive_ci(small.lecar - small.arc, [20261212, 44, 1]),
                                           "verdict": verdict(ci)}
    naive_ok = {s_: out["PA1_naive_vs_LRU"][s_]["claim_beats_LRU"] == "supported" for s_ in ("lecar", "cacheus")}
    out["reversal"] = {
        "lecar": bool(naive_ok["lecar"] and any(v == "reversed" for v in (
            out["PA2_lecar_vs_best_expert"]["verdict"], out["PA3_vs_global_best_static"]["lecar"]["verdict"],
            out["PA4_small_cache_lecar_vs_arc"]["verdict"]))),
        "cacheus": bool(naive_ok["cacheus"] and out["PA3_vs_global_best_static"]["cacheus"]["verdict"] == "reversed")}
    return out


def main():
    man = pd.read_csv(RES / "manifest.csv")
    DOMAIN.update(dict(zip(man.trace, man.domain)))
    s = {"status": "pre-specified (PREREG_INDEPENDENT_SOURCE2.md, commit 98732a0); not blind to expected directions",
         "source": "ITA web logs (WorldCup98, NASA, ClarkNet, Saskatchewan, Calgary) + Azure Functions blob trace 2020; "
                   "not in the CMU PDL collection or UMass",
         "corpus": {"n_traces": int(len(man)), "sources": man.family.value_counts().to_dict(),
                    "domains": man.domain.value_counts().to_dict(), "refs_total": int(man.refs.sum()),
                    "refs_median": float(man.refs.median()), "wss_median": float(man.wss.median())}}
    s["KC1_live_vs_replay_modern5"] = ic1("modern5", 0.0)
    s["KC2_beam_gain_modern5"] = ic2("modern5", 0.0)
    df3, s3 = ic3()
    df3.to_csv(RES / "kc3_controllers.csv", index=False)
    s["KC3_controllers_modern6_candidates"] = s3
    s["KC4_decomposition_modern5"] = ic4("modern5")
    s["KC5_p3_control_modern5"] = ic5("modern5")
    s["KW_wakman"] = iw()
    s["PA_published_adaptive"] = pa()
    s["secondary"] = {"KC1_modern6": ic1("modern6", 0.0, k=11), "KC2_modern6": ic2("modern6", 0.0, k=12),
                      "KC4_modern6": ic4("modern6", k=14), "KC5_modern6": ic5("modern6"),
                      "beam_vs_replay_modern5": beam_vs_replay("modern5"),
                      "beam_vs_replay_modern6": beam_vs_replay("modern6", k=16),
                      "KC1_modern5_beta1": ic1("modern5", 1.0, k=21), "KC2_modern5_beta1": ic2("modern5", 1.0, k=22)}
    sa = state_aware("modern5", 0.0)
    dom = sa.trace.map(DOMAIN)
    s["by_domain_modern5_beta0_descriptive"] = {
        dname: {"n_pairs": int((dom == dname).sum()),
                "live_minus_replay": cluster_ci((sa.independent_live_miss_ratio - sa.independent_miss_ratio)[dom == dname],
                                                sa.trace[dom == dname], [20261212, 31]),
                "beam_gain": cluster_ci(sa.stateaware_gain_vs_best_static[dom == dname], sa.trace[dom == dname], [20261212, 32]),
                "beam_minus_replay": cluster_ci((sa.stateaware_objective_ratio - sa.independent_miss_ratio)[dom == dname],
                                                sa.trace[dom == dname], [20261212, 33])}
        for dname in sorted(dom.unique())}
    s["by_source_modern5_beta0"] = (
        sa.assign(live_minus_replay=sa.independent_live_miss_ratio - sa.independent_miss_ratio)
        .groupby("stratum")[["stateaware_gain_vs_best_static", "live_minus_replay", "best_static_miss_ratio"]]
        .mean().round(6).to_dict(orient="index"))
    (RES / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    print(json.dumps({k: v.get("supported") for k, v in s.items()
                      if isinstance(v, dict) and "supported" in v}, indent=2))
    print(json.dumps(s["PA_published_adaptive"]["reversal"]))


if __name__ == "__main__":
    main()
