#!/usr/bin/env python3
"""Analyses of the F1 frozen rerun (PLAN_FROZEN_RUN.md, "Analyses"), modern5 only.

Estimators, bootstrap (B = 10,000) and seeds are the original ones, imported from
reproduction/holdout/analyze_holdout.py; only the input/output paths and the pool change.
Adds: margin sensitivity (delta = 0.02, 0.01, 0.005), per-source replay error, and a
row-level reproducibility check against results/lcs_primary/holdout (modern5).
Follow-ups (C1, C1 broadening, C3) run the original analysis code with paths swapped.
Writes results/frozen/holdout/summary.json and results/frozen/{c1,c1_broaden,c3}/summary*.json.
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FZ = ROOT / "results/frozen"
POOL = "modern5"
DELTAS = (0.02, 0.01, 0.005)


def load(path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_src(path, subs, argv):
    src = path.read_text()
    for a, b in subs:
        assert a in src, (path, a)
        src = src.replace(a, b)
    old = sys.argv
    sys.argv = argv
    exec(compile(src, str(path), "exec"), {"__name__": "__main__", "__file__": str(path)})
    sys.argv = old


def holdout():
    A = load(ROOT / "reproduction/holdout/analyze_holdout.py")
    A.RAW = A.OUT = FZ / "holdout"
    A.POOL_POLICIES[POOL] = ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]
    man = pd.read_csv(ROOT / "results/holdout/manifest.csv")
    s = {"pool": POOL, "corpus": {"n_traces": int(len(man)), "strata": man.stratum.value_counts().to_dict()}}

    s["HC1_live_vs_replay"] = A.hc1(POOL, 0.0)
    s["HC2_beam_gain"] = A.hc2(POOL, 0.0)
    df3, s["HC3_controllers"] = A.hc3("controllers_modern5.csv")
    df3.to_csv(A.OUT / "hc3_controllers_modern5.csv", index=False)
    p = df3[df3.group == "primary"]
    s["HC3_controllers"]["delta_range"] = [float(p.delta_mean.min()), float(p.delta_mean.max())]
    s["HC4_decomposition"] = A.hc4(POOL)
    p3 = pd.read_csv(A.RAW / "p3_control.csv")
    p3 = p3[(p3.pool == POOL) & np.isclose(p3.cost_frac, 0.0)]
    g5 = p3.best_static_miss_ratio - p3.independent_miss_ratio
    s["HC5_p3_control"] = {"n_control_pairs": int(len(p3)), "n_ge_delta": int((g5 >= 0.02).sum()),
                           "share_ge_delta": float((g5 >= 0.02).mean()), "max_gain": float(g5.max()),
                           "mean_gain": float(g5.mean()), "supported": bool((g5 >= 0.02).mean() <= 0.05)}
    s["S2_beta1"] = {"HC1": A.hc1(POOL, 1.0), "HC2": A.hc2(POOL, 1.0)}

    # Margin sensitivity: same statistics, decision rules evaluated at each margin.
    d = A.state_aware(POOL, 0.0)
    live_err = d.independent_live_miss_ratio - d.independent_miss_ratio
    replay_gain = d.best_static_miss_ratio - d.independent_miss_ratio
    hc2_hi = s["HC2_beam_gain"]["trace_cluster"]["ci_high"]
    sens = {}
    for m in DELTAS:
        sens[str(m)] = {
            "pairs_abs_live_minus_replay_ge": int((live_err.abs() >= m).sum()),
            "pairs_replay_gain_ge": int((replay_gain >= m).sum()),
            "pairs_beam_gain_ge": int((d.stateaware_gain_vs_best_static >= m).sum()),
            "HC2_supported": bool(hc2_hi < m),
            "HC3_non_superior": int((p.ci_low > -m).sum()),
            "HC5_p3_pairs_ge": int((g5 >= m).sum()),
            "HC5_supported": bool((g5 >= m).mean() <= 0.05),
        }
    s["margin_sensitivity"] = sens

    # Per-source replay error (stratum = trace source).
    d = d.assign(live_minus_replay=live_err, replay_gain=replay_gain)
    s["per_source"] = (d.groupby("stratum")
                       .agg(n_pairs=("trace", "size"), live_minus_replay_mean=("live_minus_replay", "mean"),
                            live_minus_replay_max=("live_minus_replay", "max"),
                            replay_gain_mean=("replay_gain", "mean"),
                            beam_gain_mean=("stateaware_gain_vs_best_static", "mean"))
                       .round(6).to_dict(orient="index"))
    for c in ("best_static_miss_ratio", "independent_miss_ratio", "independent_live_miss_ratio",
              "stateaware_miss_ratio"):
        s.setdefault("means", {})[c] = float(d[c].mean())

    # Reproducibility: frozen vs earlier lcs_primary modern5 rows, same keys.
    cols = ["best_static_miss_ratio", "independent_miss_ratio", "independent_live_miss_ratio",
            "stateaware_miss_ratio"]
    key = ["trace", "cap_frac", "cost_frac"]
    old = pd.read_csv(ROOT / "results/lcs_primary/holdout/state_aware.csv")
    new = pd.read_csv(A.RAW / "state_aware.csv")
    sel = lambda f: f[(f.pool == POOL) & (f.beam_width == 4)][key + cols]
    mm = sel(new).merge(sel(old), on=key, suffixes=("", "_old"))
    s["reproducibility_vs_lcs_primary"] = {
        "rows_compared": int(len(mm)),
        "max_abs_diff": {c: float((mm[c] - mm[c + "_old"]).abs().max()) for c in cols}}

    (A.OUT / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    return s


def followups():
    c1 = load(ROOT / "reproduction/c1_published_switching/analyze_c1.py")
    c1.OUT = FZ / "c1"
    c1.main()
    run_src(ROOT / "reproduction/c1_broaden/analyze_broaden.py",
            [('ROOT / "results/c1_broaden"', 'ROOT / "results/frozen/c1_broaden"'),
             ('results/c1_published_switching/pairs.csv', 'results/frozen/c1/pairs.csv')], ["analyze_broaden.py"])
    run_src(ROOT / "reproduction/c3_ghost_migration/analyze_c3.py",
            [("results/c3_ghost_migration/pairs/", "results/frozen/c3/pairs/"),
             ("results/holdout/raw/pairs/", "results/frozen/holdout/pairs/"),
             ("results/c3_ghost_migration/summary", "results/frozen/c3/summary")], ["analyze_c3.py", POOL])


if __name__ == "__main__":
    s = holdout()
    print(json.dumps({k: (v.get("supported") if isinstance(v, dict) and "supported" in v else None)
                      for k, v in s.items() if k.startswith("HC")}, indent=1))
    print(json.dumps(s["margin_sensitivity"], indent=1))
    print(json.dumps(s["reproducibility_vs_lcs_primary"], indent=1))
    print("=" * 30, "FOLLOW-UPS")
    followups()
