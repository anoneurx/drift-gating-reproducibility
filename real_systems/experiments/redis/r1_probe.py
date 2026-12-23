"""R1 step 2: read OBJECT FREQ / OBJECT IDLETIME / raw lru field before and after a policy switch.

For each seed and direction, one fresh stock server:
  1. start under the source policy, create the keys, run the access schedule;
  2. read the source policy's native metric for every key (this is the control: what a server that
     ran under that policy all along reports);
  3. CONFIG SET maxmemory-policy <target>;
  4. read the target policy's metric for every key (the stale reading).
A key's raw lru field is read with DEBUG OBJECT at both points; neither OBJECT nor DEBUG OBJECT
touches the key (see r1_source_audit.md).

The "start directly in the target policy" control for direction A->B is the step-2 reading of
direction B->A with the same seed: same keys, same schedule, server under B from the start.

Usage: python -m experiments.redis.r1_probe [--config path] [--seeds 1 2]
"""
import argparse
import re
import time
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results, stats
from .server import RedisServer
from .workloads import probe

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "configs" / "r1_probe.yaml"
LRU_RE = re.compile(rb"lru:(\d+) lru_seconds_idle:(\d+)")
PIPE = 1000


def create(r, keys):
    p = r.pipeline(transaction=False)
    for n, k in enumerate(keys):
        if k.type == "string":
            p.set(k.name, b"v")
        elif k.type == "hash":
            p.hset(k.name, "f", b"v")
        else:
            p.rpush(k.name, b"v")
        if n % PIPE == PIPE - 1:
            p.execute()
    p.execute()


def _read_cmd(p, k):
    if k.type == "string":
        p.get(k.name)
    elif k.type == "hash":
        p.hget(k.name, "f")
    else:
        p.lindex(k.name, 0)


def run_schedule(r, keys, seed, spread_s):
    """Early accesses (fast, pipelined), then each key's last access spread over spread_s seconds.
    Returns per-key wall time of the last access."""
    early = probe.early_accesses(keys, seed)
    p = r.pipeline(transaction=False)
    for n, i in enumerate(early):
        _read_cmd(p, keys[i])
        if n % PIPE == PIPE - 1:
            p.execute()
    p.execute()

    order = probe.final_order(keys)
    last_access = np.zeros(len(keys))
    t0 = time.time()
    step = spread_s / len(order)
    for pos, i in enumerate(order):
        target = t0 + pos * step
        delay = target - time.time()
        if delay > 0:
            time.sleep(delay)
        _read_cmd(r, keys[i])
        last_access[i] = time.time()
    return last_access


def read_state(r, keys, policy):
    """Per key: raw lru field, DEBUG idle seconds, and the OBJECT metric valid under `policy`."""
    p = r.pipeline(transaction=False)
    for k in keys:
        p.execute_command("DEBUG", "OBJECT", k.name)
    debug = p.execute()
    p = r.pipeline(transaction=False)
    sub = "FREQ" if policy.endswith("lfu") else "IDLETIME"
    for k in keys:
        p.execute_command("OBJECT", sub, k.name)
    metric = p.execute()
    t_read = time.time()
    out = []
    for d, m in zip(debug, metric):
        mo = LRU_RE.search(d if isinstance(d, bytes) else str(d).encode())
        out.append({"lru_raw": int(mo.group(1)), "debug_idle_s": int(mo.group(2)),
                    "metric": sub.lower(), "value": int(m)})
    return out, t_read


