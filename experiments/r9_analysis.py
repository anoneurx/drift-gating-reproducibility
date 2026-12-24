"""R9 analysis (docs/PLAN_R9.md, "Outcomes"). Reads results/r9/runs.jsonl (or runs.jsonl.xz), writes results/r9/r9.json.

python -m experiments.r9_analysis
"""
import json
from collections import defaultdict

import numpy as np

from .common import stats
from .common.metadata import REPO

R9 = REPO / "results" / "r9"
SEED = 20261222


def outcomes(o):
    s = np.array(o["samples"], float)
    t, c = s[:, 0] - o["switch"]["t"], s[:, 1]
    r = np.diff(c) / np.diff(t)
    tm = (t[1:] + t[:-1]) / 2
    base = r[(tm >= -6) & (tm < -1)].mean()
    lat = np.array(o["latency"], float)
    lt = lat[:, 0] - o["switch"]["t"]
    near = lat[(lt >= -0.5) & (lt < 0.5), 1] * 1e3
    ref = lat[(lt >= -5.5) & (lt < -4.5), 1] * 1e3
    return {"base_ops": float(base),
            "O1_dip": float(r[(tm >= 0) & (tm < 1)].mean() / base),
            "O2_after": float(r[(tm >= 2) & (tm < 12)].mean() / base),
            "O3_p99_near_ms": float(np.percentile(near, 99)), "O3_p99_ref_ms": float(np.percentile(ref, 99)),
            "O3_max_near_ms": float(near.max()), "O3_max_ref_ms": float(ref.max()),
            "O3_p99_ratio": float(np.percentile(near, 99) / np.percentile(ref, 99)),
            "O3_max_ratio": float(near.max() / ref.max()),
            "O4_rtt_ms": o["switch"].get("config_set_rtt_ms"),
            "lru_translate_usec": o["switch"].get("lru_translate_usec")}


def main():
    raw = R9 / "runs.jsonl"
    if raw.exists():
        text = raw.read_text()
    else:  # the repository ships the raw runs compressed
        import lzma
        text = lzma.open(R9 / "runs.jsonl.xz", "rt").read()
    runs = [json.loads(l) for l in text.splitlines() if l.strip()]
    cells = defaultdict(dict)
    for o in runs:
        cells[(o["system"], o["scenario"], o["direction"])][(o["mode"], o["rep"])] = outcomes(o)
    res = {"n_runs": len(runs), "cells": {}}
    for key, d in sorted(cells.items()):
        cell = {}
        for mode in ("none", "stock", "eager", "lazy"):
            xs = [v for (m, _), v in d.items() if m == mode]
            if not xs:
                continue
            cell[mode] = {"n": len(xs)}
            for k in xs[0]:
                vals = [x[k] for x in xs if x[k] is not None]
                if vals:
                    cell[mode][k] = {"mean": float(np.mean(vals)), "min": float(np.min(vals)),
                                     "max": float(np.max(vals))}
        for mode in ("eager", "lazy", "none"):
            reps = sorted(r for (m, r) in d if m == mode and ("stock", r) in d)
            if len(reps) < 2:
                continue
            cmp = {}
            for k in ("O1_dip", "O2_after", "O3_p99_ratio", "O3_max_ratio"):
                a = [d[(mode, r)][k] for r in reps]
                b = [d[("stock", r)][k] for r in reps]
                cmp[k] = stats.paired_bootstrap_ci(a, b, SEED)
            for k in ("O1_dip", "O2_after"):
                c = cmp[k]
                cmp[k]["negligible_2pp"] = bool(c["ci_low"] > -0.02 and c["ci_high"] < 0.02)
            cell[f"{mode}_minus_stock"] = cmp
        res["cells"]["/".join(key)] = cell
    (R9 / "r9.json").write_text(json.dumps(res, indent=1) + "\n")
    for key, cell in res["cells"].items():
        line = [key]
        for mode in ("none", "stock", "eager", "lazy"):
            if mode in cell:
                c = cell[mode]
                line.append(f"{mode}: dip {c['O1_dip']['mean']:.3f} after {c['O2_after']['mean']:.3f} "
                            f"p99x {c['O3_p99_ratio']['mean']:.2f} maxx {c['O3_max_ratio']['mean']:.2f} n={c['n']}")
        print(" | ".join(line))


if __name__ == "__main__":
    main()
