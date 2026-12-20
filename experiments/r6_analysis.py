"""Planned analysis of R6 (docs/PLAN_R6.md), written before the measured runs.
Usage: python -m experiments.r6_analysis TRACES_DIR SYNTHETIC_DIR APP_DIR [APP_REPEAT_DIR]  -> results/r6/r6.json
Runs in APP_REPEAT_DIR replace the invalid runs of APP_DIR.
       python -m experiments.r6_analysis r6e RUN_DIR                         -> results/r6/r6e.json
Differences are fractions (0.01 = one percentage point); negative is better for the ledger controller.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats as st

from .common import metadata, results
from .r5_analysis2 import apply_holm, one_sample

WARM, MARGIN = 5, 0.0025
OUT = metadata.REPO / "results" / "r6"


def load(d, rate, repeat=None):
    assert (Path(d) / "DONE").exists(), f"{d} is incomplete"
    runs = results.read_jsonl(Path(d) / "runs.jsonl")
    slow = [r for r in runs if np.mean([x < 0.95 * rate for x in r["rps"]]) > 0.05]
    replaced, name = [], lambda r: [r[k] for k in ("workload", "cache_fraction", "condition", "seed")]
    if repeat:
        assert (Path(repeat) / "DONE").exists(), f"{repeat} is incomplete"
        new, replaced = results.read_jsonl(Path(repeat) / "runs.jsonl"), [name(r) for r in slow]
        assert sorted(map(name, new), key=str) == sorted(replaced, key=str)
        runs = [r for r in runs if name(r) not in replaced] + new
        slow = [r for r in new if np.mean([x < 0.95 * rate for x in r["rps"]]) > 0.05]
    cells = defaultdict(lambda: defaultdict(dict))
    sw = defaultdict(lambda: defaultdict(list))
    for r in runs:
        m = r["misses"][WARM:]
        c = r["workload"], r["cache_fraction"]
        cells[c][r["condition"]][r["seed"]] = sum(m) / (len(m) * r["window_requests"])
        sw[c][r["condition"]].append(len([w for w in r["switch_windows"]]))
    return cells, sw, {"runs": len(runs), "slow_runs": [name(r) for r in slow], "repeated_runs": replaced}


def table(cells, sw):
    rows = []
    for (w, f), c in sorted(cells.items(), key=str):
        m = {k: float(np.mean(list(v.values()))) for k, v in c.items()}
        best = min(("static_lru", "static_lfu"), key=m.get)
        rows.append({"workload": w, "cache_fraction": f, "mean": m, "better_static": best,
                     "behind_best": {k: v - m[best] for k, v in m.items()},
                     "switches": {k: float(np.mean(v)) for k, v in sw[w, f].items()}})
    return rows


def by_trace(rows, f):
    g = defaultdict(list)
    for r in rows:
        g[r["workload"]].append(f(r))
    return np.array([np.mean(v) for _, v in sorted(g.items())])


def pooled(rows):
    conds = list(rows[0]["mean"])
    led = "ledger_from_lfu"
    out = {"n_traces": len({r["workload"] for r in rows}),
           "behind_best": {c: one_sample(by_trace(rows, lambda r: r["behind_best"][c])) for c in conds},
           "ledger_minus": {}, "cells_lru_better": sum(r["better_static"] == "static_lru" for r in rows), "cells": len(rows)}
    for c in conds:
        if c != led:
            x = by_trace(rows, lambda r: r["mean"][led] - r["mean"][c])
            out["ledger_minus"][c] = dict(one_sample(x), wilcoxon_p=float(st.wilcoxon(x).pvalue) if np.any(x) else 1.0,
                                          traces_better=int((x < 0).sum()), worst_trace=float(x.max()))
    out["worst_cell_behind_best"] = {c: max(r["behind_best"][c] for r in rows) for c in conds}
    return out


def second_machine(d):
    from .redis.r5_analysis import load as load_switch
    from .r5_analysis2 import paired
    runs = load_switch(d)
    seeds = sorted({k[2] for k in runs})
    assert len(runs) == 2 * 3 * len(seeds) and all(len(v) == 30 for v in runs.values())
    slow = [k for k, v in runs.items() if np.mean([r["achieved_rps"] < 0.95 * 5000 for r in v]) > 0.05]
    out = {"run_dir": str(Path(d).resolve().relative_to(metadata.REPO)), "runs": len(runs), "slow_runs": slow, "directions": {}}
    for k in ("lru_to_lfu", "lfu_to_lru"):
        m = {c: [np.mean([r["miss_ratio"] for r in runs[k, c, s] if r["after_switch_index"] >= 0]) for s in seeds]
             for c in ("stock", "lazy", "static_warm")}
        out["directions"][k] = {"stale_minus_static": paired(m["stock"], m["static_warm"]), "lazy_minus_stale": paired(m["lazy"], m["stock"])}
    OUT.mkdir(exist_ok=True)
    (OUT / "r6e.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, e in out["directions"].items():
        print(k, {n: [round(100 * x, 3) for x in (v["mean_diff"], *v["t_ci"])] for n, v in e.items()}, "slow", len(slow))


def main(dirs):
    out = {"run_dirs": [str(Path(d).resolve().relative_to(metadata.REPO)) for d in dirs]}
    cells, sw, pace = load(dirs[0], 20000)
    rows = table(cells, sw)
    p = pooled(rows)
    apply_holm([p["ledger_minus"][c] for c in ("static_lru", "static_lfu", "shadow_from_lru", "shadow_from_lfu")])
    b = p["behind_best"]["ledger_from_lfu"]
    p["non_inferior"] = {"margin": MARGIN, "upper_95": b["t_ci"][1], "holds": bool(b["t_ci"][1] < MARGIN)}
    out["traces"] = {"pacing": pace, "cells": rows, "pooled": p,
                     "twitter": pooled([r for r in rows if r["workload"].startswith("twitter")]),
                     "block": pooled([r for r in rows if not r["workload"].startswith("twitter")])}
    cells, sw, pace = load(dirs[1], 5000)
    syn, fam = {}, []
    for (w, _), c in cells.items():
        seeds = sorted(c["static_lru"])
        best = min(("static_lru", "static_lfu"), key=lambda k: np.mean(list(c[k].values())))
        e = {k: one_sample(np.array([v[s] - c[best][s] for s in seeds])) for k, v in c.items() if k != best}
        fam.append(e["ledger_from_lfu"])
        syn[w] = {"better_static": best, "mean": {k: float(np.mean(list(v.values()))) for k, v in c.items()},
                  "minus_better_static": e, "switches": {k: float(np.mean(v)) for k, v in sw[w, None].items()}}
    apply_holm(fam)
    out["synthetic"] = dict(pacing=pace, workloads=syn)
    cells, sw, pace = load(dirs[2], 20000, dirs[3] if len(dirs) > 3 else None)
    rows = table(cells, sw)
    out["app"] = {"pacing": pace, "cells": rows, "pooled": pooled(rows)}
    OUT.mkdir(exist_ok=True)
    (OUT / "r6.json").write_text(json.dumps(out, indent=1) + "\n")
    show = lambda e: f"{100 * e['mean_diff']:+.3f} [{100 * e['t_ci'][0]:+.3f}, {100 * e['t_ci'][1]:+.3f}] p={e['p']:.2g}"  # noqa: E731
    for k in ("traces", "app"):
        print("==", k, out[k]["pacing"]["runs"], "runs, slow:", len(out[k]["pacing"]["slow_runs"]))
        for c, e in out[k]["pooled"]["behind_best"].items():
            print(f"  {c:17} behind best {show(e)}")
        for c, e in out[k]["pooled"]["ledger_minus"].items():
            print(f"  ledger_from_lfu minus {c:17} {show(e)} Holm {e.get('p_holm', float('nan')):.2g} wilcoxon {e['wilcoxon_p']:.2g} better on {e['traces_better']}")
    print("non-inferior:", p["non_inferior"])
    for w, e in syn.items():
        print("==", w, e["better_static"], {k: show(v) for k, v in e["minus_better_static"].items()}, e["switches"])


if __name__ == "__main__":
    second_machine(sys.argv[2]) if sys.argv[1] == "r6e" else main(sys.argv[1:5])
