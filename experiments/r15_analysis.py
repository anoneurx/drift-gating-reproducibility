"""Analysis of R15 (docs/PLAN_R15.md): python -m experiments.r15_analysis -> results/r15/r15.json"""
import json
from pathlib import Path

import numpy as np

from .common import results, stats
from .r10_analysis import holm, latency

D = Path(__file__).resolve().parents[1] / "results" / "r15"
SEED = 20261225


def toggles(rows):
    out = {"runs": len(rows), "not_resident": sum(not r["resident_ok"] for r in rows), "cells": {}, "slope_ms_per_gib": {}}
    rows = [r for r in rows if r["resident_ok"]]
    for c in ("mglru_to_classic", "classic_to_mglru"):
        rs = [r for r in rows if r["condition"] == c]
        x, y = np.array([r["lru_pages"] * 4096 / 2**30 for r in rs]), np.array([1e3 * r["toggle_s"] for r in rs])
        rng = np.random.default_rng(SEED)
        boot = [np.polyfit(x[i], y[i], 1)[0] for i in rng.integers(0, len(x), (10_000, len(x)))]
        slope, icept = np.polyfit(x, y, 1)
        out["slope_ms_per_gib"][c] = {"slope": slope, "ci": np.quantile(boot, [.025, .975]).tolist(), "intercept_ms": icept,
                                      "r2": np.corrcoef(x, y)[0, 1] ** 2, "lru_gib_range": [x.min(), x.max()]}
        ctl = "control_mglru" if c.startswith("mglru") else "control_classic"
        for s in sorted({r["size_gib"] for r in rs}):
            a = [r for r in rs if r["size_gib"] == s]
            b = [r["reread_s"] for r in rows if r["size_gib"] == s and r["condition"] == ctl]
            out["cells"][f"{s}|{c}"] = {"toggle_s": stats.bootstrap_mean_ci([r["toggle_s"] for r in a], SEED),
                                        "toggle_ms_max": 1e3 * max(r["toggle_s"] for r in a),
                                        "lru_gib_mean": float(np.mean([r["lru_pages"] for r in a])) * 4096 / 2**30,
                                        "reread_excess_s": stats.unpaired_bootstrap_ci([r["reread_s"] for r in a], b, SEED)}
    return out


def main():
    t, l = results.read_jsonl(D / "toggle.jsonl"), results.read_jsonl(D / "latency.jsonl")
    (D / "runs.jsonl").write_text((D / "latency.jsonl").read_text())  # the name latency() reads
    lat = latency(D)
    (D / "runs.jsonl").unlink()
    keys = [(c, k) for c in lat["cells"] for k in ("p99_us", "max_us")]
    for (c, k), p in zip(keys, holm([lat["cells"][c][k]["p"] for c, k in keys])):
        lat["cells"][c][k]["p_holm"] = p
    for c, e in lat["cells"].items():
        z, name = c.split("|")
        for who, x in (("toggled", name), ("control", "control_mglru" if name.startswith("mglru") else "control_classic")):
            rs = [r for r in l if r["cgroup_mib"] == int(z) and r["condition"] == x]
            e[f"{who}_ms"] = {k: float(np.exp(np.mean(np.log([r["win"]["near"][k] for r in rs])))) / 1e3 for k in ("p99_us", "max_us")}
    lat["killed"] = results.read_jsonl(D / "kills.jsonl") if (D / "kills.jsonl").exists() else []
    other = {n: float(np.median([r["other_cpu_s"] / r["wall_s"] for r in x])) for n, x in (("toggle", t), ("latency", l))}
    out = {"toggle": toggles(t), "latency": lat, "other_programs_processors_median": other}
    (D / "r15.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
