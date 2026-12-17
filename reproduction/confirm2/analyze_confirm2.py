#!/usr/bin/env python3
"""Pre-specified analysis of the second confirmatory study (PREREG_CONFIRMATION2.md, Sec. 3-5).
Estimators imported from reproduction/holdout/analyze_holdout.py. Writes results/confirm2/summary.json."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results/confirm2"
spec = importlib.util.spec_from_file_location("ah", ROOT / "reproduction/holdout/analyze_holdout.py")
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
A.RAW = A.OUT = RES
A.POOL_POLICIES["modern5"] = ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]
BASE, DELTA, SHARE_RULE = 20261214, 0.02, 0.05


def share(pool, delta, k):
    d = A.state_aware(pool, 0.0)
    e = d.independent_live_miss_ratio - d.independent_miss_ratio
    f = (e.abs() >= delta - 1e-12).astype(float)
    r = A.both(f, d, [BASE, k])
    r.update(n_pairs=int(f.sum()), n_total=int(len(f)), live_worse=int((e >= delta - 1e-12).sum()),
             live_better=int((e <= -delta + 1e-12).sum()), n_traces=int(d[f > 0].trace.nunique()),
             max_abs=float(e.abs().max()), by_stratum={s: [int(x.sum()), int(len(x))] for s, x in f.groupby(d.stratum)},
             stratum_equal_weight_share=float(f.groupby(d.stratum).mean().mean()))
    return r


def ci(v, d, k):
    return A.both(v, d, [BASE, k])


def main():
    s = {}
    man = pd.read_csv(RES / "manifest.csv")
    s["corpus"] = {"n_traces": len(man), "strata": man.stratum.value_counts().to_dict(),
                   "refs_total": int(man.refs.sum()), "wss_median": float(man.wss.median())}
    d = A.state_aware("modern5", 0.0)
    assert len(d) == 3 * len(man)
    r = share("modern5", DELTA, 1)
    r["supported"] = bool(r["trace_cluster"]["ci_low"] > SHARE_RULE)
    s["CC1_share_material_error"] = r
    e = d.independent_live_miss_ratio - d.independent_miss_ratio
    r = ci(e, d, 2)
    r["counts"] = {"live_worse": int((e > 0).sum()), "live_better": int((e < 0).sum()), "tied": int((e == 0).sum())}
    r["supported"] = bool(r["trace_cluster"]["ci_low"] > 0)
    s["CC2_mean_error_positive"] = r
    g = d.stateaware_gain_vs_best_static
    r = ci(g, d, 3)
    r.update(pairs_ge_delta=int((g >= DELTA).sum()), max_gain=float(g.max()))
    r["supported"] = bool(r["trace_cluster"]["ci_high"] < DELTA)
    s["CC3_beam_gain_small"] = r
    df, r = A.hc3("controllers_modern5.csv")
    df.to_csv(RES / "cc4_controllers.csv", index=False)
    p = df[df.group == "primary"]
    r["delta_range"] = [float(p.delta_mean.min()), float(p.delta_mean.max())]
    s["CC4_controllers"] = r
    s["CC5_static_over_switching"] = A.hc4("modern5")
    p3 = pd.read_csv(RES / "p3_control.csv")
    c = p3.best_static_miss_ratio - p3.independent_miss_ratio
    s["CC6_p3"] = {"n": len(c), "n_ge_delta": int((c >= DELTA).sum()), "max": float(c.max()),
                   "supported": bool((c >= DELTA).mean() <= 0.05)}
    w = pd.read_csv(RES / "wakman.csv")
    a, b = ci(w.mr_wak_live - w.mr_lru, w, 7), ci(w.mr_wak_live - w.mr_s3fifo, w, 8)
    s["CC7_wakman"] = {"minus_lru": a, "minus_s3fifo": b,
                       "supported": bool(a["trace_cluster"]["ci_high"] < 0 and b["trace_cluster"]["ci_low"] > 0)}
    ls = d.independent_live_miss_ratio - d.best_static_miss_ratio
    s["secondary"] = {
        "live_minus_best_static": ci(ls, d, 9),
        "beam_minus_replay": ci(d.stateaware_miss_ratio - d.independent_miss_ratio, d, 10),
        "share_at_0.01": share("modern5", 0.01, 11), "share_at_0.005": share("modern5", 0.005, 12),
        "share_modern6": share("modern6", DELTA, 13),
        "beta1_mean_error": A.hc1("modern5", 1.0), "modern6_mean_error": A.hc1("modern6", 0.0),
        "modern6_beam_gain": A.hc2("modern6", 0.0),
        "replay_verdict": {"replay_gain_ge_delta": int((d.best_static_miss_ratio - d.independent_miss_ratio >= DELTA).sum()),
                           "of_these_live_gain_lt_delta": int(((d.best_static_miss_ratio - d.independent_miss_ratio >= DELTA)
                                                              & (-ls < DELTA)).sum())},
        "means": {k: float(d[k].mean()) for k in ("best_static_miss_ratio", "independent_miss_ratio",
                                                 "independent_live_miss_ratio", "stateaware_miss_ratio")}}
    (RES / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    for k, v in s.items():
        if k.startswith("CC"):
            print(k, "MET" if v["supported"] else "NOT MET")


if __name__ == "__main__":
    main()
