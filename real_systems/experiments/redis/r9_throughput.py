"""R9: throughput and request latency while maxmemory-policy changes under load (docs/PLAN_R9.md).

python -m experiments.redis.r9_throughput [--smoke] [--reps N]
Writes results/r9/runs.jsonl (one line per run, resumable) and results/r9/metadata.json.
"""
import argparse
import json
import os
import random
import signal
import subprocess
import threading
import time
from pathlib import Path

import redis

from ..common import metadata
from .server import BUILDS, RedisServer

OUT = metadata.REPO / "results" / "r9"
BENCH = BUILDS / "stock" / "src" / "redis-benchmark"
NKEYS = 2_000_000
SWITCH_AT = 10.0
STOP_AT = 22.0
SEED = 20261222
BUILD = {"redis": {"stock": "stock", "patched": "patched4"},
         "valkey": {"stock": "valkey-stock", "patched": "valkey-patched"}}
DIRS = {"lru_to_lfu": ("allkeys-lru", "allkeys-lfu"), "lfu_to_lru": ("allkeys-lfu", "allkeys-lru")}
MODES = ("stock", "eager", "lazy", "none")
SCEN = ("read", "evict")
FILL = """
local n = tonumber(ARGV[1]); local v = string.rep('x', 32)
for i = tonumber(ARGV[2]), math.min(n - 1, tonumber(ARGV[2]) + tonumber(ARGV[3]) - 1) do
  redis.call('SET', string.format('key:%012d', i), v)
end
return n"""


def pin(pid, cpus):
    try:
        os.sched_setaffinity(pid, cpus)
    except OSError:
        pass


def sampler(port, t0, stop, out):
    c = redis.Redis(port=port)
    pin(0, {6, 7})
    while not stop.is_set():
        s = c.info("stats")
        out.append((time.monotonic() - t0, int(s["total_commands_processed"]),
                    int(s.get("lru_translate_lazy_conversions", -1)), int(s.get("evicted_keys", 0))))
        time.sleep(0.1)


def probe(port, t0, stop, out, seed):
    c = redis.Redis(port=port)
    rng = random.Random(seed)
    nxt = time.monotonic()
    while not stop.is_set():
        k = "key:%012d" % rng.randrange(NKEYS)
        a = time.monotonic()
        c.get(k)
        b = time.monotonic()
        out.append((a - t0, b - a))
        nxt += 0.001
        d = nxt - time.monotonic()
        if d > 0:
            time.sleep(d)


