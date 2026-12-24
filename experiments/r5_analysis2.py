"""Planned analysis of R5c to R5f (docs/PLAN_R5.md), written before the measured runs.

Usage: python -m experiments.r5_analysis2 r5c|r5d|r5e|r5f|r5g RUN_DIR [REPEAT_DIR]  -> results/r5/<block>.json
REPEAT_DIR holds the repeats of runs that failed the pacing rule; a repeat replaces the failed run.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml
from scipy import stats as st

from .common import metadata, results
from .redis.r5_analysis import holm, paired

OUT = metadata.REPO / "results" / "r5"
LRU = "allkeys-lru"
START = {"window_from_lru": "static_lru", "window_from_lfu": "static_lfu", "probe_from_lru": "static_lru",
         "probe_from_lfu": "static_lfu", "shadow_from_lru": "static_lru"}


def grouped(dirs, keys, rate):
    """Runs by key. A later directory replaces runs of an earlier one. Returns runs and the pacing report."""
    runs, rep = {}, []
    for d in dirs:
        assert (Path(d) / "DONE").exists(), f"{d} is incomplete"
        g = defaultdict(list)
        for r in results.read_jsonl(Path(d) / "windows.jsonl"):
            g[tuple(r[k] for k in keys)].append(r)
        bad = [k for k, v in g.items() if np.mean([r["achieved_rps"] < 0.95 * rate for r in v]) > 0.05]
        rep.append({"run_dir": Path(d).name, "n_runs": len(g), "invalid_runs_pacing": [list(k) for k in bad]})
        runs.update(g)
    left = [k for k, v in runs.items() if np.mean([r["achieved_rps"] < 0.95 * rate for r in v]) > 0.05]
    return runs, {"directories": rep, "still_invalid": [list(k) for k in left]}


def one_sample(x):
    return paired(x, np.zeros(len(x)))


def apply_holm(items):
    for x, p in zip(items, holm([x["p"] for x in items])):
        x["p_holm"] = p
        x["family_size"] = len(items)
        x["differs"] = bool(p < 0.05 and np.prod(x["t_ci"]) > 0)


def r5c(cfg, dirs):
    runs, pace = grouped(dirs, ("direction", "condition", "seed"), cfg["rate_rps"])
    assert len(runs) == len(cfg["seeds"]) * 2 * len(cfg["conditions"])
    out, fam = {"pacing": pace, "directions": {}}, []
    for d in ("lru_to_lfu", "lfu_to_lru"):
        m = {c: [float(np.mean([r["miss_ratio"] for r in runs[d, c, s] if r["after_switch_index"] >= 0]))
                 for s in cfg["seeds"]] for c in cfg["conditions"]}
        e = {"mean": {c: float(np.mean(v)) for c, v in m.items()}, "per_seed": m,
             "minus_static": {c: paired(m[c], m["static_warm"]) for c in ("stock", "eager", "lazy")},
             "minus_stock": {c: paired(m[c], m["stock"]) for c in ("eager", "lazy")},
             "per_window_mean": {c: [float(np.mean([r["miss_ratio"] for s in cfg["seeds"] for r in runs[d, c, s]
                                                    if r["after_switch_index"] == i])) for i in range(cfg["windows_after_switch"])]
                                 for c in m}}
        fam += e["minus_stock"].values()
        out["directions"][d] = e
    apply_holm(fam)
    sw = [x for d in dirs for x in results.read_jsonl(Path(d) / "switches.jsonl")]
    out["config_set_ms"] = {f"{d}|{c}": [1e3 * x["config_set_rtt_s"] for x in sw if (x["direction"], x["condition"]) == (d, c)]
                            for d in out["directions"] for c in ("stock", "eager", "lazy")}
    return out


def pooled(cells, seed=20261219):
    """cells: {(trace, size): effect}. t test over trace means, whole-trace bootstrap, mixed model."""
    by = defaultdict(list)
    for (t, _), v in cells.items():
        by[t].append(v)
    tm = [float(np.mean(v)) for v in by.values()]
    o = one_sample(tm)  # its bootstrap resamples whole traces
    o["n_traces"] = len(tm)
    try:
        import warnings

        import statsmodels.api as sm
        y = np.array(list(cells.values()))
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            # scaled to points so that the optimiser is well conditioned
            f = sm.MixedLM(100 * y, np.ones((len(y), 1)), groups=np.array([t for t, _ in cells])).fit(reml=True)
        o["mixed_model"] = {"intercept": float(f.fe_params[0]) / 100, "ci": [float(x) / 100 for x in f.conf_int()[0]],
                            "converged": bool(f.converged), "warnings": sorted({str(x.message)[:100] for x in w})}
    except np.linalg.LinAlgError as e:
        o["mixed_model"] = {"error": str(e)}
    return o


def r5d(cfg, dirs):
    runs, pace = grouped(dirs, ("trace", "cache_fraction", "condition", "seed"), cfg["rate_rps"])
    sel = [c["trace"] for c in json.loads((Path(dirs[0]) / "selection.json").read_text())["candidates"] if c["selected"]]
    cells = [(t, f) for t in sel for f in cfg["cache_fractions"]]
    assert len(runs) == len(cells) * len(cfg["conditions"]) * len(cfg["seeds"])
    switches = defaultdict(int)
    repeated = {tuple(k) for x in pace["directories"][:-1] for k in x["invalid_runs_pacing"]} if len(dirs) > 1 else set()
    for i, d in enumerate(dirs):
        for x in results.read_jsonl(Path(d) / "switches.jsonl"):
            k = (x["trace"], x["cache_fraction"], x["condition"], x["seed"])
            if i == 0 and k in repeated:
                continue
            switches[k] += 1
    out, eff = {"pacing": pace, "cells": []}, defaultdict(dict)
    for t, f in cells:
        m = {c: [float(np.mean([r["miss_ratio"] for r in runs[t, f, c, s] if r["window"] >= 5])) for s in cfg["seeds"]]
             for c in cfg["conditions"]}
        mu = {c: float(np.mean(v)) for c, v in m.items()}
        best = "static_lru" if mu["static_lru"] <= mu["static_lfu"] else "static_lfu"
        e = {"trace": t, "cache_fraction": f, "mean": mu, "per_seed": m, "better_static": best,
             "switches_per_run": {c: float(np.mean([switches[t, f, c, s] for s in cfg["seeds"]])) for c in m},
             "lfu_minus_lru": paired(m["static_lfu"], m["static_lru"]), "controllers": {}, "schedule": {}}
        for c, s0 in START.items():
            e["controllers"][c] = {"starting_policy_effect": mu[s0] - mu[best], "switching_effect": paired(m[c], m[s0]),
                                   "total": mu[c] - mu[best]}
            eff[f"switching|{c}"][t, f] = mu[c] - mu[s0]
            eff[f"starting|{c}"][t, f] = mu[s0] - mu[best]
            eff[f"total|{c}"][t, f] = mu[c] - mu[best]
        for c in ("schedule_stock", "schedule_lazy"):
            e["schedule"][c] = paired(m[c], m[best])
            eff[f"total|{c}"][t, f] = mu[c] - mu[best]
        e["schedule"]["lazy_minus_stock"] = paired(m["schedule_lazy"], m["schedule_stock"])
        eff["schedule|lazy_minus_stock"][t, f] = mu["schedule_lazy"] - mu["schedule_stock"]
        out["cells"].append(e)
    out["pooled"] = {k: pooled(v) for k, v in eff.items()}
    apply_holm([out["pooled"][f"switching|{c}"] for c in START] + [out["pooled"]["schedule|lazy_minus_stock"]])
    return out


def read_kills(d):
    f = Path(d) / "kills.json"
    return json.loads(f.read_text()) if f.exists() else []


def r5g(cfg, dirs):
    rows = list(results.read_jsonl(Path(dirs[0]) / "runs.jsonl"))
    n = len(cfg["kills"]["seeds"])
    out = {}
    for k in ("swap", "swap-mglrufix"):
        v = [r for r in rows if r["kernel"] == k]
        assert len(v) == n and all((r["exit"] == 137) == (r["oom_kill"] > 0) and r["exit"] in (0, 137) for r in v)
        killed = sum(r["oom_kill"] > 0 for r in v)
        ci = st.binomtest(killed, n).proportion_ci(0.95, "exact")
        out[k] = {"guests": n, "killed": killed, "rate_ci_clopper_pearson": [float(ci.low), float(ci.high)],
                  "toggles": [r["toggles"] for r in v]}
    a, b = out["swap"]["killed"], out["swap-mglrufix"]["killed"]
    out["fisher_p"] = float(st.fisher_exact([[a, n - a], [b, n - b]]).pvalue)
    return out


def r5e(cfg, dirs):
    p = cfg["phases"]
    rows = {(r["condition"], r["seed"]): r for r in results.read_jsonl(Path(dirs[0]) / "runs.jsonl")}
    kills = read_kills(dirs[0])
    assert (Path(dirs[0]) / "DONE").exists() and len(rows) + len(kills) == len(p["seeds"]) * len(p["conditions"])
    # A seed with a killed run is left out of every comparison, so that all of them stay paired.
    p = {**p, "seeds": [s for s in p["seeds"] if s not in {k["seed"] for k in kills}]}
    cols = ["runtime"] + p["names"]
    v = {c: {n: [rows[c, s][f"{n}_s"] for s in p["seeds"]] for n in cols} for c in p["conditions"]}
    mu = {c: {n: float(np.mean(x)) for n, x in y.items()} for c, y in v.items()}
    best = min(("static_classic", "static_mglru"), key=lambda c: mu[c]["runtime"])
    out = {"kills": kills, "seeds_used": p["seeds"], "mean_s": mu, "per_seed_s": v, "better_static": best,
           "schedule_used": json.loads((Path(dirs[0]) / "schedule.json").read_text()),
           "switches": {c: [rows[c, s]["switches"] for s in p["seeds"]] for c in p["conditions"]},
           "counters_mean": {c: {k: float(np.mean([rows[c, s][k] for s in p["seeds"]]))
                                 for k in ("workingset_refault_anon", "workingset_refault_file", "pgscan", "pgsteal", "pswpin", "pswpout")}
                             for c in p["conditions"]},
           "mglru_minus_classic": {n: paired(v["static_mglru"][n], v["static_classic"][n]) for n in cols},
           "schedule_minus_better_static": paired(v["schedule"]["runtime"], v[best]["runtime"]),
           "online_minus_better_static": paired(v["online"]["runtime"], v[best]["runtime"])}
    apply_holm(list(out["mglru_minus_classic"].values()) + [out["schedule_minus_better_static"], out["online_minus_better_static"]])
    return out


def r5f(cfg, dirs):
    q = cfg["latency"]
    rows = defaultdict(list)
    for r in results.read_jsonl(Path(dirs[0]) / "runs.jsonl"):
        rows[r["cgroup_mib"], r["condition"]].append(r)
    kills = read_kills(dirs[0])
    assert (Path(dirs[0]) / "DONE").exists() and len(rows) == 8 and sum(map(len, rows.values())) + len(kills) == 8 * q["repetitions"]
    out, fam = {"kills": kills, "cells": {}, "tests": []}, []
    for (z, c), v in rows.items():
        out["cells"][f"{z}|{c}"] = {
            "toggle_ms": [1e3 * r["toggle_s"] for r in v],
            **{f"{w}_{k}": [r["win"][w][k] for r in v] for w in ("before", "near", "after") for k in ("p50_us", "p99_us", "max_us")},
            "bin_p99_us_median": np.median([[b[1] for b in r["bins"]] for r in v], axis=0).tolist(),
            "bin_max_us_median": np.median([[b[2] for b in r["bins"]] for r in v], axis=0).tolist()}
    for s in q["sizes"]:
        z = s["cgroup_mib"]
        for c, ctl in (("classic_to_mglru", "control_classic"), ("mglru_to_classic", "control_mglru")):
            for k in ("p99_us", "max_us"):
                a, b = (np.log([r["win"]["near"][k] for r in rows[z, x]]) for x in (c, ctl))
                t = st.ttest_ind(a, b, equal_var=False)
                ci = t.confidence_interval(0.95)
                x = {"cgroup_mib": z, "toggle": c, "control": ctl, "measure": k, "ratio": float(np.exp(a.mean() - b.mean())),
                     "ratio_ci": [float(np.exp(ci.low)), float(np.exp(ci.high))], "t_ci": [float(ci.low), float(ci.high)],
                     "p": float(t.pvalue), "geomean_us": float(np.exp(a.mean())), "geomean_control_us": float(np.exp(b.mean()))}
                fam.append(x)
    apply_holm(fam)
    out["tests"] = fam
    return out


def main():
    b, dirs = sys.argv[1], sys.argv[2:]
    cfg = yaml.safe_load(next(Path(dirs[0]).glob("*.yaml")).read_text())
    out = {"block": b, "run_dirs": [str(Path(d).resolve().relative_to(metadata.REPO)) for d in dirs], **globals()[b](cfg, dirs)}
    OUT.mkdir(exist_ok=True)
    (OUT / f"{b}.json").write_text(json.dumps(out, indent=1) + "\n")
    show = {"r5c": lambda: out["directions"], "r5d": lambda: out["pooled"], "r5f": lambda: out["tests"], "r5g": lambda: out,
            "r5e": lambda: {k: out[k] for k in ("mean_s", "mglru_minus_classic", "schedule_minus_better_static", "online_minus_better_static")}}[b]()
    print(json.dumps(show, indent=1)[:9000])


if __name__ == "__main__":
    main()