def lfu_elapsed_now(unix):
    """The 'elapsed minutes' LFUDecrAndReturn would compute now for a field holding an LRU clock
    written at `unix` (see audit). Recorded to explain the observed FREQ values."""
    lru = unix & 0xFFFFFF
    ldt = (lru >> 8) & 0xFFFF
    now = (unix // 60) & 0xFFFF
    return now - ldt if now >= ldt else 65535 - ldt + now


def correlations(keys, last_access, t_read, values):
    counts = [k.count for k in keys]
    true_idle = [t_read - t for t in last_access]
    rho_c, note_c = stats.spearman(counts, values)
    rho_i, note_i = stats.spearman(true_idle, values)
    return {"rho_vs_true_count": rho_c, "rho_vs_true_count_note": note_c,
            "rho_vs_true_idle": rho_i, "rho_vs_true_idle_note": note_i,
            "distinct_values": int(len(set(values)))}


def one_run(cfg, seed, direction, run_dir, keys_w, summary_w):
    keys = probe.make_keys(seed, cfg["keys_per_type"], cfg["access_count"]["min"],
                           cfg["access_count"]["max"])
    settings = dict(cfg["server"], **{"maxmemory-policy": direction["from"]})
    name = f"{direction['name']}-seed{seed}"
    with RedisServer(cfg["variant"], run_dir, settings, name=name) as srv:
        r = srv.client
        create(r, keys)
        last_access = run_schedule(r, keys, seed, cfg["final_access_spread_s"])
        before, t_before = read_state(r, keys, direction["from"])
        t_switch = time.time()
        r.config_set("maxmemory-policy", direction["to"])
        after, t_after = read_state(r, keys, direction["to"])
        info = srv.info()
    if info.get("evicted_keys", 0) != 0 or info.get("db0", {}) == {}:
        raise RuntimeError(f"{name}: unexpected eviction or empty db: {info.get('evicted_keys')}")

    for i, k in enumerate(keys):
        keys_w.write({"seed": seed, "direction": direction["name"], "key": k.name, "type": k.type,
                      "true_count": k.count, "final_rank": k.final_rank,
                      "last_access_unix": last_access[i],
                      "before": before[i], "after": after[i]})
    row = {"seed": seed, "direction": direction["name"], "from": direction["from"],
           "to": direction["to"], "n_keys": len(keys),
           "t_switch_unix": t_switch,
           "lfu_elapsed_min_at_switch": lfu_elapsed_now(int(t_switch)),
           "evicted_keys": info.get("evicted_keys"),
           "server_version": info.get("redis_version")}
    for when, vals, t in (("before", before, t_before), ("after", after, t_after)):
        values = [v["value"] for v in vals]
        c = correlations(keys, last_access, t, values)
        row.update({f"{when}_{k}": v for k, v in c.items()})
        row[f"{when}_metric"] = vals[0]["metric"]
        row[f"{when}_min"] = int(min(values))
        row[f"{when}_max"] = int(max(values))
    # Per-type breakdown of the stale reading.
    for t in ("string", "hash", "list"):
        idx = [i for i, k in enumerate(keys) if k.type == t]
        if len(idx) >= 3:
            c = correlations([keys[i] for i in idx], last_access[idx], t_after,
                             [after[i]["value"] for i in idx])
            row[f"after_{t}_rho_vs_true_count"] = c["rho_vs_true_count"]
            row[f"after_{t}_rho_vs_true_idle"] = c["rho_vs_true_idle"]
    summary_w.write(row)
    return row


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--label", default=None)
    ap.add_argument("--smoke", action="store_true", help="write under results/smoke/")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(args.config).read_text())
    seeds = args.seeds or cfg["seeds"]

    run_dir = results.new_run_dir("smoke/r1_probe" if args.smoke else "r1_probe", args.label)
    results.save_config(run_dir, args.config)
    from .server import BUILDS
    metadata.write(run_dir / "metadata.json", metadata.collect(
        seeds=seeds, extra={"redis": metadata.redis_build_info(BUILDS / cfg["variant"])}))
    print(f"results -> {run_dir}", flush=True)

    with results.JsonlWriter(run_dir / "keys.jsonl") as kw, \
            results.JsonlWriter(run_dir / "summary.jsonl") as sw:
        for seed in seeds:
            for d in cfg["directions"]:
                row = one_run(cfg, seed, d, run_dir, kw, sw)
                print(f"seed {seed} {d['name']}: before rho(count)={row['before_rho_vs_true_count']} "
                      f"rho(idle)={row['before_rho_vs_true_idle']} | after "
                      f"rho(count)={row['after_rho_vs_true_count']} "
                      f"rho(idle)={row['after_rho_vs_true_idle']} "
                      f"[{row['after_min']}..{row['after_max']}] E={row['lfu_elapsed_min_at_switch']}",
                      flush=True)
    results.write_csv(run_dir / "summary.csv", results.read_jsonl(run_dir / "summary.jsonl"))
    (run_dir / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
