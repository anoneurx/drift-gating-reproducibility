"""EXPLORATORY (2026-12-11, supervisor point 2): CAR- and LFU-A-free (modern5) values for the
case-study (88-trace, 264-pair, W=50,000) claims that the main text reports for controller6/modern6.

modern5 = {LRU, 2Q, S3-FIFO, ARC, SIEVE}. Static miss ratios come from the modern6 rows of
results/raw/policy_pool_static.csv with CAR dropped; the beta=0 independent-replay oracle, its live
execution and the B=4 state-aware beam come from results/raw/state_aware_modern5.csv.
Intervals: headroom_bootstrap.cluster_ci (3,000 family-cluster resamples, base seed 20261201), as in
audit_headroom.py. Output: results/reproduced_statistics/casestudy_modern5.json."""
import json, sys
from collections import defaultdict
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; RAW = ROOT / "results/raw"
sys.path.insert(0, str(HERE))
from headroom_bootstrap import cluster_ci  # noqa: E402

M5 = ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]
st = pd.read_csv(RAW / "policy_pool_static.csv")
st = st[(st.pool == "modern6") & st.policy.isin(M5)].copy()
sa = pd.read_csv(RAW / "state_aware_modern5.csv")
sa = sa[(sa.pool == "modern5") & (sa.beam_width == 4)]
sa0 = sa[sa.cost_frac == 0].set_index(["trace", "cap_frac"])
sa1 = sa[sa.cost_frac == 1].set_index(["trace", "cap_frac"])
assert len(sa0) == 264 and len(sa1) == 264

means = st.groupby("policy").miss_ratio.mean().sort_values()
gpol = str(means.index[0])
tm = st.groupby(["trace", "policy"]).miss_ratio.mean().reset_index()
tpol = tm.loc[tm.groupby("trace").miss_ratio.idxmin()].set_index("trace").policy
lk = st.set_index(["trace", "cap_frac", "policy"]).miss_ratio
pairs = st[["trace", "cap_frac", "family"]].drop_duplicates()
comp = {k: defaultdict(list) for k in ("total", "global_to_trace", "trace_to_pair", "pair_to_oracle",
                                       "live_minus_replay", "beam_gain_b0", "beam_gain_b1", "beam_minus_replay")}
cnt = {"live_worse": 0, "live_better": 0, "tied": 0, "beam_pairs_ge_0.02": 0, "pair_static_mismatch": 0}
for _, p in pairs.iterrows():
    t, c, f = p.trace, p.cap_frac, p.family
    v = {q: float(lk.loc[(t, c, q)]) for q in M5}
    g, tr, pr = v[gpol], v[tpol[t]], min(v.values())
    r0, r1 = sa0.loc[(t, c)], sa1.loc[(t, c)]
    if abs(pr - float(r0.best_static_miss_ratio)) > 1e-6: cnt["pair_static_mismatch"] += 1
    orc = float(r0.independent_miss_ratio)
    comp["total"][f].append(g - orc); comp["global_to_trace"][f].append(g - tr)
    comp["trace_to_pair"][f].append(tr - pr); comp["pair_to_oracle"][f].append(pr - orc)
    d = float(r0.independent_live_miss_ratio) - orc
    comp["live_minus_replay"][f].append(d)
    cnt["live_worse" if d > 0 else "live_better" if d < 0 else "tied"] += 1
    comp["beam_gain_b0"][f].append(float(r0.stateaware_gain_vs_best_static))
    comp["beam_gain_b1"][f].append(float(r1.stateaware_gain_vs_best_static))
    comp["beam_minus_replay"][f].append(float(r0.stateaware_miss_ratio) - orc)
    if float(r0.stateaware_gain_vs_best_static) >= 0.02: cnt["beam_pairs_ge_0.02"] += 1
out = {"label": "exploratory; case study, modern5 (CAR- and LFU-A-free)", "n_pairs": int(len(pairs)),
       "n_families": int(pairs.family.nunique()), "global_best_static": gpol,
       "global_best_static_mean": float(means.iloc[0]), "counts": cnt}
for k, cl in comp.items():
    pt, lo, hi = cluster_ci(cl, ("casestudy_modern5", k))
    out[k] = {"mean": pt, "ci_low": lo, "ci_high": hi}
tot = out["total"]["mean"]
for k in ("global_to_trace", "trace_to_pair", "pair_to_oracle"):
    out[k]["share_pct"] = 100 * out[k]["mean"] / tot
dst = ROOT / "results/reproduced_statistics/casestudy_modern5.json"
dst.write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
