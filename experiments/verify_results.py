"""Recompute the headline numbers from raw per-window / per-run files, without using the saved
analysis files except to compare against them. Also gives pooled intervals that resample whole
workloads instead of (workload, seed) pairs. Exits 1 on any mismatch.

Usage: python -m experiments.verify_results
"""
import csv
import json
import sys
from collections import defaultdict

import numpy as np

from .common.metadata import REPO

R = REPO / "results"
bad = []


def jl(p):
    return [json.loads(x) for x in open(R / p) if x.strip()]


def js(p):
    return json.loads((R / p).read_text())


def check(name, got, want, tol=1e-9):
    ok = abs(got - want) <= tol
    if not ok:
        bad.append(name)
    print(f"{'ok  ' if ok else 'FAIL'} {name}: recomputed {got:.6g} saved {want:.6g}")


def after_mean(rows, d, cond):
    by = defaultdict(list)
    for r in rows:
        if r["direction"] == d and r["condition"] == cond and 0 <= r["after_switch_index"] < 10:
            by[r["seed"]].append(r["misses"] / r["requests"])
    assert len(by) == 5 and all(len(v) == 10 for v in by.values()), (d, cond)
    return np.array([np.mean(by[s]) for s in sorted(by)])


def transient(run, conds, ref="static_warm", base="stock", r1=False):
    rows = jl(f"{run}/windows.jsonl")
    a = js(f"{run}/analysis.json")
    a = a["directions"] if r1 else a["A"]
    for d in a:
        for c in conds:
            diff = float((after_mean(rows, d, c) - after_mean(rows, d, ref)).mean())
            saved = a[d]["excess_vs_warm_all_after_windows"] if r1 else a[d][c]["excess_vs_warm_all_after"]
            check(f"{run} {d} {c}-static", diff, saved["mean_diff"])
            if not r1 and c != base:
                check(f"{run} {d} {c}-{base}", float((after_mean(rows, d, c) - after_mean(rows, d, base)).mean()),
                      a[d][f"{c}_minus_stock_after"]["mean_diff"])


def overall(windows, warm):
    n, m = defaultdict(int), defaultdict(int)
    for r in windows:
        if r["window"] >= warm[r["workload"]]:
            k = (r["workload"], r["condition"], r["seed"])
            n[k] += r["requests"]
            m[k] += r["misses"]
    return {k: m[k] / n[k] for k in n}


def switching(name, parts, saved, conds):
    v = {}
    for run, keep in parts:
        warm = {w: s["warmup_windows"] for w, s in js(f"{run}/metadata.json")["workloads"].items()}
        v.update({k: x for k, x in overall(jl(f"{run}/windows.jsonl"), warm).items() if keep(k[0])})
    ws = sorted({k[0] for k in v})
    rng = np.random.default_rng(7)
    for c in conds:
        per = []
        for w in ws:
            seeds = sorted({k[2] for k in v if k[0] == w})
            assert len(seeds) == 5, w
            best = min(("static_lru", "static_lfu"), key=lambda b: np.mean([v[w, b, s] for s in seeds]))
            d = float(np.mean([v[w, c, s] - v[w, best, s] for s in seeds]))
            per.append(d)
            if abs(d - saved["per_workload"][w][f"{c}_minus_best_static"]["mean_diff"]) > 1e-9:
                bad.append(f"{name} {w} {c}")
        check(f"{name} pooled {c}-best static ({len(ws)} workloads)", float(np.mean(per)),
              saved["pooled"][f"{c}_minus_best_static"]["mean_diff"])
        b = np.array(per)[rng.integers(0, len(per), (10000, len(per)))].mean(axis=1)
        print(f"       resampling whole workloads: {100*np.mean(per):+.2f} points "
              f"({100*np.quantile(b, .025):+.2f} to {100*np.quantile(b, .975):+.2f})")


def kernel():
    rows = list(csv.DictReader(open(R / "k3/20261218T222329Z/runs.csv")))
    a = js("k3/20261218T222329Z/analysis.json")["conditions"]
    for c in a:
        for m in ("runtime_s", "refaults", "majfaults"):
            q = [float(r[m]) for r in rows if r["condition"] == c]
            assert len(q) == 5
            check(f"k3 {c} {m}", float(np.mean(q)), a[c][m]["mean"], 1e-6)
    rows = jl("k2/20261218T221210Z/runs.jsonl")
    for e in js("k2/20261218T221210Z/analysis.json"):
        q = [r for r in rows if r["size_gib"] == e["size_gib"] and r["condition"] == e["condition"]]
        assert len(q) == 10 and all(r["resident_ok"] for r in q)
        if "toggle_s" in e:
            check(f"k2 {e['condition']} {e['size_gib']} GiB ms", 1e3 * float(np.mean([r["toggle_s"] for r in q])),
                  1e3 * e["toggle_s"]["mean"], 1e-6)


def main():
    transient("r1_eviction/20261218T214137Z", ["switched"], r1=True)
    for run in ("r2/20261218T223427Z", "r2/20261219T004600Z"):
        transient(run, ["stock", "eager", "lazy"])
        rows = list(csv.DictReader(open(R / run / "blocking.csv")))
        for e in js(f"{run}/analysis.json")["B"]:
            if "lru_translate_usec" in e and e["keys"] == 4000000:
                q = [float(r["lru_translate_usec"]) for r in rows if (int(r["keys"]), r["direction"], r["mode"])
                     == (e["keys"], e["direction"], e["mode"])]
                assert len(q) == 5
                check(f"{run} block 4M {e['mode']} {e['direction']} ms", np.mean(q) / 1e3,
                      e["lru_translate_usec"]["mean"] / 1e3, 1e-6)
    transient("r4a/20261219T014943Z", ["stock", "eager_v1", "eager_v2", "lazy_v2"])
    every = lambda w: True  # noqa: E731
    r3 = ["online_patched", "online_stock", "oracle_patched", "oracle_stock"]
    for run in ("r3/20261218T224220Z", "r3/20261219T024121Z"):
        switching(run, [(run, every)], js(f"{run}/analysis.json"), r3)
    switching("r4b", [("r4b/20261219T014943Z", lambda w: "s202" not in w),
                      ("r4b_traces_repeat/20261219T030459Z", lambda w: "s202" in w)],
              js("r4/r4b_combined.json"), ["shadow_patched", "shadow_stock", "online_patched", "oracle_patched"])
    kernel()
    assert js("k1/20261218T213259Z/checks.json")["passed"]
    print(f"\n{len(bad)} mismatches", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
