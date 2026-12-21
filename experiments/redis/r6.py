"""R6 runner (docs/PLAN_R6.md). One line of runs.jsonl per finished run; a repeated call with --resume
skips the runs that are already there.
Usage: python -m experiments.redis.r6 traces|synthetic|app|replication|fresh [--smoke] [--resume RUN_DIR] [--repeat-slow RUN_DIR]
--repeat-slow runs the invalid runs of a finished block (more than 5% slow windows) once more, in a new directory.
"""
import argparse
import json
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results
from . import replay_batch as rb
from .ledger import Ledger
from .replay import calibrate_maxmemory
from .server import BUILDS, RedisServer
from .workloads import newtraces, phases

HERE = Path(__file__).resolve().parent
LRU, LFU = "allkeys-lru", "allkeys-lfu"
TRACE_DIR = {"traces": newtraces.DIR, "replication": newtraces.DIR.parent / "r7", "fresh": newtraces.DIR.parent / "r8"}
CONFIG = {"replication": "r7.yaml", "fresh": "r8.yaml"}       # R7a: docs/PLAN_R7.md, R8a: docs/PLAN_R8.md
PREFIX = {"replication": "r7_", "fresh": "r8_"}
KEY = ("workload", "cache_fraction", "condition", "seed")


def ids_of(which, w):
    return np.load(TRACE_DIR[which] / f"{w}.npy") if which in TRACE_DIR else dense(phases.load_trace(HERE / "traces" / f"{w}.bin"))


def dense(x):
    return np.unique(x, return_inverse=True)[1].astype(np.int64)


def controller(cond, cfg, cap, n_ids, rate, seed):
    kind, start = cond.rsplit("_", 1)[0].replace("_from", ""), {"lru": LRU, "lfu": LFU}[cond.rsplit("_", 1)[1]]
    other = LFU if start == LRU else LRU
    if kind == "static":
        return rb.Static(start)
    if kind == "window":
        c = cfg["window"]
        return rb.Online(start, other, c["warmup"], c["hysteresis"], c["cooldown"])
    if kind == "shadow":
        return rb.Shadow(start, cap, seed=seed, **cfg["shadow"])
    return Ledger(start, n_ids, rate, seed=seed, **cfg[kind])      # "ledger" (R6) or "ledger5" (R8, lower price)


def job(a):
    cfg, which, s, w, frac, cap, mm, cond, seed, run_dir = a
    n = s["window_requests"]
    if which == "synthetic":
        gen = {"popularity_shift": phases.popularity_shift, "scan_bursts": phases.scan_bursts}[w]
        raw = [gen(seed, s["workloads"][w], i, n) for i in range(s["windows"])]
        ids = dense(np.concatenate(raw))          # same requests, keys renumbered
    else:
        ids = ids_of(which, w)
    static = cond.startswith("static")
    ctl = controller(cond, cfg, cap, int(ids.max()) + 1, s["rate_rps"], seed)
    rows, sw = rb.replay(
        variant="stock" if static else cfg["patched_build"], run_dir=run_dir, name=f"{w}-{frac}-{cond}-{seed}",
        settings=dict(cfg["server"], maxmemory=mm, **({} if static else cfg["lru_translate"])), controller=ctl,
        window_keys=lambda i: ids[i * n:(i + 1) * n], n_windows=len(ids) // n, rate=s["rate_rps"], batch=cfg["batch"],
        per_call=cfg["per_call"], value_bytes=cfg["value_bytes"])
    return {"workload": w, "cache_fraction": frac, "condition": cond, "seed": seed, "window_requests": n,
            "misses": [r["misses"] for r in rows], "policy": "".join("F" if r["policy"] == LFU else "R" for r in rows),
            "rps": [round(r["achieved_rps"]) for r in rows], "keys": [r["keys"] for r in rows],
            "switch_windows": [x["window"] for x in sw], "switch_ms": [round(1e3 * x["config_set_rtt_s"], 3) for x in sw],
            "t_end_unix": rows[-1]["t_end_unix"]}