def bench(port, test, keyspace, clients):
    p = subprocess.Popen([str(BENCH), "-p", str(port), "-t", test, "-r", str(keyspace), "-d", "32",
                          "-c", str(clients), "-P", "1", "--threads", "2", "-n", "2000000000", "-q"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pin(p.pid, {2, 3, 4, 5})
    return p


def one_run(system, scen, dname, mode, rep, run_dir):
    frm, to = DIRS[dname]
    build = BUILD[system]["patched" if mode in ("eager", "lazy") else "stock"]
    s = {"hz": 10, "maxmemory": 0, "maxmemory-policy": frm, "maxmemory-samples": 5,
         "lfu-log-factor": 10, "lfu-decay-time": 1}
    if mode in ("eager", "lazy"):
        s["lru-translate"] = mode
    name = f"{system}-{scen}-{dname}-{mode}-{rep}"
    with RedisServer(build, run_dir, s, name=name) as srv:
        pin(srv.proc.pid, {0})
        r = srv.client
        step = 200_000
        for lo in range(0, NKEYS, step):
            r.eval(FILL, 0, NKEYS, lo, step)
        if scen == "evict":
            r.config_set("maxmemory", int(r.info("memory")["used_memory"] * 0.8))
        time.sleep(1.2)
        samples, lat, stop = [], [], threading.Event()
        t0 = time.monotonic()
        procs = ([bench(srv.port, "get", NKEYS, 50)] if scen == "read" else
                 [bench(srv.port, "get", 2 * NKEYS, 25), bench(srv.port, "set", 2 * NKEYS, 25)])
        th = [threading.Thread(target=sampler, args=(srv.port, t0, stop, samples)),
              threading.Thread(target=probe, args=(srv.port, t0, stop, lat, SEED + rep))]
        for t in th:
            t.start()
        time.sleep(max(0.0, SWITCH_AT - (time.monotonic() - t0)))
        sw = {"t": time.monotonic() - t0}
        if mode != "none":
            a = time.monotonic()
            r.config_set("maxmemory-policy", to)
            sw["config_set_rtt_ms"] = (time.monotonic() - a) * 1e3
            st = r.info("stats")
            sw["lru_translate_usec"] = int(st.get("lru_translate_usec", -1))
            sw["lru_translate_objects"] = int(st.get("lru_translate_objects", -1))
        time.sleep(max(0.0, STOP_AT - (time.monotonic() - t0)))
        stop.set()
        for t in th:
            t.join()
        for p in procs:
            p.send_signal(signal.SIGINT)
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        bench_alive_at_stop = all(p.returncode in (0, -2, 130, -9) for p in procs)
        info = r.info("all")
    return {"system": system, "scenario": scen, "direction": dname, "mode": mode, "rep": rep,
            "build": build, "switch": sw, "samples": samples, "latency": lat,
            "dbsize_end": int(info.get("db0", {}).get("keys", 0)) if isinstance(info.get("db0"), dict) else None,
            "evicted_keys": int(info.get("evicted_keys", 0)), "bench_ok": bench_alive_at_stop}


def conditions():
    return [(sy, sc, d, m) for sy in BUILD for sc in SCEN for d in DIRS for m in MODES]


def main(argv=None):
    global SWITCH_AT, STOP_AT
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args(argv)
    out = OUT / ("smoke" if a.smoke else "")
    out.mkdir(parents=True, exist_ok=True)
    run_dir = out / "server"
    run_dir.mkdir(exist_ok=True)
    meta_p = out / "metadata.json"
    files = {p: metadata.sha256_file(metadata.REPO / p) for p in
             ("docs/PLAN_R9.md", "experiments/redis/r9_throughput.py", "experiments/redis/server.py")}
    if not meta_p.exists():
        metadata.write(meta_p, metadata.collect(seeds=[SEED], extra={
            "plan_sha256": files, "builds": {b: metadata.redis_build_info(BUILDS / b)
                                             for v in BUILD.values() for b in v.values()},
            "benchmark": str(BENCH), "resumes": []}))
    else:
        m = json.loads(meta_p.read_text())
        m.setdefault("resumes", []).append({"time": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                            "files_changed": [p for p, h in files.items()
                                                              if m["plan_sha256"].get(p) != h]})
        metadata.write(meta_p, m)
    runs_p = out / "runs.jsonl"
    done = set()
    if runs_p.exists():
        for line in runs_p.read_text().splitlines():
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue  # torn last line after a power cut
            done.add((o["system"], o["scenario"], o["direction"], o["mode"], o["rep"]))
        good = [l for l in runs_p.read_text().splitlines() if l.strip()]
        valid = []
        for l in good:
            try:
                json.loads(l)
                valid.append(l)
            except json.JSONDecodeError:
                pass
        runs_p.write_text("".join(v + "\n" for v in valid))
    reps = 1 if a.smoke else a.reps
    if a.smoke:
        SWITCH_AT, STOP_AT = 4.0, 8.0
    for rep in range(reps):
        cond = conditions()
        random.Random(SEED + rep).shuffle(cond)
        if a.smoke:
            cond = [c for c in cond if c[2] == "lru_to_lfu" and c[0] == "redis"]
        for c in cond:
            if (*c, rep) in done:
                continue
            t = time.time()
            o = one_run(*c, rep, run_dir)
            with open(runs_p, "a") as f:
                f.write(json.dumps(o) + "\n")
                f.flush()
                os.fsync(f.fileno())
            for p in run_dir.glob("*.server.log"):
                p.unlink()
            print(f"rep{rep} {'/'.join(c)} {time.time() - t:.1f}s rtt={o['switch'].get('config_set_rtt_ms', 0):.2f}ms "
                  f"n_samples={len(o['samples'])} n_lat={len(o['latency'])} evicted={o['evicted_keys']}", flush=True)


if __name__ == "__main__":
    main()
