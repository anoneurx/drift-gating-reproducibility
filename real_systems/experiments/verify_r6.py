"""Recompute the R6 results from runs.jsonl with separate code (plain Python, no shared analysis functions)
and compare them with results/r6/r6.json and r6e.json. Exits 1 on any difference.
Usage: python -m experiments.verify_r6
"""
import json
import math
import sys
from pathlib import Path

from scipy.stats import t as tdist

ROOT = Path(__file__).resolve().parents[1]
bad, n = [], 0


def same(name, a, b, tol=1e-9):
    global n
    n += 1
    if not abs(a - b) <= tol:
        bad.append(f"{name}: {a} against {b}")


def mean(x):
    x = list(x)
    return math.fsum(x) / len(x)


def ci(x):
    m = mean(x)
    sd = math.sqrt(math.fsum((v - m) ** 2 for v in x) / (len(x) - 1))
    h = tdist.ppf(0.975, len(x) - 1) * sd / math.sqrt(len(x))
    return m, m - h, m + h


def runs(d):
    return [json.loads(x) for x in open(ROOT / d / "runs.jsonl")]


def ratios(rs):
    """{(workload, size): {condition: {seed: miss ratio}}}, windows 5 to the end."""
    out = {}
    for r in rs:
        c = out.setdefault((r["workload"], r["cache_fraction"]), {}).setdefault(r["condition"], {})
        assert r["seed"] not in c, "run twice"
        c[r["seed"]] = sum(r["misses"][5:]) / (r["window_requests"] * (len(r["misses"]) - 5))
        # the recorded policy string and the recorded switches must tell the same story
        p = r["policy"]
        assert [i for i in range(1, len(p)) if p[i] != p[i - 1]] == r["switch_windows"], (r["workload"], r["condition"])
    return out


def block(name, rs, saved):
    cells = ratios(rs)
    conds = sorted({c for v in cells.values() for c in v})
    assert all(sorted(v) == conds for v in cells.values()), "a cell lacks a condition"
    m = {k: {c: mean(s.values()) for c, s in v.items()} for k, v in cells.items()}
    for e in saved["cells"]:
        for c in conds:
            same(f"{name} {e['workload']} {e['cache_fraction']} {c}", m[e["workload"], e["cache_fraction"]][c], e["mean"][c])
    traces = sorted({k[0] for k in m})

    def per_trace(f):
        return [mean(f(v) for k, v in m.items() if k[0] == w) for w in traces]
    for c in conds:
        x = ci(per_trace(lambda v: v[c] - min(v["static_lru"], v["static_lfu"])))
        e = saved["pooled"]["behind_best"][c]
        for a, b in zip(x, (e["mean_diff"], *e["t_ci"])):
            same(f"{name} behind best {c}", a, b)
        if c != "ledger_from_lfu":
            x = ci(per_trace(lambda v: v["ledger_from_lfu"] - v[c]))
            e = saved["pooled"]["ledger_minus"][c]
            for a, b in zip(x, (e["mean_diff"], *e["t_ci"])):
                same(f"{name} ledger minus {c}", a, b)


def main():
    s = json.loads((ROOT / "results/r6/r6.json").read_text())
    tr, sy, ap = (runs(d) for d in s["run_dirs"][:3])
    if len(s["run_dirs"]) > 3:          # repeated runs take the place of the invalid ones
        def key(r):
            return r["workload"], r["cache_fraction"], r["condition"], r["seed"]
        rep = {key(r): r for r in runs(s["run_dirs"][3])}
        slow = {key(r) for r in ap if sum(x < 19000 for x in r["rps"]) / len(r["rps"]) > 0.05}
        assert slow == set(rep), "the repeated runs are not the invalid ones"
        ap = [rep.get(key(r), r) for r in ap]
    block("traces", tr, s["traces"])
    block("app", ap, s["app"])
    for (w, _), v in ratios(sy).items():
        e = s["synthetic"]["workloads"][w]
        best = min(("static_lru", "static_lfu"), key=lambda c: mean(v[c].values()))
        assert best == e["better_static"]
        for c, g in e["minus_better_static"].items():
            for a, b in zip(ci([v[c][k] - v[best][k] for k in sorted(v[c])]), (g["mean_diff"], *g["t_ci"])):
                same(f"synthetic {w} {c}", a, b)
    f = ROOT / "results/r6/r6e.json"
    if f.exists():
        e = json.loads(f.read_text())
        acc = {}
        for line in open(ROOT / e["run_dir"] / "windows.jsonl"):
            r = json.loads(line)
            if r["after_switch_index"] >= 0:
                acc.setdefault((r["direction"], r["condition"], r["seed"]), []).append(r["misses"] / r["requests"])
        seeds = sorted({k[2] for k in acc})
        for d, g in e["directions"].items():
            for name, a, b in (("stale_minus_static", "stock", "static_warm"), ("lazy_minus_stale", "lazy", "stock")):
                x = ci([mean(acc[d, a, k]) - mean(acc[d, b, k]) for k in seeds])
                for p, q in zip(x, (g[name]["mean_diff"], *g[name]["t_ci"])):
                    same(f"r6e {d} {name}", p, q)
    print(f"R6: {n} checks, {len(bad)} mismatches", bad[:10])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
