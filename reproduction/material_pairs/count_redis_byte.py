#!/usr/bin/env python3
"""Pairs with |live - replay| >= 0.02 in the Redis (RS1/RS2) and byte-capacity (BH1) studies.
Reads stored per-pair results only. Writes results/material_pairs/redis_byte_pairs.json."""
import json
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[2]


def row(d):
    return {"n": len(d), "worse_ge_0.02": int((d >= .02).sum()), "better_ge_0.02": int((d <= -.02).sum()),
            "mean": float(d.mean()), "max": float(d.max()), "min": float(d.min())}


r = pd.read_csv(R / "results/redis_study/pairs.csv")
b = pd.read_csv(R / "results/bytesim/rows.csv").set_index("objective")
out = {"redis_live_minus_RA": row(r.live_minus_RA), "redis_live_minus_RB": row(r.live_minus_RB),
       "byte_mr": row((b.live - b.replay)["byte"]), "object_mr_byte_capacity": row((b.live - b.replay)["obj"])}
(R / "results/material_pairs/redis_byte_pairs.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
