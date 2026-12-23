"""Planned analysis of R10 to R13 (docs/PLAN_R10_R13.md). Usage: python -m experiments.r10_analysis -> results/r10_r13.json
Blocks that have not finished are skipped and named."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats as st

from .common import metadata, results, stats

R = metadata.REPO / "results"
SEED = 20261223


def last(name):
    d = sorted(p.parent for p in (R / name).glob("*/DONE"))
    return d[-1] if d else None


def holm(ps):
    o, out, m = np.argsort(ps), [0.0] * len(ps), 0.0
    for i, k in enumerate(o):
        m = max(m, min(1.0, (len(ps) - i) * ps[k]))
        out[k] = m
    return out


def mean_t(x):
    x = np.asarray(x, float)
    t = st.ttest_1samp(x, 0)
    ci = t.confidence_interval(0.95)
    return {"n": len(x), "mean": x.mean(), "ci": [ci.low, ci.high], "p": t.pvalue, "wilcoxon_p": st.wilcoxon(x).pvalue,
            "median": float(np.median(x)), "positive": int((x > 0).sum())}


def r10(d):
    cfg = json.loads((d / "config.json").read_text())
    runs = {}
    for r in results.read_jsonl(d / "runs.jsonl"):       # a later line is the one planned repeat
        runs[r["workload"], r["cache_fraction"], r["condition"]] = r
    slow = [k for k, r in runs.items() if any(x < 0.95 * cfg["rate_rps"] for x in r["rps"])]
    after = lambda r: np.mean([m / k for m, k in zip(r["misses"], r["keys"])][r["switch_at"]:r["switch_at"] + 10])  # noqa: E731
    cells = sorted({k[:2] for k in runs})
    m = {c: {q: after(runs[*c, q]) for q in cfg["conditions"]} for c in cells}
    bad = {k[:2] for k in slow}
    out = {"runs": len(runs), "slow_runs": [list(k) for k in slow], "cells": {f"{a}|{b}": v for (a, b), v in m.items()}}
    for tag, use in (("all", cells), ("without_slow_cells", [c for c in cells if c not in bad])):
        tr = sorted({c[0] for c in use})
        f = lambda a, b: [np.mean([m[c][a] - m[c][b] for c in use if c[0] == t]) for t in tr]  # noqa: E731
        t1, t2, t3 = mean_t(f("stale", "static_lfu")), mean_t(f("lazy15", "stale")), mean_t(f("lazy15", "static_lfu"))
        t1["p_holm"], t2["p_holm"] = holm([t1["p"], t2["p"]])
        c1 = np.array([m[c]["stale"] - m[c]["static_lfu"] for c in use])
        out[tag] = {"stale_minus_static": t1, "lazy_minus_stale": t2, "lazy_minus_static": t3,
                    "cells": len(use), "cells_penalty_ge_1_point": int((c1 >= 0.01).sum()), "largest_cell_penalty": c1.max(),
                    "largest_trace_penalty": max(f("stale", "static_lfu"))}
    return out


def cw(d):
    rows = [json.loads(x) for x in (d / "rows.jsonl").read_text().splitlines()]
    for r in rows:
        r["d"], r["x"] = r["live"] - r["replay"], r["C"] / r["W"]
        r["bound"] = r["switches"] * r["C"] / (r["nwin"] * r["W"])
        r["bad"] = abs(r["d"]) >= 0.02
    names = sorted({r["trace"] for r in rows})
    by = {n: [r for r in rows if r["trace"] == n] for n in names}
    bins = {"C/W<0.1": lambda x: x < 0.1, "0.1-1": lambda x: 0.1 <= x < 1, ">=1": lambda x: x >= 1}
    rng = np.random.default_rng(SEED)
    boot = [rng.choice(len(names), len(names)) for _ in range(5000)]

    def rate(sel, key):
        a = np.array([[sum(r[key] for r in by[n] if sel(r["x"])), sum(1 for r in by[n] if sel(r["x"]))] for n in names], float)
        b = np.array([a[i].sum(0) for i in boot])
        return a[:, 0].sum() / max(1, a[:, 1].sum()), np.divide(b[:, 0], b[:, 1], where=b[:, 1] > 0, out=np.zeros(len(b))), int(a[:, 1].sum())
    out, bs = {"traces": len(names), "pairs": len(rows)}, {}
    for k, sel in bins.items():
        r, b, n = rate(sel, "bad")
        bs[k] = b
        d_ = [abs(q["d"]) for q in rows if sel(q["x"])]
        out[k] = {"pairs": n, "traces": sum(any(sel(q["x"]) for q in by[t]) for t in names), "material": round(r * n), "rate": r,
                  "ci": np.percentile(b, [2.5, 97.5]).tolist(), "mean_abs_d": np.mean(d_), "max_abs_d": max(d_)}
    small = [n for n in names if any(r["x"] < 0.1 for r in by[n])]
    hit = sum(any(r["bad"] for r in by[n] if r["x"] < 0.1) for n in small)
    out["traces_with_small_error"] = {"count": hit, "of": len(small),
                                      "exact_upper": st.binomtest(hit, len(small)).proportion_ci(method="exact").high}
    diff = bs[">=1"] - bs["C/W<0.1"]
    out["rate_difference"] = {"value": out[">=1"]["rate"] - out["C/W<0.1"]["rate"], "ci": np.percentile(diff, [2.5, 97.5]).tolist()}
    within = [abs(r["d"]) <= r["bound"] + 1e-9 for r in rows]
    out["within_SC_over_N"] = {"count": sum(within), "share": np.mean(within)}
    out["mean_d"] = np.mean([r["d"] for r in rows])
    out["H1"] = bool(max(out["C/W<0.1"]["ci"][1], out["traces_with_small_error"]["exact_upper"]) < 0.05)
    out["H2"] = out["rate_difference"]["ci"][0] > 0
    out["H3"] = bool(np.mean(within) >= 0.95)
    return out


def k2(d):
    a = json.loads((d / "analysis.json").read_text())
    return {f"{e['size_gib']}|{e['condition']}": {k: e.get(k) for k in ("n", "all_resident_ok", "toggle_s_median", "reread_excess_vs_control_s",
            "reread_refaults_excess_mean")} for e in a if "toggle_s" in e}


def k3(d):
    a = json.loads((d / "analysis.json").read_text())
    return {"best_static": a["best_static"], "schedule": a["oracle"],
            "runtime": {c: v["runtime_s"] for c, v in a["conditions"].items()},
            **{f"{c}_minus_best_static": a["decision"][f"{c}_minus_best_static"]["runtime_s"] for c in ("oracle", "online")}}


def latency(d):
    rows = defaultdict(list)
    for r in results.read_jsonl(d / "runs.jsonl"):
        rows[r["cgroup_mib"], r["condition"]].append(r)
    out = {}
    for z in sorted({k[0] for k in rows}):
        for c, ctl in (("classic_to_mglru", "control_classic"), ("mglru_to_classic", "control_mglru")):
            e = {"n": [len(rows[z, c]), len(rows[z, ctl])], "toggle_ms_median": 1e3 * np.median([r["toggle_s"] for r in rows[z, c]])}
            for k in ("p99_us", "max_us"):
                a, b = (np.log([r["win"]["near"][k] for r in rows[z, x]]) for x in (c, ctl))
                t = st.ttest_ind(a, b, equal_var=False)
                ci = t.confidence_interval(0.95)
                e[k] = {"ratio": np.exp(a.mean() - b.mean()), "ci": np.exp([ci.low, ci.high]).tolist(), "p": t.pvalue}
            out[f"{z}|{c}"] = e
    return {"killed": json.loads((d / "kills.json").read_text()) if (d / "kills.json").exists() else [], "cells": out}


def kills(d):
    r = results.read_jsonl(d / "runs.jsonl")
    k = sum(x["oom_kill"] > 0 for x in r)
    ci = st.binomtest(k, len(r)).proportion_ci(method="exact")
    return {"guests": len(r), "killed": k, "ci": [ci.low, ci.high], "toggles": sum(x["toggles"] for x in r)}


def load(name):
    """Processes other than ours that used the processor while a timing block ran (guarded_run log)."""
    p = R / "r11_r13_load" / f"{name}.jsonl"
    s = [x for x in results.read_jsonl(p) if x["event"] == "sample"] if p.exists() else []
    return {"samples": len(s), "other_cpu_median": float(np.median([sum(c for c, _ in x["other_processes"]) for x in s])) if s else None}


def main():
    out = {}
    for key, name, fn in (("r10", "r10", r10), ("r11_k2", "k2_618", k2), ("r11_k3", "k3_618", k3), ("r11_latency", "r5f_618", latency),
                          ("r11_kills", "r5g_618", kills), ("r11_small", "k2_618_small", k2),
                          ("r13_k2", "k2_fix_idle", k2), ("r13_k3", "k3_fix_idle", k3)):
        d = last(name)
        if d is None:
            print("not finished:", name)
            continue
        out[key] = {"dir": str(d.relative_to(R)), **fn(d), "load": load(name)}
    d = metadata.REPO / "simulation/results/cw_confirm"
    if (d / "DONE").exists():
        out["r12"] = cw(d)
    f = lambda o: o.item() if isinstance(o, np.generic) else str(o)  # noqa: E731
    (R / "r10_r13.json").write_text(json.dumps(out, indent=1, default=f) + "\n")
    print(json.dumps({k: {a: b for a, b in v.items() if a != "cells"} for k, v in out.items()}, indent=1, default=f))


if __name__ == "__main__":
    main()
