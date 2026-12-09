#!/usr/bin/env python3
"""Pre-registered analysis of the held-out corpus (PREREGISTRATION_HOLDOUT.md, Sections 3-5).

Cluster = trace (3 capacities each); sensitivity cluster = stratum.
Percentile bootstrap, B = 10,000, numpy default_rng([20261210, k]); for HC3 the
per-controller seed is [20261210, 3, j] (j = index in the 17-controller list).
Writes results/holdout/summary.json and results/holdout/hc3_controllers.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results/holdout/raw"
OUT = ROOT / "results/holdout"
B = 10_000
DELTA = 0.02
PRIMARY = ["ADWIN-high", "ADWIN-low", "ADWIN-med", "CUSUM-high", "CUSUM-low", "CUSUM-med",
           "ContShadow", "OracleTrig", "PH-high", "PH-low", "PH-med", "Periodic-high",
           "Periodic-low", "Periodic-med", "Random-high", "Random-low", "Random-med"]
POSTHOC = ["Bandit-EpsGreedy", "Bandit-UCB", "CACHEUS-EW", "LeCaR-EW"]
POOL_POLICIES = {"modern6": ["LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"],
                 "controller6": ["LRU", "LFU-A", "2Q", "MRU", "S3-FIFO", "ARC"]}


def cluster_ci(values, clusters, seed):
    """Pair-weighted mean and percentile CI, resampling clusters."""
    df = pd.DataFrame({"v": np.asarray(values, float), "c": np.asarray(clusters)})
    g = df.groupby("c").v.agg(["sum", "count"])
    sums, cnts = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(B, len(g)))
    boot = sums[idx].sum(1) / cnts[idx].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return dict(mean=float(df.v.mean()), ci_low=float(lo), ci_high=float(hi),
                n_pairs=int(len(df)), n_clusters=int(len(g)))


def both(values, frame, seed):
    return {"trace_cluster": cluster_ci(values, frame["trace"], seed),
            "stratum_cluster_sensitivity": cluster_ci(values, frame["stratum"], seed)}


def state_aware(pool, beta):
    sa = pd.read_csv(RAW / "state_aware.csv")
    return sa[(sa.pool == pool) & (sa.beam_width == 4) & np.isclose(sa.cost_frac, beta)].copy()


def hc1(pool, beta, k=1):
    d = state_aware(pool, beta)
    diff = d.independent_live_miss_ratio - d.independent_miss_ratio
    r = both(diff, d, [20261210, k])
    r["counts"] = {"live_worse": int((diff > 0).sum()), "live_better": int((diff < 0).sum()),
                   "tied": int((diff == 0).sum())}
    tc = r["trace_cluster"]
    r["supported"] = bool(tc["ci_low"] > 0 or tc["ci_high"] < 0)
    return r


def hc2(pool, beta, k=2):
    d = state_aware(pool, beta)
    g = d.stateaware_gain_vs_best_static
    r = both(g, d, [20261210, k])
    r["pairs_ge_delta"] = int((g >= DELTA).sum())
    r["supported"] = bool(r["trace_cluster"]["ci_high"] < DELTA)
    return r


def hc3(ctrl_file):
    c = pd.read_csv(RAW / ctrl_file)
    s3 = c[c.controller == "S3-FIFO"][["trace", "cap_frac", "miss_ratio"]].rename(columns={"miss_ratio": "s3"})
    rows = []
    for group, names in (("primary", PRIMARY), ("post_hoc", POSTHOC)):
        for j, name in enumerate(names):
            m = c[c.controller == name].merge(s3, on=["trace", "cap_frac"], validate="one_to_one")
            delta = m.miss_ratio - m.s3
            seed = [20261210, 3, j] if group == "primary" else [20261210, 3, 100 + j]
            tc = cluster_ci(delta, m.trace, seed)
            sc = cluster_ci(delta, m.stratum, seed)
            rows.append(dict(controller=name, group=group, n_pairs=tc["n_pairs"], n_traces=tc["n_clusters"],
                             delta_mean=tc["mean"], ci_low=tc["ci_low"], ci_high=tc["ci_high"],
                             stratum_ci_low=sc["ci_low"], stratum_ci_high=sc["ci_high"],
                             non_superiority=bool(tc["ci_low"] > -DELTA),
                             equivalence=bool(tc["ci_low"] > -DELTA and tc["ci_high"] < DELTA),
                             ci_excludes_zero=bool(tc["ci_low"] > 0 or tc["ci_high"] < 0)))
    df = pd.DataFrame(rows)
    p = df[df.group == "primary"]
    return df, {"n_primary": int(len(p)), "non_superiority": int(p.non_superiority.sum()),
                "equivalence": int(p.equivalence.sum()),
                "ci_below_zero (controller better)": int((p.ci_high < 0).sum()),
                "ci_above_zero (controller worse)": int((p.ci_low > 0).sum()),
                "largest_compatible_improvement": float(-p.ci_low.min()),
                "supported": bool(p.non_superiority.all())}


def hc4(pool, k=4):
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
        out[comp] = cluster_ci(f[comp], f.trace, [20261210, k, ord(comp[0])])
    out["T_minus_S"] = both(f["T"] - f["S"], f, [20261210, k])
    tot = out["total"]["mean"]
    out["shares_pct"] = {c: (100 * out[c]["mean"] / tot if tot else None) for c in ("T", "P", "S")}
    out["supported"] = bool(out["T_minus_S"]["trace_cluster"]["ci_low"] > 0)
    return out


def hc5():
    p3 = pd.read_csv(RAW / "p3_control.csv")
    p3 = p3[(p3.pool == "modern6") & np.isclose(p3.cost_frac, 0.0)]
    gain = p3.best_static_miss_ratio - p3.independent_miss_ratio
    share = float((gain >= DELTA).mean())
    return {"n_control_pairs": int(len(p3)), "n_ge_delta": int((gain >= DELTA).sum()),
            "share_ge_delta": share, "max_gain": float(gain.max()), "mean_gain": float(gain.mean()),
            "supported": bool(share <= 0.05)}


def main():
    man = pd.read_csv(OUT / "manifest.csv")
    summary = {"corpus": {"n_traces": int(len(man)), "strata": man.stratum.value_counts().to_dict(),
                          "refs_total": int(man.refs.sum()), "refs_median": float(man.refs.median()),
                          "wss_median": float(man.wss.median())}}
    summary["HC1_live_vs_replay_modern6"] = hc1("modern6", 0.0)
    summary["HC2_beam_gain_modern6"] = hc2("modern6", 0.0)
    df3, s3 = hc3("controllers_modern6.csv")
    df3.to_csv(OUT / "hc3_controllers.csv", index=False)
    summary["HC3_controllers_modern6"] = s3
    summary["HC4_decomposition_modern6"] = hc4("modern6")
    summary["HC5_p3_control"] = hc5()
    # S1 needs the secondary phase; report "pending" until all its pairs exist (confirmatory code unchanged).
    sa_all = pd.read_csv(RAW / "state_aware.csv")
    n_c6 = int(((sa_all.pool == "controller6") & (sa_all.beam_width == 4) & np.isclose(sa_all.cost_frac, 0)).sum())
    c6_file = RAW / "controllers_controller6.csv"
    n_m6 = len(state_aware("modern6", 0.0))
    if n_c6 == n_m6 and c6_file.exists():
        summary["S1_controller6"] = {"HC1": hc1("controller6", 0.0), "HC2": hc2("controller6", 0.0),
                                     "HC4": hc4("controller6")}
        df3c, s3c = hc3("controllers_controller6.csv")
        df3c.to_csv(OUT / "hc3_controllers_controller6.csv", index=False)
        summary["S1_controller6"]["HC3"] = s3c
    else:
        summary["S1_controller6"] = f"pending: controller6 pairs {n_c6}/{n_m6}"
    summary["S2_beta1_modern6"] = {"HC1": hc1("modern6", 1.0), "HC2": hc2("modern6", 1.0)}
    sa = state_aware("modern6", 0.0)
    summary["S4_by_stratum_modern6_beta0"] = (
        sa.assign(live_minus_replay=sa.independent_live_miss_ratio - sa.independent_miss_ratio)
        .groupby("stratum")[["stateaware_gain_vs_best_static", "live_minus_replay", "best_static_miss_ratio"]]
        .mean().round(6).to_dict(orient="index"))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v.get("supported", v) if isinstance(v, dict) else v
                      for k, v in summary.items() if k.startswith("HC")}, indent=2))


if __name__ == "__main__":
    main()
