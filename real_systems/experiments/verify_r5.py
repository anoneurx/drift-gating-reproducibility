"""Recompute the R5 results from raw files with separate code and compare with results/r5/*.json.

Usage: python -m experiments.verify_r5      Exits 1 on any mismatch.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from .common.metadata import REPO

R = REPO / "results"
bad, n = [], 0


def lines(p):
    with open(p) as f:
        for x in f:
            if x.strip():
                yield json.loads(x)


def js(p):
    return json.loads((R / p).read_text())


def check(name, got, want, tol=1e-9):
    global n
    n += 1
    if not abs(got - want) <= tol:
        bad.append(name)
        print(f"FAIL {name}: recomputed {got!r} saved {want!r}")


def run_means(path, key, use):
    """key(row) -> mean miss ratio over the windows that use(row) accepts, and the share of slow windows."""
    v, slow = defaultdict(list), defaultdict(list)
    for r in lines(path):
        k = key(r)
        if use(r):
            v[k].append(r["misses"] / r["requests"])
        slow[k].append(r["achieved_rps"])
    return {k: float(np.mean(x)) for k, x in v.items()}, slow


def one_switch(path, saved, target):
    m, rps = run_means(path, lambda r: (r["direction"], r["condition"], r["seed"]), lambda r: 0 <= r["after_switch_index"] < 10)
    for k, x in rps.items():
        check(f"{path} pacing {k}", float(np.mean(np.array(x) < 0.95 * target) <= 0.05), 1.0)
    seeds = sorted({k[2] for k in m})
    for d, s in saved.items():
        conds = {k[1] for k in m if k[0] == d}
        diff = lambda a, b: float(np.mean([m[d, a, z] - m[d, b, z] for z in seeds]))  # noqa: E731
        for c in conds - {"static_warm"}:
            check(f"{path} {d} {c}-static", diff(c, "static_warm"), s["minus_static"][c]["mean_diff"])
            if c != "stock":
                check(f"{path} {d} {c}-stock", diff(c, "stock"), s["minus_stock"][c]["mean_diff"])


def traces():
    a = js("r5/r5d.json")
    d = R / "r5d" / a["pacing"]["directories"][0]["run_dir"]
    m, rps = run_means(d / "windows.jsonl", lambda r: (r["trace"], r["cache_fraction"], r["condition"], r["seed"]), lambda r: r["window"] >= 5)
    check("r5d runs", len(m), 1260)
    check("r5d slow windows", sum(x < 19000 for v in rps.values() for x in v), 0)
    sw = defaultdict(int)
    for r in lines(d / "switches.jsonl"):
        sw[r["trace"], r["cache_fraction"], r["condition"], r["seed"]] += 1
    mean = defaultdict(list)
    for (t, f, c, _), x in m.items():
        mean[t, f, c].append(x)
    mean = {k: np.mean(v) for k, v in mean.items()}
    cells = sorted({k[:2] for k in mean})
    for c in a["cells"]:
        t, f = c["trace"], c["cache_fraction"]
        for k, v in c["mean"].items():
            check(f"r5d {t} {f} {k}", mean[t, f, k], v)
    best = {z: min(mean[(*z, "static_lru")], mean[(*z, "static_lfu")]) for z in cells}
    names = sorted({z[0] for z in cells})
    over = lambda g: float(np.mean([np.mean([g(z) for z in cells if z[0] == t]) for t in names]))  # noqa: E731
    for k, v in a["pooled"].items():
        kind, c = k.split("|")
        if kind == "total":
            got = over(lambda z: mean[(*z, c)] - best[z])
        elif kind == "starting":
            got = over(lambda z: mean[(*z, "static_" + c[-3:])] - best[z])
        elif kind == "switching":
            got = over(lambda z: mean[(*z, c)] - mean[(*z, "static_" + c[-3:])])
        else:
            got = over(lambda z: mean[(*z, "schedule_lazy")] - mean[(*z, "schedule_stock")])
        check(f"r5d pooled {k}", got, v["mean_diff"])


def phases():
    a = js("r5/r5e.json")
    rows = {(r["condition"], r["seed"]): r for r in lines(REPO / a["run_dirs"][0] / "runs.jsonl")}
    names = ["anon_zipf", "anon_with_file_stream", "file_loop", "anon_zipf_again"]
    total = lambda c, n_: float(np.mean([rows[c, s][f"{n_}_s"] for s in a["seeds_used"]]))  # noqa: E731
    for c in ("static_classic", "static_mglru", "schedule", "online"):
        for k in names + ["runtime"]:
            check(f"r5e {c} {k}", total(c, k), a["mean_s"][c][k])
        check(f"r5e {c} phases add up", sum(total(c, k) for k in names), total(c, "runtime"), 0.2)
    for k in names + ["runtime"]:
        check(f"r5e mglru-classic {k}", total("static_mglru", k) - total("static_classic", k), a["mglru_minus_classic"][k]["mean_diff"])
    for c in ("schedule", "online"):
        check(f"r5e {c}-best", total(c, "runtime") - total(a["better_static"], "runtime"), a[f"{c}_minus_better_static"]["mean_diff"])


def latency():
    a = js("r5/r5f.json")
    v = defaultdict(list)
    for r in lines(REPO / a["run_dirs"][0] / "runs.jsonl"):
        for k in ("p99_us", "max_us"):
            v[r["cgroup_mib"], r["condition"], k].append(r["win"]["near"][k])
    gm = lambda x: float(np.prod(np.array(x) ** (1 / len(x))))  # noqa: E731
    for t in a["tests"]:
        z, k = t["cgroup_mib"], t["measure"]
        check(f"r5f {z} {t['toggle']} {k}", gm(v[z, t["toggle"], k]) / gm(v[z, t["control"], k]), t["ratio"], 1e-6)


def kills():
    a = js("r5/r5g.json")
    rows = list(lines(REPO / a["run_dirs"][0] / "runs.jsonl"))
    for k in ("swap", "swap-mglrufix"):
        check(f"r5g {k}", sum(r["kernel"] == k and r["exit"] == 137 for r in rows), a[k]["killed"])


def main():
    ab = js("r5/r5ab.json")["servers"]
    for srv, block in (("redis", "r5a"), ("valkey", "r5b")):
        one_switch(R / block / ab[srv]["run_dir"] / "windows.jsonl", ab[srv]["directions"], 5000)
    c = js("r5/r5c.json")
    one_switch(REPO / c["run_dirs"][0] / "windows.jsonl", c["directions"], 40000)
    traces()
    for f, g in (("r5e", phases), ("r5f", latency), ("r5g", kills)):
        if (R / "r5" / f"{f}.json").exists() or "--partial" not in sys.argv:
            g()
    print(f"{n} checks, {len(bad)} mismatches", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
