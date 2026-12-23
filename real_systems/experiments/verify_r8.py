"""Recompute the R8 results from the raw files with separate code (plain Python, no shared analysis functions)
and compare them with results/r7/r8a.json and r8b.json. Also checks the trace selection rule on the .npy files
when they are present. Exits 1 on any difference.
Usage: python -m experiments.verify_r8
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
    sel = json.loads((ROOT / "experiments/redis/traces/r8/selection.json").read_text())
    rule = sel["rule"]
    chosen = [c for c in sel["candidates"] if c["selected"]]
    truth("50 traces selected", len(chosen) == 50)
    for s in ("tencent", "alibaba"):
        truth(f"25 traces from {s}", sum(c["source"] == s for c in chosen) == 25)
    truth("traces distinct", len({c["npy_sha256"] for c in chosen}) == 50)
    for c in sel["candidates"]:
        ok = c["requests"] >= rule["first_requests"] and c["distinct"] <= rule["max_distinct_per_request"] * rule["first_requests"]
        truth(f"rule {c['trace']}", ok or not c["selected"])
    old = set()
    for d in ("r6", "r7"):
        old |= {c.get("npy_sha256") for c in json.loads((ROOT / f"experiments/redis/traces/{d}/selection.json").read_text())["candidates"]}
        old |= {c.get("file") for c in json.loads((ROOT / f"experiments/redis/traces/{d}/selection.json").read_text())["candidates"]}
    truth("no trace or file shared with R6a or R7a", not old & ({c["npy_sha256"] for c in chosen} | {c["file"] for c in sel["candidates"]}))
    checked = 0
    for c in chosen:
        f = ROOT / "experiments/redis/traces/r8" / f"{c['trace']}.npy"
        if f.exists():
            truth(f"sha256 {c['trace']}", hashlib.sha256(f.read_bytes()).hexdigest() == c["npy_sha256"])
            checked += 1
    return chosen, checked


NEW, OLD = "ledger5_from_lfu", "ledger_from_lfu"
CONDS = ("static_lru", "static_lfu", OLD, NEW)


def r8a(chosen):
    s = json.loads((ROOT / "results/r8/r8a.json").read_text())
    rs = [json.loads(x) for x in open(ROOT / s["run_dirs"][0] / "runs.jsonl")]
    key = lambda r: (r["workload"], r["cache_fraction"], r["condition"], r["seed"])  # noqa: E731
    if len(s["run_dirs"]) > 1:
        rep = {key(r): r for r in (json.loads(x) for x in open(ROOT / s["run_dirs"][1] / "runs.jsonl"))}
        slow = {key(r) for r in rs if sum(x < 0.95 * 20000 for x in r["rps"]) / len(r["rps"]) > 0.05}
        truth("repeated runs are the invalid ones", slow == set(rep))
        rs = [rep.get(key(r), r) for r in rs]
    truth("800 runs", len(rs) == 800 and len({key(r) for r in rs}) == 800)
    truth("runs use the selected traces", {r["workload"] for r in rs} == {c["trace"] for c in chosen})
    cells = {}
    for r in rs:
        c = cells.setdefault((r["workload"], r["cache_fraction"]), {}).setdefault(r["condition"], {})
        c[r["seed"]] = sum(r["misses"][5:]) / (r["window_requests"] * (len(r["misses"]) - 5))
        p = r["policy"]
        truth("switches", [i for i in range(1, len(p)) if p[i] != p[i - 1]] == r["switch_windows"])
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
        for c in CONDS:
            e = saved["behind_best"][c]
            for a, b in zip(ci(per_trace(lambda v: v[c] - min(v["static_lru"], v["static_lfu"]))), (e["mean_diff"], *e["t_ci"], e["p"])):
                same(f"{name} behind best {c}", a, b)
        out = {}
        for c in (OLD, "static_lfu", "static_lru"):
            d = per_trace(lambda v: v[NEW] - v[c])
            e = saved["new_minus"][c]
            x = ci(d)
            for a, b in zip(x, (e["mean_diff"], *e["t_ci"], e["p"])):
                same(f"{name} new minus {c}", a, b)
            same(f"{name} traces better {c}", sum(v < 0 for v in d), e["traces_better"])
            out[c] = (x[3], e)
        return out

    ps = check("all", lambda w: True, s["pooled"])
    order = sorted(ps, key=lambda c: ps[c][0])
    run = 0.0
    for i, c in enumerate(order):
        run = max(run, min(1.0, (3 - i) * ps[c][0]))
        same(f"Holm {c}", run, ps[c][1]["p_holm"])
    P = s["pooled"]
    truth("lower price verdict", (ps[OLD][1]["mean_diff"] < 0 and ps[OLD][1]["p_holm"] < 0.05) == P["lower_price_helps"])
    truth("better than both", all(ps[c][1]["mean_diff"] < 0 and ps[c][1]["p_holm"] < 0.05 for c in ("static_lfu", "static_lru")) == P["better_than_both"])
    for c in ("static_lfu", "static_lru"):
        same(f"gap closed {c}", 1 - P["behind_best"][NEW]["mean_diff"] / P["behind_best"][c]["mean_diff"], P["gap_closed"][c])
    for src, saved in s["by_source"].items():
        check(src, lambda w, src=src: w.startswith(src + "_"), saved)


def r8b():
    e = json.loads((ROOT / "results/r8/r8b.json").read_text())
    d = ROOT / e["run_dir"]
    truth("r8b done", (d / "DONE").exists())
    acc, rate = {}, {}
    for line in open(d / "windows.jsonl"):
        r = json.loads(line)
        k = (r["condition"], r["seed"])
        rate.setdefault(k, []).append(r["achieved_rps"] < 0.95 * 5000)
        if r["after_switch_index"] >= 0:
            acc.setdefault(k, []).append(r["misses"] / r["requests"])
    truth("r8b 40 runs", len(rate) == 40 and all(len(v) == 30 for v in rate.values()))
    truth("r8b no invalid runs", all(sum(v) / len(v) <= 0.05 for v in rate.values()) == (not e["slow_runs"]))
    seeds = sorted({k[1] for k in acc})
    mm = {c: [mean(acc[c, k]) for k in seeds] for c in ("stock", "lazy", "lazy_new", "static_warm")}
    for name, a, b in (("stale_minus_static", "stock", "static_warm"), ("lazy_minus_stale", "lazy", "stock"),
                       ("new_minus_stale", "lazy_new", "stock"), ("new_minus_lazy", "lazy_new", "lazy")):
        x = ci([p - q for p, q in zip(mm[a], mm[b])])
        for p, q in zip(x, (e[name]["mean_diff"], *e[name]["t_ci"], e[name]["p"])):
            same(f"r8b {name}", p, q)
    pen = mean(mm["stock"]) - mean(mm["static_warm"])
    same("share lazy", (mean(mm["stock"]) - mean(mm["lazy"])) / pen, e["share_removed"]["lazy"])
    same("share new", (mean(mm["stock"]) - mean(mm["lazy_new"])) / pen, e["share_removed"]["lazy_new"])


def main():
    chosen, checked = selection()
    r8a(chosen)
    r8b()
    print(f"R8: {n} checks, {len(bad)} mismatches; trace files hashed: {checked} of 50", bad[:10])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
