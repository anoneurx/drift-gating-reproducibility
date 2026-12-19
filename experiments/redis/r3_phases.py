"""R3: static LRU, static LFU, oracle schedule and online controller, on stock and patched Redis,
for workloads with phase changes (two synthetic, ten HAP application traces).

Static runs first; the oracle schedule per workload is then fixed from their per-window mean miss
ratios and saved (oracle.json) before any oracle run.
Decision (plan): is online_patched better than the best static policy (lower overall miss ratio),
with a 95% paired bootstrap CI (over seeds) that excludes zero? Reported per workload and pooled.

Usage: python -m experiments.redis.r3_phases [--smoke] [--seeds ...] [--workloads ...]
"""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results, stats
from . import replay
from .server import BUILDS
from .workloads import phases

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "configs" / "r3.yaml"
TRACES = HERE / "traces"
OTHER = {"allkeys-lru": "allkeys-lfu", "allkeys-lfu": "allkeys-lru"}


def workload_specs(cfg):
    specs = {}
    syn = cfg["synthetic"]
    for name, p in syn["workloads"].items():
        specs[name] = {"kind": "synthetic", "params": p, "rate": syn["rate_rps"], "seeds": syn.get("seeds"),
                       "window": syn["window_requests"], "windows": syn["windows"],
                       "warmup_windows": syn["warmup_windows"], "maxmemory": syn["maxmemory"]}
    t = cfg["traces"]
    rows = phases.select_traces(phases.read_manifest(TRACES / "manifest.csv"), t["max_refs"],
                                t.get("suffix", "_s101"))
    for r in rows:
        refs = int(r["refs"])
        warm = min(100000, refs // 10)
        specs[r["trace"]] = {"kind": "trace", "path": str(TRACES / Path(r["path"]).name), "seeds": t.get("seeds"),
                             "sha256": r["sha256"], "refs": refs, "wss": int(r["wss"]),
                             "rate": t["rate_rps"], "window": t["window_requests"],
                             "windows": math.ceil(refs / t["window_requests"]),
                             "warmup_windows": math.ceil(warm / t["window_requests"]),
                             "capacity_keys": max(1, int(t["capacity_fraction"] * int(r["wss"])))}
    return specs


def window_fn(spec, seed):
    if spec["kind"] == "synthetic":
        f = getattr(phases, list_name(spec))
        return lambda w: f(seed, spec["params"], w, spec["window"])
    trace = phases.load_trace(spec["path"])
    n = spec["window"]
    return lambda w: trace[w * n:(w + 1) * n]


def list_name(spec):
    return "popularity_shift" if "shift_at_window" in spec["params"] else "scan_bursts"


def controller(cond, cfg, oracle, spec=None, seed=0):
    if cond == "static_lru":
        return replay.Static("allkeys-lru")
    if cond == "static_lfu":
        return replay.Static("allkeys-lfu")
    if cond.startswith("oracle"):
        return replay.Schedule(oracle)
    if cond.startswith("shadow"):
        sh = cfg["shadow"]
        return replay.Shadow(sh["start"], spec["capacity_keys"], sample=sh["sample"], ewma=sh["ewma"],
                             margin=sh["margin"], cooldown=sh["cooldown_windows"],
                             warmup=sh["warmup_windows"], seed=seed)
    o = cfg["online"]
    return replay.Online(o["start"], OTHER[o["start"]], o["warmup_windows"], o["hysteresis"],
                         o["cooldown_windows"])


def job(args):
    cfg, wname, spec, seed, cond, oracle, run_dir = args
    patched = cond.endswith("_patched")
    build = cfg.get("patched_build", "patched") if patched else "stock"
    settings = dict(cfg["server"])
    if patched:
        settings["lru-translate"] = cfg["patched_translate"]
        settings.update(cfg.get("patched_extra", {}))
    settings["maxmemory"] = spec["maxmemory"]
    rows, sw, _ = replay.replay(
        variant=build, run_dir=run_dir, name=f"{wname}-{cond}-seed{seed}", settings=settings,
        controller=controller(cond, cfg, oracle, spec, seed), window_keys=window_fn(spec, seed),
        n_windows=spec["windows"], rate=spec["rate"], batch=cfg["batch"],
        value_bytes=cfg["value_bytes"])
    ev = [r for r in rows if r["window"] >= spec["warmup_windows"]]
    req = sum(r["requests"] for r in ev)
    summary = {"workload": wname, "condition": cond, "seed": seed,
               "miss_ratio": sum(r["misses"] for r in ev) / req if req else float("nan"),
               "evaluated_requests": req, "switches": len(sw),
               "translate_usec_total": sum(max(0, s["lru_translate_usec"]) for s in sw),
               "achieved_rps_mean": float(np.mean([r["achieved_rps"] for r in rows])),
               "achieved_rps_min": float(min(r["achieved_rps"] for r in rows)),
               "batch_rtt_p99_ms_max": float(max(r["batch_rtt_p99_ms"] for r in rows)),
               "batch_rtt_p99_ms_median": float(np.median([r["batch_rtt_p99_ms"] for r in rows])),
               "evicted_keys": sum(r["evicted_keys"] for r in rows)}
    for r in rows:
        r.update({"workload": wname, "condition": cond, "seed": seed})
    return summary, rows, sw


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--workloads", nargs="*")
    ap.add_argument("--config", default=str(CONFIG))
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(args.config).read_text())
    seeds = args.seeds or cfg["seeds"]
    specs = workload_specs(cfg)
    if args.workloads:
        specs = {k: v for k, v in specs.items() if k in args.workloads}
    def seeds_of(spec):
        return args.seeds or spec.get("seeds") or seeds
    run_dir = results.new_run_dir(("smoke/" if args.smoke else "") + cfg.get("results_name", "r3"))
    results.save_config(run_dir, args.config)

    # Calibrate maxmemory for the trace workloads (cache of capacity_keys keys).
    calib = {}
    for name, s in specs.items():
        if s["kind"] == "trace":
            mm, per_key, base = replay.calibrate_maxmemory("stock", run_dir, s["capacity_keys"],
                                                           cfg["value_bytes"], cfg["server"])
            s["maxmemory"] = mm
            calib[name] = {"capacity_keys": s["capacity_keys"], "maxmemory": mm,
                           "per_key_bytes": per_key, "empty_used_memory": base}
        elif any(c.startswith("shadow") for c in cfg["conditions"]):
            # Synthetic: fixed maxmemory; capacity in keys for the shadow controller.
            _, per_key, base = replay.calibrate_maxmemory("stock", run_dir, 1, cfg["value_bytes"],
                                                          cfg["server"])
            mm_bytes = int(str(s["maxmemory"]).lower().rstrip("mb")) * 1024 * 1024
            s["capacity_keys"] = int((mm_bytes - base) / per_key)
            calib[name] = {"capacity_keys": s["capacity_keys"], "maxmemory": s["maxmemory"],
                           "per_key_bytes": per_key, "empty_used_memory": base}
    metadata.write(run_dir / "metadata.json", metadata.collect(seeds=seeds, extra={
        "redis_stock": metadata.redis_build_info(BUILDS / "stock"),
        "redis_patched": metadata.redis_build_info(BUILDS / cfg.get("patched_build", "patched")),
        "seeds_per_workload": {k: seeds_of(v) for k, v in specs.items()},
        "workloads": {k: {kk: vv for kk, vv in v.items() if kk != "params"} for k, v in specs.items()},
        "calibration": calib}))
    print(f"results -> {run_dir}", flush=True)

    summaries = []
    wr = results.JsonlWriter(run_dir / "windows.jsonl")
    sr = results.JsonlWriter(run_dir / "runs.jsonl")
    swr = results.JsonlWriter(run_dir / "switches.jsonl")

    def run_all(jobs):
        with ProcessPoolExecutor(max_workers=cfg["parallel_runs"]) as ex:
            for s, rows, sw in ex.map(job, jobs):
                for r in rows:
                    wr.write(r)
                for x in sw:
                    swr.write(dict(x, workload=s["workload"], condition=s["condition"], seed=s["seed"]))
                sr.write(s)
                summaries.append(s)
                print(f"{s['workload']} {s['condition']} seed {s['seed']}: miss {s['miss_ratio']:.4f} "
                      f"switches {s['switches']} rps_min {s['achieved_rps_min']:.0f}", flush=True)

    run_all([(cfg, w, s, seed, c, None, run_dir) for w, s in specs.items() for seed in seeds_of(s)
             for c in ("static_lru", "static_lfu")])
    # Oracle schedules from the static runs' per-window miss ratios.
    win = results.read_jsonl(run_dir / "windows.jsonl")
    oracle = {}
    for w, s in specs.items():
        sched = []
        for i in range(s["windows"]):
            m = {c: np.mean([r["miss_ratio"] for r in win if r["workload"] == w and r["condition"] == c
                             and r["window"] == i]) for c in ("static_lru", "static_lfu")}
            sched.append("allkeys-lru" if m["static_lru"] <= m["static_lfu"] else "allkeys-lfu")
        oracle[w] = sched
    (run_dir / "oracle.json").write_text(json.dumps(oracle) + "\n")
    run_all([(cfg, w, s, seed, c, oracle[w], run_dir) for w, s in specs.items() for seed in seeds_of(s)
             for c in cfg["conditions"] if not c.startswith("static")])
    wr.close(); sr.close(); swr.close()

    # Analysis
    bs = cfg["bootstrap_seed"]
    analysis = {"per_workload": {}, "pooled": {}}
    pooled = {c: [] for c in cfg["conditions"]}
    pooled_best = []
    switched = [c for c in cfg["conditions"] if not c.startswith("static")]
    pairs = cfg.get("compare_pairs", [["online_patched", "online_stock"], ["oracle_patched", "oracle_stock"]])
    decision = cfg.get("decision_condition", "online_patched")
    for w in specs:
        def v(c, w=w):
            return [next(s["miss_ratio"] for s in summaries if s["workload"] == w and s["condition"] == c
                         and s["seed"] == seed) for seed in seeds_of(specs[w])]
        best = min(("static_lru", "static_lfu"), key=lambda c: np.mean(v(c)))
        e = {"best_static": best, "mean_miss_ratio": {c: float(np.mean(v(c))) for c in cfg["conditions"]},
             "oracle_switches": sum(1 for a, b in zip(oracle[w], oracle[w][1:]) if a != b)}
        for c in switched:
            e[f"{c}_minus_best_static"] = stats.paired_bootstrap_ci(v(c), v(best), bs)
        for a, b in pairs:
            e[f"{a}_minus_{b}"] = stats.paired_bootstrap_ci(v(a), v(b), bs)
        ci = e[f"{decision}_minus_best_static"]
        e[f"{decision}_better_than_best_static"] = ci["ci_high"] < 0
        analysis["per_workload"][w] = e
        for c in cfg["conditions"]:
            pooled[c] += v(c)
        pooled_best += v(best)
    for c in switched:
        analysis["pooled"][f"{c}_minus_best_static"] = stats.paired_bootstrap_ci(pooled[c], pooled_best, bs)
    analysis["pooled"]["note"] = ("pairs are (workload, seed); best static chosen per workload; "
                                  "resampling treats pairs as independent")
    analysis[f"decision_{decision}_better_pooled"] = \
        analysis["pooled"][f"{decision}_minus_best_static"]["ci_high"] < 0
    (run_dir / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n")
    results.write_csv(run_dir / "runs.csv", summaries)
    (run_dir / "DONE").write_text("complete\n")
    print(json.dumps(analysis["pooled"], indent=1))


if __name__ == "__main__":
    main()
