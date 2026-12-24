"""R14 (docs/PLAN_R14.md): python -m experiments.redis.r14 a|b ; python -m experiments.redis.r14 analyse"""
import json
import lzma
import random
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats as st

from ..common import metadata, stats
from .. import r9_analysis
from . import r9_throughput as r9
from .r2_translation import part_a_job
from .server import BUILDS

OUT = metadata.REPO / "results" / "r14"
SERVERS = {"redis": ("stock", "patched5"), "valkey": ("valkey-stock", "valkey-patched2")}
SEEDS = range(3001, 3011)
REPS = range(100, 120)
CFG = {"workload": {"keyspace": 200000, "hot_keys": 20000, "hot_fraction": 0.8, "value_bytes": 256},
       "rate_rps": 5000, "batch": 100, "window_requests": 50000, "windows_before_switch": 20, "windows_after_switch": 10,
       "server": {"hz": 10, "maxmemory": "16mb", "maxmemory-samples": 5, "lfu-log-factor": 10, "lfu-decay-time": 1}}
DIR = {"name": "lfu_to_lru", "from": "allkeys-lfu", "to": "allkeys-lru"}
FILES = ("docs/PLAN_R14.md", "experiments/redis/r14.py", "experiments/redis/r9_throughput.py", "experiments/redis/r2_translation.py",
         "experiments/redis/patches/r14-redis-translation-v5.diff", "experiments/redis/patches/r14-valkey-translation-v2.diff")


def job(a):
    system, seed, cond = a
    stock, new = SERVERS[system]
    cfg = dict(CFG, conditions={"stock": [stock, None], "lazy_new": [new, "lazy"]})
    d = OUT / "server" / system
    d.mkdir(parents=True, exist_ok=True)
    return dict(part_a_job((cfg, seed, DIR, cond, d)), system=system)


def run_a():
    jobs = [(sy, s, c) for s in SEEDS for sy in SERVERS for c in ("stock", "lazy_new")]
    p, kept = OUT / "a.jsonl", []
    if p.exists():  # resume: keep complete runs, drop a line torn by a shutdown
        for line in p.read_text().splitlines():
            try:
                kept.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        p.write_text("".join(json.dumps(o) + "\n" for o in kept))
    done = {(o["system"], o["seed"], o["condition"]) for o in kept}
    jobs = [j for j in jobs if j not in done]
    with ProcessPoolExecutor(max_workers=8) as ex, open(OUT / "a.jsonl", "a") as f:
        for o in ex.map(job, jobs):
            f.write(json.dumps(o) + "\n")
            f.flush()
            print(o["system"], o["seed"], o["condition"], flush=True)


def run_b():
    r9.BUILD["valkey"]["patched"] = "valkey-patched2"
    d = OUT / "server"
    d.mkdir(exist_ok=True)
    for rep in REPS:
        modes = ["stock", "lazy"]
        random.Random(r9.SEED + rep).shuffle(modes)
        for m in modes:
            o = r9.one_run("valkey", "evict", "lru_to_lfu", m, rep, d)
            with open(OUT / "b.jsonl", "a") as f:
                f.write(json.dumps(o) + "\n")
            print(rep, m, flush=True)


def before(o):
    s = np.array(o["samples"], float)
    t = s[:, 0] - o["switch"]["t"]
    r = np.diff(s[:, 1]) / np.diff(t)
    tm = (t[1:] + t[:-1]) / 2
    return float(r[(tm >= -1) & (tm < 0)].mean() / r[(tm >= -6) & (tm < -1)].mean())


def analyse():
    res = {}
    if (OUT / "a.jsonl").exists():
        runs = [json.loads(l) for l in open(OUT / "a.jsonl")]
        res["a"] = {}
        for sy in SERVERS:
            m, slow = {}, 0
            for o in runs:
                if o["system"] == sy:
                    m[o["condition"], o["seed"]] = 100 * np.mean([r["miss_ratio"] for r in o["rows"] if r["after_switch_index"] >= 0])
                    slow += sum(r["achieved_rps"] < 0.95 * CFG["rate_rps"] for r in o["rows"])
            d = np.array([m["lazy_new", s] - m["stock", s] for s in SEEDS])
            ci = st.t.interval(0.95, len(d) - 1, d.mean(), st.sem(d))
            res["a"][sy] = {"diff_points": d.mean(), "ci": list(map(float, ci)), "per_seed": d.tolist(), "slow_windows": int(slow),
                            "stock_miss": float(np.mean([m["stock", s] for s in SEEDS])), "within_0.10": bool(ci[0] > -.1 and ci[1] < .1)}
    if (OUT / "b.jsonl").exists():
        new = [json.loads(l) for l in open(OUT / "b.jsonl")]
        old = [o for o in map(json.loads, lzma.open(metadata.REPO / "results/r9/runs.jsonl.xz", "rt"))
               if (o["system"], o["scenario"], o["direction"]) == ("valkey", "evict", "lru_to_lfu") and o["mode"] in ("stock", "lazy")]
        d = {(o["mode"], o["rep"]): dict(r9_analysis.outcomes(o), before=before(o)) for o in new + old}

        def cmp(reps):
            reps = list(reps)
            r = {"n": len(reps)}
            if len(reps) < 2:
                return r
            for k in ("O1_dip", "O2_after"):
                r[k] = stats.paired_bootstrap_ci([d["lazy", i][k] for i in reps], [d["stock", i][k] for i in reps], r9.SEED)
            for mode in ("stock", "lazy"):
                r[mode] = {k: float(np.mean([d[mode, i][k] for i in reps])) for k in ("O1_dip", "O2_after", "O3_max_near_ms")}
            return r
        good = lambda reps: [i for i in reps if min(d["lazy", i]["before"], d["stock", i]["before"]) >= 0.9]
        both = [*range(10), *REPS]
        res["b"] = {"r14b": cmp(REPS), "r14b_undisturbed": cmp(good(REPS)), "r9": cmp(range(10)), "r9_undisturbed": cmp(good(range(10))),
                    "pooled": cmp(both), "pooled_undisturbed": cmp(good(both)),
                    "excluded_in_undisturbed": sorted(set(both) - set(good(both))),
                    "runs": {f"{m}/{i}": {k: v[k] for k in ("before", "O1_dip", "O2_after")} for (m, i), v in sorted(d.items())}}
    (OUT / "r14.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k: ({a: b for a, b in v.items() if a != "runs"}) for k, v in res.items()}, indent=1, default=float))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "analyse":
        analyse()
    else:
        p = OUT / "metadata.json"
        if not p.exists():
            metadata.write(p, metadata.collect(seeds=[*SEEDS], extra={
                "sha256": {f: metadata.sha256_file(metadata.REPO / f) for f in FILES},
                "builds": {b: metadata.redis_build_info(BUILDS / b) for v in SERVERS.values() for b in v}}))
        {"a": run_a, "b": run_b}[sys.argv[1]]()
        (OUT / f"DONE_{sys.argv[1]}").write_text("complete\n")
