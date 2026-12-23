"""R4b decision analysis, by the rule logged in the plan before any R4b miss ratio was read:
synthetic workloads from the first run, trace workloads from the repeat (the first run's traces
missed their request rate). Writes results/r4/r4b_combined.json.

Usage: python -m experiments.redis.r4b_combine FIRST_RUN_DIR REPEAT_RUN_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np

from ..common import metadata, results, stats

CONDS = ("shadow_patched", "shadow_stock", "online_patched", "oracle_patched")
PAIRS = (("shadow_patched", "shadow_stock"), ("shadow_patched", "online_patched"))
SEED = 20261219


def main():
    first, repeat = Path(sys.argv[1]), Path(sys.argv[2])
    runs = [r for r in results.read_jsonl(first / "runs.jsonl") if not r["workload"].endswith("_s202")]
    runs += [r for r in results.read_jsonl(repeat / "runs.jsonl") if r["workload"].endswith("_s202")]
    v = {(r["workload"], r["condition"], r["seed"]): r for r in runs}
    out = {"first_run": first.name, "traces_from": repeat.name, "per_workload": {}, "pooled": {}}
    pool = {c: [] for c in CONDS}
    pool_best = []
    for w in dict.fromkeys(r["workload"] for r in runs):
        seeds = sorted({r["seed"] for r in runs if r["workload"] == w})
        mr = lambda c: [v[w, c, s]["miss_ratio"] for s in seeds]  # noqa: E731
        best = min(("static_lru", "static_lfu"), key=lambda c: np.mean(mr(c)))
        e = {"best_static": best,
             "mean_miss_ratio": {c: float(np.mean(mr(c))) for c in ("static_lru", "static_lfu") + CONDS},
             "switches": {c: [v[w, c, s]["switches"] for s in seeds] for c in CONDS}}
        for c in CONDS:
            e[f"{c}_minus_best_static"] = stats.paired_bootstrap_ci(mr(c), mr(best), SEED)
            pool[c] += mr(c)
        for a, b in PAIRS:
            e[f"{a}_minus_{b}"] = stats.paired_bootstrap_ci(mr(a), mr(b), SEED)
        pool_best += mr(best)
        out["per_workload"][w] = e
    for c in CONDS:
        out["pooled"][f"{c}_minus_best_static"] = stats.paired_bootstrap_ci(pool[c], pool_best, SEED)
    for a, b in PAIRS:
        out["pooled"][f"{a}_minus_{b}"] = stats.paired_bootstrap_ci(pool[a], pool[b], SEED)
    out["decision_shadow_patched_better_pooled"] = \
        out["pooled"]["shadow_patched_minus_best_static"]["ci_high"] < 0
    pacing = {}
    for name, d, traces in (("first_synthetic", first, False), ("first_traces", first, True),
                            ("repeat_traces", repeat, True)):
        target = 20000 if traces else 5000
        q = [r["achieved_rps"] for r in results.read_jsonl(d / "windows.jsonl")
             if r["workload"].endswith("_s202") == traces]
        pacing[name] = {"windows": len(q), "below_95pct": sum(x < 0.95 * target for x in q),
                        "min_rps": min(q)}
    out["pacing"] = pacing
    dest = metadata.REPO / "results" / "r4" / "r4b_combined.json"
    dest.write_text(json.dumps(out, indent=2) + "\n")
    f = lambda x: f"{100*x['mean_diff']:+.2f} ({100*x['ci_low']:+.2f} to {100*x['ci_high']:+.2f})"  # noqa: E731
    for w, e in out["per_workload"].items():
        m = e["mean_miss_ratio"]
        print(f"{w} lru {100*m['static_lru']:.2f} lfu {100*m['static_lfu']:.2f}",
              {c: f(e[c + "_minus_best_static"]) for c in CONDS}, {c: e["switches"][c] for c in CONDS[:3]})
    print("pooled", {k: f(x) for k, x in out["pooled"].items()})
    print("pacing", pacing, "decision", out["decision_shadow_patched_better_pooled"])


if __name__ == "__main__":
    main()
