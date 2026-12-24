"""R10: one LRU->LFU switch on production traces (docs/PLAN_R10_R13.md).

Usage: python -m experiments.redis.r10_trace_switch [--smoke] [--resume RUN_DIR]
First million requests of 39 traces (14 of R5d, 25 of R6a), two cache sizes, three conditions, one run each.
"""
import argparse
import json
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from ..common import metadata, results
from . import replay_batch as rb
from .trace_tools import dense, fit_memory
from .replay import calibrate_maxmemory
from .server import BUILDS

HERE = Path(__file__).resolve().parent
LRU, LFU = "allkeys-lru", "allkeys-lfu"
CFG = {"server": {"hz": 10, "maxmemory-samples": 5, "lfu-log-factor": 10, "lfu-decay-time": 1}, "value_bytes": 256,
       "rate_rps": 20000, "window_requests": 20000, "batch": 200, "per_call": 20, "max_requests": 1000000,
       "switch_window": "middle: floor(windows/2)", "cache_fractions": [0.1, 0.3], "parallel_runs": 5, "seed": 1,
       "conditions": {"static_lfu": ["stock", {}], "stale": ["stock", {}],
                      "lazy15": ["patched4", {"lru-translate": "lazy", "lru-translate-max": 15}]}}


def ids_of(path):
    return dense(np.load(path)[:CFG["max_requests"]])


def job(a):
    name, path, frac, cap, mm, cond, run_dir, limit = a
    ids, n = ids_of(path)[:limit], CFG["window_requests"]
    at = len(ids) // n // 2
    build, extra = CFG["conditions"][cond]
    ctl = rb.Static(LFU) if cond == "static_lfu" else rb.SwitchAt(LRU, LFU, at)
    rows, sw = rb.replay(variant=build, run_dir=run_dir, name=f"{name}-{frac}-{cond}",
                         settings=dict(CFG["server"], maxmemory=mm, **extra), controller=ctl,
                         window_keys=lambda i: ids[i * n:(i + 1) * n], n_windows=len(ids) // n, rate=CFG["rate_rps"],
                         batch=CFG["batch"], per_call=CFG["per_call"], value_bytes=CFG["value_bytes"])
    return {"workload": name, "cache_fraction": frac, "condition": cond, "switch_at": at, "misses": [r["misses"] for r in rows],
            "rps": [round(r["achieved_rps"]) for r in rows], "keys": [r["keys"] for r in rows],
            "switch_windows": [x["window"] for x in sw], "t_end_unix": rows[-1]["t_end_unix"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--resume")
    a = ap.parse_args()
    traces = {}
    for d in ("real", "r6"):
        for c in json.loads((HERE / "traces" / d / "selection.json").read_text())["candidates"]:
            if c["selected"]:
                p = HERE / "traces" / d / f"{c['trace']}.npy"
                assert metadata.sha256_file(p) == c["npy_sha256"], p
                traces[c["trace"]] = p
    names = sorted(traces)[:2] if a.smoke else sorted(traces)
    if a.resume:
        run_dir = Path(a.resume).resolve()
        cells = json.loads((run_dir / "cells.json").read_text())
    else:
        run_dir = results.new_run_dir(("smoke/" if a.smoke else "") + "r10")
        (run_dir / "config.json").write_text(json.dumps(CFG, indent=1) + "\n")
        _, per_key, base = calibrate_maxmemory("stock", run_dir, 1, CFG["value_bytes"], CFG["server"])
        cells = []
        for w in names:
            d = len(np.unique(ids_of(traces[w])))
            for f in CFG["cache_fractions"]:
                cap = max(100, int(f * d))
                cells.append([w, f, cap, *fit_memory(cap, CFG, run_dir, f"fit-{w}-{f}", base, per_key)])
        (run_dir / "cells.json").write_text(json.dumps(cells) + "\n")
        metadata.write(run_dir / "metadata.json", metadata.collect(seeds=[CFG["seed"]], extra={
            f"redis_{b}": metadata.redis_build_info(BUILDS / b) for b in ("stock", "patched4")}))
    out = run_dir / "runs.jsonl"
    have = {(r["workload"], r["cache_fraction"], r["condition"]) for r in results.read_jsonl(out)} if out.exists() else set()
    jobs = [(w, str(traces[w]), f, cap, mm, c, run_dir, 200000 if a.smoke else None) for w, f, cap, mm, _ in cells for c in CFG["conditions"]
            if (w, f, c) not in have]
    jobs.sort(key=lambda j: (j[0], j[2], zlib.crc32(f"{j[0]}{j[2]}{j[5]}".encode())))
    print(f"{len(jobs)} runs -> {run_dir}", flush=True)
    with out.open("a") as fh, ProcessPoolExecutor(CFG["parallel_runs"]) as ex:
        for fu in as_completed([ex.submit(job, j) for j in jobs]):
            r = fu.result()
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            print(r["workload"], r["cache_fraction"], r["condition"], "slow", sum(x < 0.95 * CFG["rate_rps"] for x in r["rps"]), flush=True)
    (run_dir / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
