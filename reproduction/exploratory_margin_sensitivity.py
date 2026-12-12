#!/usr/bin/env python3
"""EXPLORATORY (added after supervisor review 2026-12-10): every margin-based decision of the held-out,
Redis and object-size studies re-evaluated at delta in {0.02 (registered), 0.01, 0.005}. Uses the stored CIs
and per-pair outputs only; no new simulation. Writes results/exploratory_margin_sensitivity.json."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1]
h = json.load(open(R / "results/lcs_primary/holdout/summary.json"))
rs = json.load(open(R / "results/redis_study/summary.json"))
bz = json.load(open(R / "results/bytesim/summary.json"))
fl = json.load(open(R / "results/bytesim/exploratory_floor.json"))
p3 = pd.read_csv(R / "results/lcs_primary/holdout/p3_control.csv")
rp = pd.read_csv(R / "results/redis_study/pairs.csv")
hc2 = h["HC2_beam_gain_modern6"]["trace_cluster"]["ci_high"]
out = {"label": "exploratory", "deltas": [0.02, 0.01, 0.005], "rows": {}}
g3 = p3.stateaware_gain_vs_best_static if "stateaware_gain_vs_best_static" in p3 else None
p1 = (p3.best_static_miss_ratio - p3.independent_miss_ratio).to_numpy()  # P1 gain on control pairs
for d in out["deltas"]:
    out["rows"][str(d)] = {
        "HC2 beam gain upper CI < d": bool(hc2 < d),
        "HC5 share of control pairs with P1 gain >= d (<=5%)": float((p1 >= d).mean()),
        "RS3 upper CI < d": bool(rs["RS3_gain_best_static_minus_live"]["trace_cluster"]["ci_high"] < d),
        "RS4 share same-policy noise gain >= d (<=5%)": float((rp.noise_gain >= d).mean()),
        "BH2 upper CI < d": bool(bz["BH2_beam_gain_bmr"]["trace_cluster"]["ci_high"] < d),
        "BH2 floored upper CI < d": bool(fl["floored_gain"]["ci_high"] < d),
    }
out["upper_bounds"] = {"HC2": hc2, "RS3": rs["RS3_gain_best_static_minus_live"]["trace_cluster"]["ci_high"],
                       "BH2": bz["BH2_beam_gain_bmr"]["trace_cluster"]["ci_high"], "BH2_floored": fl["floored_gain"]["ci_high"],
                       "HC5_max_P1_gain": float(p1.max()), "RS4_max_noise": float(rp.noise_gain.max())}
(R / "results/exploratory_margin_sensitivity.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=1))
