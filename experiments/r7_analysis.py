"""Planned analysis of R7 (docs/PLAN_R7.md), written before the measured runs.
Usage: python -m experiments.r7_analysis RUN_DIR [REPEAT_DIR]        -> results/r7/r7a.json
       python -m experiments.r7_analysis r7b RUN_DIR...             -> results/r7/r7b.json
"""
import json
import sys
from pathlib import Path

import numpy as np

from .common import metadata
from .r5_analysis2 import apply_holm, paired
from .r6_analysis import MARGIN, load, pooled, table

OUT = metadata.REPO / "results" / "r7"


def r7a(dirs):
    cells, sw, pace = load(dirs[0], 20000, dirs[1] if len(dirs) > 1 else None)
    rows = table(cells, sw)
    p = pooled(rows)
    tests = [p["ledger_minus"][c] for c in ("static_lfu", "static_lru")]
    apply_holm(tests)
    p["better_than_both"] = bool(all(t["mean_diff"] < 0 and t["p_holm"] < 0.05 for t in tests))
    b = p["behind_best"]["ledger_from_lfu"]
    p["non_inferior"] = {"margin": MARGIN, "upper_95": b["t_ci"][1], "holds": bool(b["t_ci"][1] < MARGIN)}
    out = {"run_dirs": [str(Path(d).resolve().relative_to(metadata.REPO)) for d in dirs], "pacing": pace, "cells": rows, "pooled": p,
           "by_source": {s: pooled([r for r in rows if r["workload"].startswith(s)]) for s in sorted({r["workload"].split("_")[0] for r in rows})}}
    (OUT / "r7a.json").write_text(json.dumps(out, indent=1) + "\n")
    f = lambda e: f"{100 * e['mean_diff']:+.3f} [{100 * e['t_ci'][0]:+.3f}, {100 * e['t_ci'][1]:+.3f}] p={e['p']:.2g}"  # noqa: E731
    print(pace["runs"], "runs, slow:", len(pace["slow_runs"]), "traces", p["n_traces"], "cells LRU better", p["cells_lru_better"], "of", p["cells"])
    for name, q in [("ALL", p), *out["by_source"].items()]:
        print("==", name, q["n_traces"])
        for c, e in q["behind_best"].items():
            print(f"  {c:16} behind best {f(e)} worst cell {100 * q['worst_cell_behind_best'][c]:.2f}")
        for c, e in q["ledger_minus"].items():
            print(f"  ledger minus {c:16} {f(e)} Holm {e.get('p_holm', float('nan')):.2g} wilcoxon {e['wilcoxon_p']:.2g} better on {e['traces_better']}")
    print("better than both:", p["better_than_both"], "| non-inferior:", p["non_inferior"])


def r7b(dirs):
    from .redis.r5_analysis import load as load_switch
    out = {}
    for d in dirs:
        runs = load_switch(d)
        seeds = sorted({k[2] for k in runs})
        assert len(runs) == 6 * len(seeds) and all(len(v) == 30 for v in runs.values())
        e = {"run_dir": str(Path(d).resolve().relative_to(metadata.REPO)), "runs": len(runs),
             "slow_runs": [k for k, v in runs.items() if np.mean([r["achieved_rps"] < 0.95 * 5000 for r in v]) > 0.05], "directions": {}}
        for k in ("lru_to_lfu", "lfu_to_lru"):
            m = {c: [np.mean([r["miss_ratio"] for r in runs[k, c, s] if r["after_switch_index"] >= 0]) for s in seeds]
                 for c in ("stock", "lazy", "static_warm")}
            e["directions"][k] = {"stale_minus_static": paired(m["stock"], m["static_warm"]), "lazy_minus_stale": paired(m["lazy"], m["stock"])}
            print(Path(d).parent.name, k, {n: [round(100 * x, 2) for x in (v["mean_diff"], *v["t_ci"])] for n, v in e["directions"][k].items()},
                  "slow", len(e["slow_runs"]))
        out[Path(d).resolve().parent.name.removeprefix("r7b_")] = e
    (OUT / "r7b.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    r7b(sys.argv[2:]) if sys.argv[1] == "r7b" else r7a(sys.argv[1:])
