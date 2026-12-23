"""How much could any switching between the two static servers have saved on the traces of R5d and R6a?
For every run pair (same trace, size, seed): the better static server minus the per-window best of both.
Computed after the runs; descriptive. The per-window best also collects noise, and it ignores what a switch
inherits. Usage: python -m experiments.headroom   -> results/r6/headroom.json
"""
import json
from collections import defaultdict

import numpy as np

from .common import metadata, results

ROOT = metadata.REPO
WARM = 5


def r6a():
    d = json.loads((ROOT / "results/r6/r6.json").read_text())["run_dirs"][0]
    for r in results.read_jsonl(ROOT / d / "runs.jsonl"):
        if r["condition"].startswith("static_"):
            yield (r["workload"], r["cache_fraction"], r["seed"]), r["condition"], np.array(r["misses"][WARM:]) / r["window_requests"]


def r5d():
    d = json.loads((ROOT / "results/r5/r5d.json").read_text())["run_dirs"][0]
    acc = defaultdict(dict)
    for line in open(ROOT / d / "windows.jsonl"):
        r = json.loads(line)
        if r["condition"] in ("static_lru", "static_lfu") and r["window"] >= WARM:
            acc[(r["trace"], r["cache_fraction"], r["seed"]), r["condition"]][r["window"]] = r["misses"] / r["requests"]
    for (k, c), v in acc.items():
        yield k, c, np.array([v[w] for w in sorted(v)])


def main():
    out = {}
    for name, src in (("r5d", r5d()), ("r6a", r6a())):
        m = defaultdict(dict)
        for k, c, x in src:
            m[k][c] = x
        cells = defaultdict(list)
        for (w, f, _), v in m.items():
            a, b = v["static_lru"], v["static_lfu"]
            cells[f"{w}|{f}"].append(float(min(a.mean(), b.mean()) - np.minimum(a, b).mean()))
        x = {k: float(np.mean(v)) for k, v in sorted(cells.items())}
        v = np.array(list(x.values()))
        out[name] = {"cells": len(v), "mean": float(v.mean()), "median": float(np.median(v)), "max": float(v.max()),
                     "cells_below_0.05_points": int((v < 0.0005).sum()), "by_cell": x}
        print(name, {k: (round(100 * z, 3) if isinstance(z, float) else z) for k, z in out[name].items() if k != "by_cell"})
    (ROOT / "results/r6/headroom.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
