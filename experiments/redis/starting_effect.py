"""Split the R3 and R4b results on the synthetic workloads into starting-policy and switching effects,
and list pacing failures of all runs. Added in the revision; reads raw windows only.

Usage: python -m experiments.redis.starting_effect   -> results/r5/starting_effect.json
"""
import json
from collections import defaultdict

import numpy as np

from ..common import metadata, results
from .r5_analysis import paired

R = metadata.REPO / "results"
RUNS = {"r3": "r3/20261218T224220Z", "r3_repeat": "r3/20261219T024121Z", "r4b": "r4b/20261219T014943Z",
        "r4b_repeat": "r4b_traces_repeat/20261219T030459Z"}
SYN = ("popularity_shift", "scan_bursts")


def main():
    out = {}
    for name, d in RUNS.items():
        g = defaultdict(list)
        for r in results.read_jsonl(R / d / "windows.jsonl"):
            g[r["workload"], r["condition"], r["seed"]].append(r)
        fails = defaultdict(lambda: [0, 0])
        for (w, _, _), v in g.items():
            k = "synthetic" if w in SYN else "traces"
            rate = 5000 if w in SYN else 20000
            fails[k][0] += bool(np.mean([r["achieved_rps"] < 0.95 * rate for r in v]) > 0.05)
            fails[k][1] += 1
        e = {"pacing_failed_of": dict(fails), "workloads": {}}
        for w in SYN:
            m = defaultdict(dict)
            for (ww, c, s), v in g.items():
                if ww == w:
                    m[c][s] = float(np.mean([r["miss_ratio"] for r in v if r["window"] >= 5]))
            if not m:
                continue
            m = {c: [v[s] for s in sorted(v)] for c, v in m.items()}
            best = min(("static_lru", "static_lfu"), key=lambda c: np.mean(m[c]))
            e["workloads"][w] = {"better_static": best, "mean": {c: float(np.mean(v)) for c, v in m.items()}, "conditions": {
                c: {"starting_policy_effect": float(np.mean(m["static_lru"]) - np.mean(m[best])),
                    "switching_effect": paired(m[c], m["static_lru"]), "total": paired(m[c], m[best]),
                    "switches": [sum(a["policy"] != b["policy"] for a, b in zip(v, v[1:]))
                                 for (ww, cc, _), v in sorted(g.items()) if (ww, cc) == (w, c)]}
                for c in m if not c.startswith("static")}}
        out[name] = e
    (R / "r5" / "starting_effect.json").write_text(json.dumps(out, indent=1) + "\n")
    for n, e in out.items():
        print(n, e["pacing_failed_of"])
        for w, x in e["workloads"].items():
            for c, y in x["conditions"].items():
                print(" ", w, c, *(f"{100 * z:.2f}" for z in (y["starting_policy_effect"], y["switching_effect"]["mean_diff"],
                                                              *y["switching_effect"]["t_ci"], y["total"]["mean_diff"], *y["total"]["t_ci"])), y["switches"])


if __name__ == "__main__":
    main()
