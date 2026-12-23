"""Recompute the R7 results from the raw files with separate code (plain Python, no shared analysis functions)
and compare them with results/r7/r7a.json and r7b.json. Also checks the trace selection rule on the .npy files
when they are present. Exits 1 on any difference.
Usage: python -m experiments.verify_r7
"""
import hashlib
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


def truth(name, ok):
    global n
    n += 1
    if not ok:
        bad.append(name)


def mean(x):
    x = list(x)
    return math.fsum(x) / len(x)


def ci(x):
    m = mean(x)
    sd = math.sqrt(math.fsum((v - m) ** 2 for v in x) / (len(x) - 1))
    h = tdist.ppf(0.975, len(x) - 1) * sd / math.sqrt(len(x))
    p = 2 * tdist.sf(abs(m) / (sd / math.sqrt(len(x))), len(x) - 1)
    return m, m - h, m + h, p


def selection():
    sel = json.loads((ROOT / "experiments/redis/traces/r7/selection.json").read_text())
    rule = sel["rule"]
    chosen = [c for c in sel["candidates"] if c["selected"]]
    truth("90 traces selected", len(chosen) == 90)
    for s in ("cloudphysics", "tencent", "alibaba"):
        truth(f"30 traces from {s}", sum(c["source"] == s for c in chosen) == 30)
    truth("traces distinct", len({c["trace"] for c in chosen}) == 90 and len({c["npy_sha256"] for c in chosen}) == 90)
    for c in sel["candidates"]:
        ok = c["requests"] >= rule["first_requests"] and c["distinct"] <= rule["max_distinct_per_request"] * rule["first_requests"]
        truth(f"rule {c['trace']}", ok == c["selected"] or (ok and not c["selected"]))
    r6 = json.loads((ROOT / "experiments/redis/traces/r6/selection.json").read_text()) if (ROOT / "experiments/redis/traces/r6/selection.json").exists() else None
    if r6:
        old = {c.get("npy_sha256") for c in r6["candidates"] if c.get("selected")}
        truth("no trace shared with R6", not old & {c["npy_sha256"] for c in chosen})
    d = ROOT / "experiments/redis/traces/r7"
    checked = 0
    for c in chosen:
        f = d / f"{c['trace']}.npy"
        if f.exists():
            truth(f"sha256 {c['trace']}", hashlib.sha256(f.read_bytes()).hexdigest() == c["npy_sha256"])
            checked += 1
    return chosen, checked


def r7a(chosen):
    s = json.loads((ROOT / "results/r7/r7a.json").read_text())
    rs = [json.loads(x) for x in open(ROOT / s["run_dirs"][0] / "runs.jsonl")]
    truth("1440 runs", len(rs) == 1440)
    truth("runs use the selected traces", {r["workload"] for r in rs} == {c["trace"] for c in chosen})
    slow = [r for r in rs if sum(x < 0.95 * 20000 for x in r["rps"]) / len(r["rps"]) > 0.05]
    truth("no invalid runs", not slow and not s["pacing"]["slow_runs"])
    cells = {}
    for r in rs:
        c = cells.setdefault((r["workload"], r["cache_fraction"]), {}).setdefault(r["condition"], {})
        truth("run once", r["seed"] not in c)
        c[r["seed"]] = sum(r["misses"][5:]) / (r["window_requests"] * (len(r["misses"]) - 5))
        p = r["policy"]
        truth(f"switches {r['workload']}", [i for i in range(1, len(p)) if p[i] != p[i - 1]] == r["switch_windows"])
        if r["condition"].startswith("static"):
            truth("static never switches", len(set(p)) == 1)
    m = {k: {c: mean(v.values()) for c, v in d.items()} for k, d in cells.items()}
    for e in s["cells"]:
        for c, v in e["mean"].items():
            same(f"cell {e['workload']} {e['cache_fraction']} {c}", m[e["workload"], e["cache_fraction"]][c], v)

    def check(name, keep, saved):
        traces = sorted({k[0] for k in m if keep(k[0])})

        def per_trace(f):
            return [mean(f(v) for k, v in m.items() if k[0] == w) for w in traces]
        same(f"{name} traces", len(traces), saved["n_traces"])
        for c in ("static_lru", "static_lfu", "ledger_from_lfu", "shadow_from_lfu"):
            x = ci(per_trace(lambda v: v[c] - min(v["static_lru"], v["static_lfu"])))
            e = saved["behind_best"][c]
            for a, b in zip(x, (e["mean_diff"], *e["t_ci"], e["p"])):
                same(f"{name} behind best {c}", a, b)
        ps = {}
        for c in ("static_lru", "static_lfu", "shadow_from_lfu"):
            d = per_trace(lambda v: v["ledger_from_lfu"] - v[c])
            x = ci(d)
            e = saved["ledger_minus"][c]
            for a, b in zip(x, (e["mean_diff"], *e["t_ci"], e["p"])):
                same(f"{name} ledger minus {c}", a, b)
            same(f"{name} traces better {c}", sum(v < 0 for v in d), e["traces_better"])
            ps[c] = (x[3], e)
        return ps

    ps = check("all", lambda w: True, s["pooled"])
    # Holm over the two planned tests
    order = sorted(("static_lfu", "static_lru"), key=lambda c: ps[c][0])
    run = 0.0
    for i, c in enumerate(order):
        run = max(run, min(1.0, (2 - i) * ps[c][0]))
        same(f"Holm {c}", run, ps[c][1]["p_holm"])
    both = all(ps[c][1]["mean_diff"] < 0 and ps[c][1]["p_holm"] < 0.05 for c in order)
    truth("better than both", both == s["pooled"]["better_than_both"])
    ni = s["pooled"]["non_inferior"]
    truth("non-inferiority verdict", (ni["upper_95"] < 0.0025) == ni["holds"] and ni["margin"] == 0.0025)
    for src, saved in s["by_source"].items():
        check(src, lambda w, src=src: w.startswith(src + "_"), saved)


def r7b():
    s = json.loads((ROOT / "results/r7/r7b.json").read_text())
    truth("three R7b jobs", sorted(s) == ["arm_redis", "arm_valkey", "x86_valkey"])
    for job, e in s.items():
        d = ROOT / e["run_dir"]
        truth(f"{job} done", (d / "DONE").exists())
        acc, rate = {}, {}
        for line in open(d / "windows.jsonl"):
            r = json.loads(line)
            k = (r["direction"], r["condition"], r["seed"])
            rate.setdefault(k, []).append(r["achieved_rps"] < 0.95 * 5000)
            if r["after_switch_index"] >= 0:
                acc.setdefault(k, []).append(r["misses"] / r["requests"])
        truth(f"{job} 48 runs", len(rate) == 48 and all(len(v) == 30 for v in rate.values()))
        truth(f"{job} no invalid runs", all(sum(v) / len(v) <= 0.05 for v in rate.values()) and not e["slow_runs"])
        seeds = sorted({k[2] for k in acc})
        for dr, g in e["directions"].items():
            for name, a, b in (("stale_minus_static", "stock", "static_warm"), ("lazy_minus_stale", "lazy", "stock")):
                x = ci([mean(acc[dr, a, k]) - mean(acc[dr, b, k]) for k in seeds])
                for p, q in zip(x, (g[name]["mean_diff"], *g[name]["t_ci"], g[name]["p"])):
                    same(f"{job} {dr} {name}", p, q)


def main():
    chosen, checked = selection()
    r7a(chosen)
    r7b()
    print(f"R7: {n} checks, {len(bad)} mismatches; trace files hashed: {checked} of 90", bad[:10])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
