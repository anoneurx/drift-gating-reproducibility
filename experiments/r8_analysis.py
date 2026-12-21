"""Planned analysis of R8 (docs/PLAN_R8.md), written before the measured runs.
Usage: python -m experiments.r8_analysis RUN_DIR [REPEAT_DIR]       -> results/r8/r8a.json
       python -m experiments.r8_analysis r8b RUN_DIR                -> results/r8/r8b.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import scipy.stats as st

from .common import metadata
from .r5_analysis2 import apply_holm, paired
from .r6_analysis import MARGIN, by_trace, load, one_sample, table

OUT = metadata.REPO / "results" / "r8"
NEW, OLD = "ledger5_from_lfu", "ledger_from_lfu"


def minus(rows, a, b):
    x = by_trace(rows, lambda r: r["mean"][a] - r["mean"][b])
    return dict(one_sample(x), wilcoxon_p=float(st.wilcoxon(x).pvalue) if np.any(x) else 1.0,
                traces_better=int((x < 0).sum()), worst_trace=float(x.max()))


def summary(rows):
    conds = list(rows[0]["mean"])
    return {"n_traces": len({r["workload"] for r in rows}), "cells": len(rows),
            "cells_lru_better": sum(r["better_static"] == "static_lru" for r in rows),
            "behind_best": {c: one_sample(by_trace(rows, lambda r: r["behind_best"][c])) for c in conds},
            "worst_cell_behind_best": {c: max(r["behind_best"][c] for r in rows) for c in conds},
            "new_minus": {c: minus(rows, NEW, c) for c in conds if c != NEW},
            "old_minus": {c: minus(rows, OLD, c) for c in ("static_lfu", "static_lru")}}


def r8a(dirs):
    cells, sw, pace = load(dirs[0], 20000, dirs[1] if len(dirs) > 1 else None)
    rows = table(cells, sw)
    p = summary(rows)
    tests = [p["new_minus"][c] for c in (OLD, "static_lfu", "static_lru")]      # the three primary tests
    apply_holm(tests)
    p["lower_price_helps"] = bool(tests[0]["mean_diff"] < 0 and tests[0]["p_holm"] < 0.05)
    p["better_than_both"] = bool(all(t["mean_diff"] < 0 and t["p_holm"] < 0.05 for t in tests[1:]))
    b = p["behind_best"][NEW]
    p["non_inferior"] = {"margin": MARGIN, "upper_95": b["t_ci"][1], "holds": bool(b["t_ci"][1] < MARGIN)}
    # share of the distance between each static policy and the better static policy that the controller closes
    p["gap_closed"] = {c: 1 - b["mean_diff"] / p["behind_best"][c]["mean_diff"] for c in ("static_lfu", "static_lru")}
    out = {"run_dirs": [str(Path(d).resolve().relative_to(metadata.REPO)) for d in dirs], "pacing": pace, "cells": rows, "pooled": p,
           "by_source": {s: summary([r for r in rows if r["workload"].startswith(s)]) for s in sorted({r["workload"].split("_")[0] for r in rows})}}
    (OUT / "r8a.json").write_text(json.dumps(out, indent=1) + "\n")
    f = lambda e: f"{100 * e['mean_diff']:+.3f} [{100 * e['t_ci'][0]:+.3f}, {100 * e['t_ci'][1]:+.3f}] p={e['p']:.2g}"  # noqa: E731
    print(pace["runs"], "runs, slow:", len(pace["slow_runs"]), "traces", p["n_traces"], "cells LRU better", p["cells_lru_better"], "of", p["cells"])
    for name, q in [("ALL", p), *out["by_source"].items()]:
        print("==", name, q["n_traces"])
        for c, e in q["behind_best"].items():
            print(f"  {c:17} behind best {f(e)} worst cell {100 * q['worst_cell_behind_best'][c]:.2f}")
        for c, e in q["new_minus"].items():
            print(f"  new minus {c:17} {f(e)} Holm {e.get('p_holm', float('nan')):.2g} wilcoxon {e['wilcoxon_p']:.2g} better on {e['traces_better']}")
    print("lower price helps:", p["lower_price_helps"], "| better than both:", p["better_than_both"], "| non-inferior:", p["non_inferior"],
          "| gap closed:", {k: round(v, 3) for k, v in p["gap_closed"].items()})


def r8b(d):
    from .redis.r5_analysis import load as load_switch
    runs = load_switch(d)
    seeds = sorted({k[2] for k in runs})
    conds = sorted({k[1] for k in runs})
    assert all(len(v) == 30 for v in runs.values()) and len(runs) == len(conds) * len(seeds)
    slow = [k for k, v in runs.items() if np.mean([r["achieved_rps"] < 0.95 * 5000 for r in v]) > 0.05]
    m = {c: [float(np.mean([r["miss_ratio"] for r in runs["lru_to_lfu", c, s] if r["after_switch_index"] >= 0])) for s in seeds] for c in conds}
    e = {"run_dir": str(Path(d).resolve().relative_to(metadata.REPO)), "runs": len(runs), "slow_runs": [list(k) for k in slow], "seeds": seeds,
         "mean": {c: float(np.mean(v)) for c, v in m.items()},
         "stale_minus_static": paired(m["stock"], m["static_warm"]),
         "lazy_minus_stale": paired(m["lazy"], m["stock"]),
         "new_minus_stale": paired(m["lazy_new"], m["stock"]),
         "new_minus_lazy": paired(m["lazy_new"], m["lazy"])}       # the primary test
    pen = e["stale_minus_static"]["mean_diff"]
    e["share_removed"] = {"lazy": -e["lazy_minus_stale"]["mean_diff"] / pen, "lazy_new": -e["new_minus_stale"]["mean_diff"] / pen}
    e["new_better"] = bool(e["new_minus_lazy"]["mean_diff"] < 0 and e["new_minus_lazy"]["p"] < 0.05)
    (OUT / "r8b.json").write_text(json.dumps(e, indent=1) + "\n")
    for k in ("stale_minus_static", "lazy_minus_stale", "new_minus_stale", "new_minus_lazy"):
        v = e[k]
        print(f"{k:20} {100 * v['mean_diff']:+.3f} [{100 * v['t_ci'][0]:+.3f}, {100 * v['t_ci'][1]:+.3f}] p={v['p']:.2g}")
    print("share removed", {k: round(v, 3) for k, v in e["share_removed"].items()}, "| new better:", e["new_better"], "| slow", len(slow))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    r8b(sys.argv[2]) if sys.argv[1] == "r8b" else r8a(sys.argv[1:])
