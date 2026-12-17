#!/usr/bin/env python3
"""Case study and planted v1/v2 with our original vs the libCacheSim-conformant S3-FIFO: same statistics, side by side.
Family-cluster bootstrap (3,000 resamples). conformant_C20 drops the pairs with C < 20, where libCacheSim's S3-FIFO admits
nothing. Writes results/lcs_primary/case_study/compare.json."""
import json
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
OLD, NEW = ROOT / "results/raw", ROOT / "results/lcs_primary/case_study"
PRIMARY = ["ADWIN-high", "ADWIN-low", "ADWIN-med", "CUSUM-high", "CUSUM-low", "CUSUM-med", "ContShadow", "OracleTrig", "PH-high", "PH-low",
           "PH-med", "Periodic-high", "Periodic-low", "Periodic-med", "Random-high", "Random-low", "Random-med"]
POOLS = {"controller6": ["LRU", "LFU-A", "2Q", "MRU", "S3-FIFO", "ARC"], "modern6": ["LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"],
         "modern5": ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]}

def ci(v, f, macro=False):
    g = [x.to_numpy() for _, x in pd.Series(np.asarray(v, float)).groupby(np.asarray(f))]
    s, c = np.array([x.sum() for x in g]), np.array([len(x) for x in g])
    if macro: s, c = s / c, np.ones(len(c))
    i = np.random.default_rng(20261201).integers(0, len(g), (3000, len(g)))
    b = s[i].sum(1) / c[i].sum(1)
    return [round(float(x), 5) for x in (s.sum() / c.sum(), *np.percentile(b, [2.5, 97.5]))]

def stats(d, minC):
    r = {}
    o = pd.read_csv(d / "oracle_summary.csv"); o = o[o.C >= minC]
    for b, x in (("c0", o[o.switch_cost == 0]), ("cC", o[o.switch_cost == o.C])):
        grp = x.assign(k=x.net_gain_vs_best >= .02).groupby(["family", "cap_frac"]).k.mean()
        r[f"H1_{b}"] = dict(pairs=len(x), pairs_ge=int((x.net_gain_vs_best >= .02).sum()), groups_ge=int((grp >= 2 / 3).sum()), groups=len(grp),
                            macro=ci(x.net_gain_vs_best, x.family, True))
    pol = pd.read_csv(d / "oracle_policy.csv"); pol = pol[pol.C >= minC]
    r["static_means"] = pol.groupby("policy").miss_ratio.mean().round(5).sort_values().head(6).to_dict()
    for pool, f in (("controller6", "state_aware.csv"), ("modern6", "state_aware_modern6.csv"), ("modern5", "state_aware_modern5.csv")):
        s = pd.read_csv(d / f); s = s[(s.pool == pool) & (s.beam_width == 4) & (s.C >= minC)]
        a, a1 = s[s.cost_frac == 0], s[s.cost_frac == 1]
        e = a.independent_live_miss_ratio - a.independent_miss_ratio
        q = pol[pol.policy.isin(POOLS[pool])].pivot_table(index=["trace", "family", "cap_frac"], columns="policy", values="miss_ratio")
        gl = q.mean().idxmin(); tp = q.groupby(level="trace").mean().idxmin(axis=1)
        t = pd.Series([q.at[i, gl] - q.at[i, tp[i[0]]] for i in q.index]).mean()
        tot = q[gl].mean() - a.independent_miss_ratio.mean()
        r[pool] = dict(n=len(a), err=ci(e, a.family), err_pairs_ge=int((e.abs() >= .02).sum()), live_minus_static=ci(a.independent_live_miss_ratio - a.best_static_miss_ratio, a.family),
                       gain=ci(a.stateaware_gain_vs_best_static, a.family), gain_pairs_ge=int((a.stateaware_gain_vs_best_static >= .02).sum()), gain_b1=ci(a1.stateaware_gain_vs_best_static, a1.family),
                       beam_minus_replay=ci(a.stateaware_miss_ratio - a.independent_miss_ratio, a.family), global_static=gl, gap=round(float(tot), 5),
                       per_trace_share=round(float(100 * t / tot), 1), switching_share=round(float(100 * (a.best_static_miss_ratio.mean() - a.independent_miss_ratio.mean()) / tot), 1))
    for pool, f in (("controller6", "controllers.csv"), ("modern6", "controllers_modern6.csv")):
        c = pd.read_csv(d / f); c = c[(c.window == 50000) & (c.C >= minC)]; b = c[c.controller == "S3-FIFO"].set_index(["trace", "cap_frac"]).miss_ratio
        L = []
        for n in PRIMARY:
            x = c[c.controller == n]; L.append([*ci(x.miss_ratio.to_numpy() - b.loc[list(zip(x.trace, x.cap_frac))].to_numpy(), x.family, True)])
        L = np.array(L)
        r[f"controllers_{pool}"] = dict(non_superior=int((L[:, 1] > -.02).sum()), equivalent=int(((L[:, 1] > -.02) & (L[:, 2] < .02)).sum()),
                                        delta=[float(L[:, 0].min()), float(L[:, 0].max())], largest_improvement=float(-L[:, 1].min()))
    return r

def main():
    out = {"original": stats(OLD, 0), "original_C20": stats(OLD, 20)}
    if (NEW / "state_aware.csv").exists():
        out.update(conformant=stats(NEW, 0), conformant_C20=stats(NEW, 20))
        (NEW / "compare.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=None if len(out) > 2 else 1))

if __name__ == "__main__": main()
