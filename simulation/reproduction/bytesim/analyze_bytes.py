#!/usr/bin/env python3
"""Analysis for PREREG_ADDENDUM_REALSYSTEM.md section B (BH1, BH2 + descriptive). Writes results/bytesim/summary.json."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("BYTESIM_OUT", ROOT / "results/bytesim"))
DELTA = 0.02
B = 10_000


def boot(v, clusters, seed):
    df = pd.DataFrame({"v": v, "c": clusters})
    g = df.groupby("c").v.agg(["sum", "count"])
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(B, len(g)))
    bs = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return dict(mean=float(np.mean(v)), ci_low=float(lo), ci_high=float(hi), n_pairs=len(v), n_clusters=len(g))


def analyse(d, k0):
    tr, st = d.trace.to_numpy(), d.stratum.to_numpy()
    lr = (d.live - d.replay).to_numpy()
    gain = (d.static_best - d.beam).to_numpy()
    h1 = dict(trace_cluster=boot(lr, tr, [20261210, 8, k0 + 1]),
              stratum_cluster_sensitivity=boot(lr, st, [20261210, 8, k0 + 1, 1]),
              counts=dict(live_worse=int((lr > 0).sum()), live_better=int((lr < 0).sum()), tied=int((lr == 0).sum())))
    h1["supported"] = bool(h1["trace_cluster"]["ci_low"] > 0 or h1["trace_cluster"]["ci_high"] < 0)
    h2 = dict(trace_cluster=boot(gain, tr, [20261210, 8, k0 + 2]),
              stratum_cluster_sensitivity=boot(gain, st, [20261210, 8, k0 + 2, 1]),
              pairs_ge_delta=int((gain >= DELTA).sum()))
    h2["supported"] = bool(h2["trace_cluster"]["ci_high"] < DELTA)
    return h1, h2


def main():
    df = pd.read_csv(OUT / "rows.csv")
    out = {"n_rows": len(df)}
    by = df[df.objective == "byte"].copy()
    ob = df[df.objective == "obj"].copy()
    out["BH1_live_minus_replay_bmr"], out["BH2_beam_gain_bmr"] = analyse(by, 0)
    o1, o2 = analyse(ob, 10)
    out["descriptive"] = dict(
        BH1_on_omr=o1, BH2_on_omr=o2,
        share_best_static_differs_bmr_vs_omr=float((by.best_static_by_bmr != by.best_static_by_omr).mean()),
        best_static_by_bmr=by.best_static_by_bmr.value_counts().to_dict(),
        best_static_by_omr=by.best_static_by_omr.value_counts().to_dict(),
        mean_bmr={c[4:]: float(by[c].mean()) for c in by.columns if c.startswith("bmr_")},
        mean_omr={c[4:]: float(by[c].mean()) for c in by.columns if c.startswith("omr_")},
        mean_replay_live_beam_static_bmr=[float(by.replay.mean()), float(by.live.mean()), float(by.beam.mean()),
                                          float(by.static_best.mean())])
    (OUT / "summary.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: v["supported"] for k, v in out.items() if isinstance(v, dict) and "supported" in v}, indent=1))


if __name__ == "__main__":
    main()
