#!/usr/bin/env python3
"""Hand-cited case-study numbers (P2, P6, corpus skew, pair counts) from the state-aware and live files.
Usage: case_study_numbers.py [RAW_DIR] (default results/raw). Writes results/reproduced_statistics/case_study_numbers.json
only for the default directory."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results/raw"
EPS = 1e-12

def ci(x, v):
    g = [a.values for _, a in x.groupby("family")[v]]; r = np.random.default_rng(20261201)
    s = np.array([a.sum() for a in g]); c = np.array([len(a) for a in g]); i = r.integers(0, len(g), (3000, len(g)))
    m = s[i].sum(1) / c[i].sum(1)
    return [round(float(q), 5) for q in (x[v].mean(), *np.percentile(m, [2.5, 97.5]))]

def groups(x, v):
    h = x.assign(k=x[v] >= 0.02).groupby(["family", "cap_frac"]).k.mean()
    return [f"{a}@{b:g}" for (a, b), q in h.items() if q >= 2 / 3]

out = {}
d = pd.concat([pd.read_csv(RAW / f) for f in ("state_aware.csv", "state_aware_modern5.csv", "state_aware_modern6.csv")])
d["err"] = d.independent_live_miss_ratio - d.independent_miss_ratio
d["live_vs_static"] = d.independent_live_miss_ratio - d.best_static_miss_ratio
for pool in ("controller6", "modern6", "modern5", "all21"):
    for beta in (0, 1):
        for B in (1, 4):
            x = d[(d.pool == pool) & (d.cost_frac == beta) & (d.beam_width == B)]
            g = "stateaware_gain_vs_best_static"; i = x[g].idxmax(); top = x.loc[[i]].sort_values(g).iloc[-1]
            top = x.sort_values(g).iloc[-1]
            r = dict(n=len(x), gain=ci(x, g), gain_pairs_ge_002=int((x[g] >= .02).sum()), groups_ge_002=groups(x, g),
                     positive=int((x[g] > EPS).sum()), max_gain=[round(float(top[g]), 4), top.trace, float(top.cap_frac)],
                     mean_mr=dict(replay=round(x.independent_miss_ratio.mean(), 5), live=round(x.independent_live_miss_ratio.mean(), 5),
                                  static=round(x.best_static_miss_ratio.mean(), 5), beam=round(x.stateaware_miss_ratio.mean(), 5)))
            if B == 4:
                r.update(live_minus_replay=ci(x, "err"), live_worse=int((x.err > EPS).sum()), live_better=int((x.err < -EPS).sum()),
                         pairs_abs_err_ge_002=int((x.err.abs() >= .02).sum()), live_minus_static=ci(x, "live_vs_static"),
                         max_err=round(float(x.err.max()), 4), min_err=round(float(x.err.min()), 4))
            out[f"{pool}_b{beta}_B{B}"] = r
x = d[(d.pool == "controller6") & (d.beam_width == 4)]
k = x.source == "instrumented_program"
out["corpus_skew"] = {n: {f"b{b}": ci(x[m & (x.cost_frac == b)], "stateaware_gain_vs_best_static") for b in (0, 1)}
                      for n, m in (("all", k | ~k), ("non_kernel", ~k), ("kernel", k))}
w = d[(d.pool == "controller6")].pivot_table(index=["trace", "cap_frac"], columns=["cost_frac", "beam_width"], values="stateaware_objective_ratio")
out["B4_beats_B1"] = {f"b{b}": int((w[(b, 4)] < w[(b, 1)] - EPS).sum()) for b in (0, 1)}
a = d[(d.pool == "all21") & (d.beam_width == 4) & (d.cost_frac == 0)]
u = a[a.err > EPS]; im = u.independent_live_miss_ratio - u.stateaware_miss_ratio
out["all21_live_worse_subset"] = dict(n=len(u), beam_improves=int((im > EPS).sum()), mean=round(float(im.mean()), 4))
c = a[a.C > 1]; out["all21_excluding_C1"] = {f"b{b}": dict(gain=ci(q, "stateaware_gain_vs_best_static"), pairs=int((q.stateaware_gain_vs_best_static >= .02).sum()))
    for b in (0, 1) for q in [d[(d.pool == "all21") & (d.beam_width == 4) & (d.cost_frac == b) & (d.C > 1)]]}
out["all21_C1_gains"] = {f"{r.trace}@{r.cap_frac}": round(r.stateaware_gain_vs_best_static, 4) for r in a[a.C == 1].itertuples()}
l = pd.read_csv(RAW / "live_oracle.csv"); out["live_oracle_columns"] = list(l.columns)
l0 = l[l.cost_frac == 0]; e = l0.live_total_miss - l0.independent_total_miss
out["extra_misses"] = dict(total=int(e.sum()), switches=int(l0.independent_switches.sum()), per_switch_pooled=round(float(e.sum() / l0.independent_switches.sum()), 1),
    worse=int((e > 0).sum()), better=int((e < 0).sum()), tied=int((e == 0).sum()))
for col in l0.columns:
    if "per" in col or "penalty" in col: out["extra_misses"][col] = round(float(l0[col].astype(float).mean()), 2)
if len(sys.argv) == 1:
    (ROOT / "results/reproduced_statistics/case_study_numbers.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=None if len(sys.argv) > 2 else 1))