def fit_memory(cap, cfg, run_dir, name, base, per_key):
    """maxmemory for which the server holds cap keys (within 1%): fill it with twice as many, count, correct."""
    mm = int(base + cap * per_key)
    for _ in range(6):
        with RedisServer("stock", run_dir, dict(cfg["server"], **{"maxmemory": mm, "maxmemory-policy": LRU}), name=name) as srv:
            for i in range(0, 2 * cap + 2000, 1000):
                p = srv.client.pipeline(transaction=False)
                for k in range(i, i + 1000):
                    p.set(b"k:%d" % k, b"x" * cfg["value_bytes"])
                p.execute()
            got = srv.client.dbsize()
        if abs(got - cap) <= 0.01 * cap:
            break
        mm += int((cap - got) * per_key)
    return mm, got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set", choices=["traces", "synthetic", "app", "replication", "fresh"])
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--resume")
    ap.add_argument("--repeat-slow")
    a = ap.parse_args()
    config = HERE / "configs" / CONFIG.get(a.set, "r6.yaml")
    cfg = yaml.safe_load(config.read_text())
    s = cfg["sets"][a.set]
    seeds = s.get("seeds", cfg["seeds"])
    if a.resume:
        run_dir = Path(a.resume).resolve()
        cells = json.loads((run_dir / "cells.json").read_text())
    elif a.repeat_slow:
        old = Path(a.repeat_slow).resolve()
        assert (old / "DONE").exists()
        run_dir = results.new_run_dir(f"r6_{a.set}_repeat")
        results.save_config(run_dir, config)
        cells = json.loads((old / "cells.json").read_text())
        (run_dir / "cells.json").write_text(json.dumps(cells) + "\n")
        metadata.write(run_dir / "metadata.json", metadata.collect(seeds=seeds, extra=dict({
            f"redis_{b}": metadata.redis_build_info(BUILDS / b) for b in ("stock", cfg["patched_build"])}, repeats_of=old.name)))
    else:
        run_dir = results.new_run_dir(("smoke/" if a.smoke else "") + PREFIX.get(a.set, "r6_") + a.set)
        results.save_config(run_dir, config)
        if a.set == "synthetic":
            cells = [[w, None, 41000, s["maxmemory"], None] for w in s["workloads"]]
        else:
            if a.set in TRACE_DIR:
                sel = json.loads((TRACE_DIR[a.set] / "selection.json").read_text())
                (run_dir / "selection.json").write_text(json.dumps(sel, indent=1) + "\n")
                names = [c["trace"] for c in sel["candidates"] if c["selected"]]
                for c in sel["candidates"]:
                    assert not c["selected"] or metadata.sha256_file(TRACE_DIR[a.set] / f"{c['trace']}.npy") == c["npy_sha256"]
            else:
                names = sorted(p.stem for p in (HERE / "traces").glob("*_s[12]0[12].bin"))
                assert len(names) == 20
            names = names[:2] if a.smoke else names
            _, per_key, base = calibrate_maxmemory("stock", run_dir, 1, cfg["value_bytes"], cfg["server"])
            cells = []
            for w in names:
                d = len(np.unique(ids_of(a.set, w)))
                for f in s["cache_fractions"]:
                    cap = max(100, int(f * d))
                    mm, got = fit_memory(cap, cfg, run_dir, f"fit-{w}-{f}", base, per_key)
                    cells.append([w, f, cap, mm, got])
                    print("cell", cells[-1], flush=True)
        (run_dir / "cells.json").write_text(json.dumps(cells) + "\n")
        metadata.write(run_dir / "metadata.json", metadata.collect(seeds=seeds, extra={
            f"redis_{b}": metadata.redis_build_info(BUILDS / b) for b in ("stock", cfg["patched_build"])}))
    out = run_dir / "runs.jsonl"
    have = {tuple(r[k] for k in KEY) for r in results.read_jsonl(out)} if out.exists() else set()
    if a.repeat_slow:          # leave out everything that was valid
        have = {tuple(r[k] for k in KEY) for r in results.read_jsonl(old / "runs.jsonl")
                if np.mean([x < 0.95 * s["rate_rps"] for x in r["rps"]]) <= 0.05}
    jobs = [(cfg, a.set, s, w, f, cap, mm, c, seed, run_dir) for seed in (seeds[:1] if a.smoke else seeds)
            for w, f, cap, mm, _ in cells for c in s["conditions"] if (w, f, c, seed) not in have]
    # Fixed shuffle: conditions of one cell run close together in time but not always in the same order.
    jobs.sort(key=lambda j: (j[8], j[3], str(j[4]), zlib.crc32(f"{j[3]}{j[4]}{j[7]}{j[8]}".encode())))
    print(f"{len(have)} runs kept, {len(jobs)} to do -> {run_dir}", flush=True)
    with out.open("a") as fh, ProcessPoolExecutor(s["parallel_runs"]) as ex:
        for fu in as_completed([ex.submit(job, j) for j in jobs]):
            r = fu.result()
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            slow = sum(x < 0.95 * s["rate_rps"] for x in r["rps"])
            print(*(r[k] for k in KEY), f"{100 * sum(r['misses'][5:]) / max(1, len(r['misses'][5:])) / s['window_requests']:.2f}%",
                  f"switches {len(r['switch_windows'])} slow {slow}/{len(r['rps'])}", flush=True)
    (run_dir / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
