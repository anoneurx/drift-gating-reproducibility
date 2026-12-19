"""R5c (larger memory) and R5d (production traces, controllers that switch). See docs/PLAN_R5.md.

Usage: python -m experiments.redis.r5cd --config experiments/redis/configs/r5c.yaml [--smoke]
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results
from . import replay_batch as rb
from .replay import calibrate_maxmemory
from .server import BUILDS
from .workloads import hotset
from .workloads.realtraces import DIR

LRU, LFU = "allkeys-lru", "allkeys-lfu"
OTHER = {LRU: LFU, LFU: LRU}


def job_switch(a):
    cfg, seed, d, cond, run_dir = a
    w = cfg["workload"]
    build, tr = cfg["conditions"][cond]
    hot = hotset.hot_set(seed, w["keyspace"], w["hot_keys"])
    pre = cfg["windows_before_switch"]
    ctl = rb.Static(d["to"]) if cond == "static_warm" else rb.SwitchAt(d["from"], d["to"], pre)
    rows, sw = rb.replay(
        variant=build, run_dir=run_dir, name=f"{d['name']}-{cond}-seed{seed}",
        settings=dict(cfg["server"], **({"lru-translate": tr} if tr else {})), controller=ctl,
        window_keys=lambda i: hotset.window_requests(seed, i, cfg["window_requests"], w["keyspace"], hot, w["hot_fraction"]),
        n_windows=pre + cfg["windows_after_switch"], rate=cfg["rate_rps"], batch=cfg["batch"],
        per_call=cfg["per_call"], value_bytes=w["value_bytes"])
    tag = {"seed": seed, "direction": d["name"], "condition": cond}
    for r in rows:
        r.update(tag, after_switch_index=r["window"] - pre)
    return tag, rows, sw


def controller(kind, cfg, cap, sched, seed):
    o = cfg["window_controller"]
    win = lambda s: rb.Online(s, OTHER[s], o["warmup"], o["hysteresis"], o["cooldown"])  # noqa: E731
    p, s = cfg["probe_controller"], cfg["shadow_controller"]
    return {"static_lru": lambda: rb.Static(LRU), "static_lfu": lambda: rb.Static(LFU),
            "schedule_stock": lambda: rb.Schedule(sched), "schedule_lazy": lambda: rb.Schedule(sched),
            "window_from_lru": lambda: win(LRU), "window_from_lfu": lambda: win(LFU),
            "probe_from_lru": lambda: rb.Probe(LRU, LFU, **p), "probe_from_lfu": lambda: rb.Probe(LFU, LRU, **p),
            "shadow_from_lru": lambda: rb.Shadow(LRU, cap, seed=seed, **s)}[kind]()


def job_trace(a):
    cfg, name, frac, cap, mm, seed, cond, sched, run_dir = a
    ids = np.load(DIR / f"{name}.npy", mmap_mode="r")
    n = cfg["window_requests"]
    stock = cond.startswith("static") or cond.endswith("_stock")
    rows, sw = rb.replay(
        variant="stock" if stock else cfg["patched_build"], run_dir=run_dir, name=f"{name}-{frac}-{cond}-seed{seed}",
        settings=dict(cfg["server"], maxmemory=mm, **({} if stock else {"lru-translate": "lazy"})),
        controller=controller(cond, cfg, cap, sched, seed), window_keys=lambda i: np.asarray(ids[i * n:(i + 1) * n]),
        n_windows=len(ids) // n, rate=cfg["rate_rps"], batch=cfg["batch"], per_call=cfg["per_call"],
        value_bytes=cfg["value_bytes"])
    tag = {"seed": seed, "trace": name, "cache_fraction": frac, "condition": cond}
    for r in rows:
        r.update(tag)
    return tag, rows, sw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text())
    run_dir = results.new_run_dir(("smoke/" if args.smoke else "") + cfg["results_name"])
    results.save_config(run_dir, args.config)
    meta, trace = {}, "cache_fractions" in cfg
    if trace:
        sel = json.loads((DIR / "selection.json").read_text())
        (run_dir / "selection.json").write_text(json.dumps(sel, indent=1) + "\n")
        names = [c for c in sel["candidates"] if c["selected"]]
        if cfg.get("max_traces"):
            names = names[:cfg["max_traces"]]
        for c in names:
            if metadata.sha256_file(DIR / f"{c['trace']}.npy") != c["npy_sha256"]:
                raise RuntimeError(f"{c['trace']}: hash mismatch")
        _, per_key, base = calibrate_maxmemory("stock", run_dir, 1, cfg["value_bytes"], cfg["server"])
        cells = []
        for c in names:
            for f in cfg["cache_fractions"]:
                cap = int(f * c["distinct"])
                cells.append((c["trace"], f, cap, int(base + cap * per_key)))
        meta["cells"] = [dict(zip(("trace", "cache_fraction", "capacity_keys", "maxmemory"), c)) for c in cells]
        builds = {"stock", cfg["patched_build"]}
    else:
        builds = {v[0] for v in cfg["conditions"].values()}
    metadata.write(run_dir / "metadata.json", metadata.collect(seeds=cfg["seeds"], extra=dict(
        meta, **{f"redis_{b}": metadata.redis_build_info(BUILDS / b) for b in sorted(builds)})))
    print(f"results -> {run_dir}", flush=True)
    wf = results.JsonlWriter(run_dir / "windows.jsonl")
    sf = results.JsonlWriter(run_dir / "switches.jsonl")

    def go(fn, jobs):
        out = []
        with ProcessPoolExecutor(max_workers=cfg["parallel_runs"]) as ex:
            for tag, rows, sw in ex.map(fn, jobs):
                for r in rows:
                    wf.write(r)
                for x in sw:
                    sf.write(dict(x, **tag))
                low = sum(r["achieved_rps"] < 0.95 * cfg["rate_rps"] for r in rows)
                print(tag, f"miss {np.mean([r['miss_ratio'] for r in rows]):.4f} switches {len(sw)} "
                      f"slow {low}/{len(rows)}", flush=True)
                out.append((tag, rows))
        return out
    if not trace:
        go(job_switch, [(cfg, s, d, c, run_dir) for s in cfg["seeds"] for d in cfg["directions"] for c in cfg["conditions"]])
    else:
        st = go(job_trace, [(cfg, *c, s, k, None, run_dir) for s in cfg["seeds"] for c in cells
                            for k in ("static_lru", "static_lfu")])
        sched = {}
        for name, f, _, _ in cells:
            m = {k: np.mean([[r["miss_ratio"] for r in rows] for t, rows in st
                             if (t["trace"], t["cache_fraction"], t["condition"]) == (name, f, k)], axis=0)
                 for k in ("static_lru", "static_lfu")}
            sched[name, f] = [LRU if a <= b else LFU for a, b in zip(m["static_lru"], m["static_lfu"])]
        (run_dir / "schedules.json").write_text(json.dumps({f"{n}|{f}": v for (n, f), v in sched.items()}) + "\n")
        go(job_trace, [(cfg, *c, s, k, sched[c[0], c[1]], run_dir) for s in cfg["seeds"] for c in cells
                       for k in cfg["conditions"] if not k.startswith("static")])
    wf.close()
    sf.close()
    (run_dir / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
