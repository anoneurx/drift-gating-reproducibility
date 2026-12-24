"""R5a/R5b analysis (docs/PLAN_R5.md): per-run means, paired by seed, t intervals, Holm over 9 tests.

Usage: python -m experiments.redis.r5_analysis R5A_DIR R5B_DIR   -> results/r5/r5ab.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats as st

from ..common import metadata, results, stats


def holm(p):
    order = np.argsort(p)
    adj, run = np.empty(len(p)), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - k) * p[i]))
        adj[i] = run
    return adj.tolist()


def paired(a, b, seed=20261219):
    d = np.asarray(a) - np.asarray(b)
    t = st.ttest_1samp(d, 0.0)
    ci = t.confidence_interval(0.95)
    bs = stats.paired_bootstrap_ci(a, b, seed)
    return {"mean_diff": float(d.mean()), "t_ci": [float(ci.low), float(ci.high)], "p": float(t.pvalue),
            "bootstrap_ci": [bs["ci_low"], bs["ci_high"]], "n": len(d), "sd_of_diff": float(d.std(ddof=1)),
            "seeds_with_same_sign": int((np.sign(d) == np.sign(d.mean())).sum())}


def load(run):
    runs = defaultdict(list)
    for r in results.read_jsonl(Path(run) / "windows.jsonl"):
        runs[r["direction"], r["condition"], r["seed"]].append(r)
    return runs


def main():
    out, fam = {"servers": {}}, []
    for name, d in (("redis", sys.argv[1]), ("valkey", sys.argv[2])):
        assert (Path(d) / "DONE").exists(), f"{d} is incomplete"
        runs = load(d)
        want = 180 if name == "redis" else 160
        assert len(runs) == want and all(len(v) == 30 for v in runs.values()), (name, len(runs))
        rate = 5000
        bad = [k for k, v in runs.items() if np.mean([r["achieved_rps"] < 0.95 * rate for r in v]) > 0.05]
        seeds = sorted({k[2] for k in runs})
        s = {"run_dir": Path(d).name, "n_runs": len(runs), "seeds": seeds, "invalid_runs_pacing": bad,
             "min_rps": min(r["achieved_rps"] for v in runs.values() for r in v), "directions": {}}
        for dr in ("lru_to_lfu", "lfu_to_lru"):
            conds = sorted({k[1] for k in runs if k[0] == dr})
            m = {c: [float(np.mean([r["miss_ratio"] for r in runs[dr, c, x] if r["after_switch_index"] >= 0]))
                     for x in seeds] for c in conds}
            e = {"mean": {c: float(np.mean(v)) for c, v in m.items()}, "per_seed": m, "minus_static": {}, "minus_stock": {},
                 "per_window_mean": {c: [float(np.mean([r["miss_ratio"] for x in seeds for r in runs[dr, c, x]
                                                        if r["after_switch_index"] == i])) for i in range(10)] for c in conds}}
            for c in conds:
                if c != "static_warm":
                    e["minus_static"][c] = paired(m[c], m["static_warm"])
                if c not in ("static_warm", "stock"):
                    e["minus_stock"][c] = paired(m[c], m["stock"])
                    fam.append((name, dr, c))
            s["directions"][dr] = e
        out["servers"][name] = s
    get = lambda k: out["servers"][k[0]]["directions"][k[1]]["minus_stock"][k[2]]  # noqa: E731
    assert len(fam) == 9, fam
    for k, p in zip(fam, holm([get(k)["p"] for k in fam])):
        get(k)["p_holm_9"] = p
        get(k)["differs"] = bool(p < 0.05 and np.prod(get(k)["t_ci"]) > 0)
    dest = metadata.REPO / "results" / "r5" / "r5ab.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=1) + "\n")
    f = lambda x: f"{100*x['mean_diff']:+.3f} [{100*x['t_ci'][0]:+.3f},{100*x['t_ci'][1]:+.3f}]"  # noqa: E731
    for n, s in out["servers"].items():
        print(n, "runs", s["n_runs"], "invalid", s["invalid_runs_pacing"], "min rps", round(s["min_rps"]))
        for dr, e in s["directions"].items():
            print(" ", dr, {c: round(100 * v, 2) for c, v in e["mean"].items()})
            for c, x in e["minus_static"].items():
                y = e["minus_stock"].get(c)
                print(f"    {c:<9} - static {f(x)}", f"| - stock {f(y)} p_holm {y['p_holm_9']:.2g} signs {y['seeds_with_same_sign']}/{y['n']}" if y else "")


if __name__ == "__main__":
    main()
