"""R2: stock vs eager vs lazy translation of the lru field on a policy switch.

Part A: miss-ratio transient after one switch (R1 step 3 workload), p50/p99 single-request latency
around the switch, server-side translation time, memory before/after. 5 seeds, both directions.
Part B: translation time (server-side lru_translate_usec and CONFIG SET round trip) as key count grows.

Usage: python -m experiments.redis.r2_translation [--smoke] [--seeds ...] [--part A|B|AB]
"""
import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results, stats
from . import replay
from .server import BUILDS, RedisServer
from .workloads import hotset

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "configs" / "r2.yaml"


def part_a_job(args):
    cfg, seed, d, cond, run_dir = args
    build, translate = cfg["conditions"][cond][:2]
    extra = cfg["conditions"][cond][2] if len(cfg["conditions"][cond]) > 2 else {}
    w = cfg["workload"]
    pre, post = cfg["windows_before_switch"], cfg["windows_after_switch"]
    hot = hotset.hot_set(seed, w["keyspace"], w["hot_keys"])
    settings = dict(cfg["server"])
    if translate:
        settings["lru-translate"] = translate
    settings.update(extra)
    if cond == "static_warm":
        ctl = replay.Static(d["to"])
    else:
        ctl = replay.SwitchAt(d["from"], d["to"], pre)
    lp = cfg.get("latency_probe")
    probe = None if cond == "static_warm" or not lp else {
        "window": pre, "rate": lp["rate_rps"], "keys": hot, "before_s": lp["before_s"],
        "after_s": lp["after_s"]}
    rows, sw, samples = replay.replay(
        variant=build, run_dir=run_dir, name=f"{d['name']}-{cond}-seed{seed}", settings=settings,
        controller=ctl,
        window_keys=lambda i: hotset.window_requests(seed, i, cfg["window_requests"], w["keyspace"],
                                                     hot, w["hot_fraction"]),
        n_windows=pre + post, rate=cfg["rate_rps"], batch=cfg["batch"],
        value_bytes=w["value_bytes"], probe=probe)
    lat = {}
    if sw and samples:
        t_sw = sw[0]["t_unix"]
        a, base = lp["around_switch_s"], lp["baseline_offset_s"]
        near = [l for t, l in samples if abs(t - t_sw) <= a]
        ref = [l for t, l in samples if abs(t - (t_sw - base)) <= a]
        lat = {"n_near": len(near), "n_base": len(ref),
               "near_p50_ms": float(np.percentile(near, 50) * 1e3) if near else None,
               "near_p99_ms": float(np.percentile(near, 99) * 1e3) if near else None,
               "near_max_ms": float(max(near) * 1e3) if near else None,
               "base_p50_ms": float(np.percentile(ref, 50) * 1e3) if ref else None,
               "base_p99_ms": float(np.percentile(ref, 99) * 1e3) if ref else None,
               "base_max_ms": float(max(ref) * 1e3) if ref else None}
    for r in rows:
        r.update({"seed": seed, "direction": d["name"], "condition": cond,
                  "after_switch_index": r["window"] - pre})
    return {"seed": seed, "direction": d["name"], "condition": cond, "rows": rows,
            "switch": sw[0] if sw else None, "latency": lat}


def analyse_a(out, cfg):
    seeds = sorted({o["seed"] for o in out})
    post = cfg["windows_after_switch"]
    bs = cfg["bootstrap_seed"]
    res = {}
    for d in cfg["directions"]:
        def mat(cond):
            m = np.full((len(seeds), post), np.nan)
            for o in out:
                if o["direction"] == d["name"] and o["condition"] == cond:
                    for r in o["rows"]:
                        if 0 <= r["after_switch_index"] < post:
                            m[seeds.index(o["seed"]), r["after_switch_index"]] = r["miss_ratio"]
            return m
        warm = mat("static_warm")
        lo, hi = stats.noise_band(warm)
        dres = {"static_warm_after_mean": float(warm.mean())}
        switched = [c for c in cfg["conditions"] if c != "static_warm"
                    and d["name"] in cfg.get("only", {}).get(c, [d["name"]])]
        for cond in switched:
            m = mat(cond)
            sel = [o for o in out if o["direction"] == d["name"] and o["condition"] == cond]
            sel.sort(key=lambda o: o["seed"])
            dres[cond] = {
                "after_mean_miss_ratio": float(m.mean()),
                "excess_vs_warm_all_after": stats.paired_bootstrap_ci(m.mean(axis=1), warm.mean(axis=1), bs),
                "excess_first_window": stats.paired_bootstrap_ci(m[:, 0], warm[:, 0], bs),
                "settle_window": stats.settle_window(m.mean(axis=0), lo, hi),
                "per_window_mean": [float(x) for x in m.mean(axis=0)],
                "lru_translate_usec": [o["switch"]["lru_translate_usec"] for o in sel],
                "config_set_rtt_ms": [o["switch"]["config_set_rtt_s"] * 1e3 for o in sel],
                "used_memory_delta_bytes": [o["switch"]["used_memory_after"] - o["switch"]["used_memory_before"] for o in sel],
                "latency": [o["latency"] for o in sel]}
        for cond in [c for c in switched if c != "stock"]:
            a = mat(cond).mean(axis=1)
            s = mat("stock").mean(axis=1)
            dres[f"{cond}_minus_stock_after"] = stats.paired_bootstrap_ci(a, s, bs)
        dres["band"] = {"low": [float(x) for x in lo], "high": [float(x) for x in hi]}
        dres["static_warm_per_window_mean"] = [float(x) for x in warm.mean(axis=0)]
        res[d["name"]] = dres
    return res


def part_b(cfg, run_dir, reps):
    b = cfg["blocking"]
    rows = []
    for rep in range(reps):
        for n in b["key_counts"]:
            for d in cfg["directions"]:
                for mode in b["modes"]:
                    build = "stock" if mode == "stock" else "patched"
                    s = {"hz": 10, "maxmemory": 0, "maxmemory-policy": d["from"],
                         "enable-debug-command": "local"}
                    if build == "patched":
                        s["lru-translate"] = mode
                    with RedisServer(build, run_dir, s, name=f"block-{mode}-{d['name']}-{n}") as srv:
                        r = srv.client
                        r.execute_command("DEBUG", "POPULATE", n, "k", b["value_bytes"])
                        time.sleep(1.2)  # let the LRU clock advance past creation
                        mem0 = r.info("memory")
                        t0 = time.time()
                        r.config_set("maxmemory-policy", d["to"])
                        rtt = time.time() - t0
                        st = r.info("stats")
                        mem1 = r.info("memory")
                        row = {"rep": rep, "keys": n, "direction": d["name"], "mode": mode,
                               "dbsize": r.dbsize(), "config_set_rtt_ms": rtt * 1e3,
                               "lru_translate_usec": int(st.get("lru_translate_usec", -1)),
                               "lru_translate_objects": int(st.get("lru_translate_objects", -1)),
                               "used_memory_before": mem0["used_memory"],
                               "used_memory_after": mem1["used_memory"],
                               "used_memory_peak_after": mem1["used_memory_peak"]}
                    rows.append(row)
                    print(f"B rep{rep} {n} {d['name']} {mode}: rtt {row['config_set_rtt_ms']:.2f} ms "
                          f"server {row['lru_translate_usec']} us objects {row['lru_translate_objects']}",
                          flush=True)
    summ = []
    for n in b["key_counts"]:
        for d in cfg["directions"]:
            for mode in b["modes"]:
                rs = [r for r in rows if r["keys"] == n and r["direction"] == d["name"] and r["mode"] == mode]
                if not rs:
                    continue
                e = {"keys": n, "direction": d["name"], "mode": mode,
                     "config_set_rtt_ms": stats.bootstrap_mean_ci([r["config_set_rtt_ms"] for r in rs], cfg["bootstrap_seed"])}
                if mode != "stock":
                    e["lru_translate_usec"] = stats.bootstrap_mean_ci([r["lru_translate_usec"] for r in rs], cfg["bootstrap_seed"])
                summ.append(e)
    return rows, summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--part", default="AB")
    ap.add_argument("--config", default=str(CONFIG))
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(args.config).read_text())
    seeds = args.seeds or cfg["seeds"]
    name = cfg.get("results_name", "r2")
    run_dir = results.new_run_dir(f"smoke/{name}" if args.smoke else name)
    results.save_config(run_dir, args.config)
    builds = sorted({v[0] for v in cfg["conditions"].values()} | ({"stock", "patched"} if "B" in args.part else set()))
    metadata.write(run_dir / "metadata.json", metadata.collect(seeds=seeds, extra={
        f"redis_{b}": metadata.redis_build_info(BUILDS / b) for b in builds}))
    print(f"results -> {run_dir}", flush=True)
    analysis = {}
    if "A" in args.part:
        jobs = [(cfg, s, d, c, run_dir) for s in seeds for d in cfg["directions"] for c in cfg["conditions"]
                if d["name"] in cfg.get("only", {}).get(c, [d["name"]])]
        out = []
        with results.JsonlWriter(run_dir / "windows.jsonl") as wr, \
                results.JsonlWriter(run_dir / "switches.jsonl") as sw, \
                ProcessPoolExecutor(max_workers=cfg["parallel_runs"]) as ex:
            for o in ex.map(part_a_job, jobs):
                for r in o["rows"]:
                    wr.write(r)
                sw.write({k: o[k] for k in ("seed", "direction", "condition", "switch", "latency")})
                out.append(o)
                print(f"A seed {o['seed']} {o['direction']} {o['condition']} done", flush=True)
        analysis["A"] = analyse_a(out, cfg)
    if "B" in args.part:
        reps = 1 if args.smoke else cfg["blocking"]["repetitions"]
        rows, summ = part_b(cfg, run_dir, reps)
        results.write_csv(run_dir / "blocking.csv", rows)
        analysis["B"] = summ
    (run_dir / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n")
    (run_dir / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
