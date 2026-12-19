"""R1 step 3: miss ratio around one policy switch, against static runs of the target policy.

Conditions per direction and seed (see configs/r1_eviction.yaml):
  switched     - source policy, CONFIG SET to target after windows_before_switch windows
  static_warm  - target policy from the start, same request sequence
  static_empty - target policy, empty server, only the after-switch part of the sequence
Requests are cache-aside (GET; on miss SET), done in one server-side script so a repeated key inside
a pipeline batch behaves as it would for sequential clients. The script's GET goes through
lookupKey, so it updates the lru field like a client GET does.

Outputs: windows.jsonl (one row per window per run), analysis.json, analysis.csv.
Usage: python -m experiments.redis.r1_eviction [--config path] [--seeds ...] [--smoke]
"""
import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results, stats
from .server import BUILDS, RedisServer
from .workloads import hotset

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = HERE / "configs" / "r1_eviction.yaml"
GET_OR_SET = ("local v = redis.call('GET', KEYS[1]) "
              "if v then return 1 end "
              "redis.call('SET', KEYS[1], ARGV[1]) return 0")
CONDITIONS = ("switched", "static_warm", "static_empty")


def run_one(cfg, seed, direction, condition, run_dir):
    w = cfg["workload"]
    pre, post = cfg["windows_before_switch"], cfg["windows_after_switch"]
    n_win = cfg["window_requests"]
    batch, rate = cfg["batch"], cfg["rate_rps"]
    value = b"x" * w["value_bytes"]
    hot = hotset.hot_set(seed, w["keyspace"], w["hot_keys"])

    if condition == "switched":
        start_policy, windows = direction["from"], range(pre + post)
    elif condition == "static_warm":
        start_policy, windows = direction["to"], range(pre + post)
    else:
        start_policy, windows = direction["to"], range(pre, pre + post)

    settings = dict(cfg["server"], **{"maxmemory-policy": start_policy})
    name = f"{direction['name']}-{condition}-seed{seed}"
    rows = []
    with RedisServer(cfg["variant"], run_dir, settings, name=name) as srv:
        r = srv.client
        sha = r.script_load(GET_OR_SET)
        t_next = time.time()
        evicted_prev = 0
        for win in windows:
            if condition == "switched" and win == pre:
                r.config_set("maxmemory-policy", direction["to"])
            keys = hotset.window_requests(seed, win, n_win, w["keyspace"], hot, w["hot_fraction"])
            hits = 0
            max_lag = 0.0
            t_win = time.time()
            for b in range(0, n_win, batch):
                now = time.time()
                if t_next > now:
                    time.sleep(t_next - now)
                else:
                    max_lag = max(max_lag, now - t_next)
                p = r.pipeline(transaction=False)
                for k in keys[b:b + batch]:
                    p.evalsha(sha, 1, f"k:{k}", value)
                hits += sum(p.execute())
                t_next += batch / rate
            elapsed = time.time() - t_win
            info = r.info("stats")
            mem = r.info("memory")
            rows.append({
                "seed": seed, "direction": direction["name"], "condition": condition,
                "window": win, "after_switch_index": win - pre,
                "policy": r.config_get("maxmemory-policy")["maxmemory-policy"],
                "requests": n_win, "misses": n_win - hits, "miss_ratio": (n_win - hits) / n_win,
                "elapsed_s": elapsed, "achieved_rps": n_win / elapsed, "max_batch_lag_s": max_lag,
                "evicted_keys": info["evicted_keys"] - evicted_prev,
                "used_memory": mem["used_memory"], "maxmemory": mem["maxmemory"],
                "t_end_unix": time.time()})
            evicted_prev = info["evicted_keys"]
    return rows


def _job(args):
    return run_one(*args)


def analyse(rows, cfg, boot_seed):
    pre, post = cfg["windows_before_switch"], cfg["windows_after_switch"]
    out = {"noise_band": "per window, [min, max] over static_warm repetitions "
                         "(experiments/common/stats.py noise_band)",
           "settle": "first after-switch window index from which the switched mean stays inside the "
                     "static_warm band to the last recorded window; null = not settled",
           "directions": {}}
    seeds = sorted({r["seed"] for r in rows})
    for d in cfg["directions"]:
        def matrix(cond):
            m = np.full((len(seeds), post), np.nan)
            for r in rows:
                if r["direction"] == d["name"] and r["condition"] == cond and 0 <= r["after_switch_index"] < post:
                    m[seeds.index(r["seed"]), r["after_switch_index"]] = r["miss_ratio"]
            return m
        sw, warm, empty = matrix("switched"), matrix("static_warm"), matrix("static_empty")
        if np.isnan(sw).any() or np.isnan(warm).any() or np.isnan(empty).any():
            out["directions"][d["name"]] = {"error": "missing windows"}
            continue
        lo, hi = stats.noise_band(warm)
        per_window = []
        for i in range(post):
            ci_w = stats.paired_bootstrap_ci(sw[:, i], warm[:, i], seed=boot_seed + i)
            ci_e = stats.paired_bootstrap_ci(sw[:, i], empty[:, i], seed=boot_seed + 1000 + i)
            per_window.append({
                "after_switch_index": i,
                "switched_mean": float(sw[:, i].mean()),
                "static_warm_mean": float(warm[:, i].mean()),
                "static_empty_mean": float(empty[:, i].mean()),
                "band_low": float(lo[i]), "band_high": float(hi[i]),
                "excess_vs_warm": ci_w, "excess_vs_empty": ci_e})
        total_w = stats.paired_bootstrap_ci(sw.mean(axis=1), warm.mean(axis=1), seed=boot_seed + 2000)
        total_e = stats.paired_bootstrap_ci(sw.mean(axis=1), empty.mean(axis=1), seed=boot_seed + 3000)
        pre_rows = [r for r in rows if r["direction"] == d["name"] and r["window"] == pre - 1]
        ev_after = {c: int(sum(r["evicted_keys"] for r in rows if r["direction"] == d["name"]
                               and r["condition"] == c and r["after_switch_index"] >= 0))
                    for c in CONDITIONS}
        out["directions"][d["name"]] = {
            "evicted_keys_after_switch_all_seeds": ev_after,
            "eviction_active": all(v > 0 for v in ev_after.values()),
            "settle_window": stats.settle_window(sw.mean(axis=0), lo, hi),
            "excess_vs_warm_all_after_windows": total_w,
            "excess_vs_empty_all_after_windows": total_e,
            "last_pre_switch_window_miss_ratio": {
                c: float(np.mean([r["miss_ratio"] for r in pre_rows if r["condition"] == c]))
                for c in ("switched", "static_warm")},
            "per_window": per_window}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--label", default=None)
    ap.add_argument("--smoke", action="store_true", help="write under results/smoke/")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(args.config).read_text())
    seeds = args.seeds or cfg["seeds"]
    boot_seed = 20261218

    run_dir = results.new_run_dir("smoke/r1_eviction" if args.smoke else "r1_eviction", args.label)
    results.save_config(run_dir, args.config)
    metadata.write(run_dir / "metadata.json", metadata.collect(
        seeds=seeds, extra={"redis": metadata.redis_build_info(BUILDS / cfg["variant"]),
                            "bootstrap_seed_base": boot_seed}))
    print(f"results -> {run_dir}", flush=True)

    jobs = [(cfg, s, d, c, run_dir) for s in seeds for d in cfg["directions"] for c in CONDITIONS]
    rows = []
    with results.JsonlWriter(run_dir / "windows.jsonl") as wr, \
            ProcessPoolExecutor(max_workers=cfg["parallel_runs"]) as ex:
        for job, res in zip(jobs, ex.map(_job, jobs)):
            for row in res:
                wr.write(row)
            rows += res
            slow = [r for r in res if r["achieved_rps"] < 0.95 * cfg["rate_rps"]]
            print(f"done seed {job[1]} {job[2]['name']} {job[3]}: "
                  f"windows below 95% of target rate: {len(slow)}", flush=True)

    analysis = analyse(rows, cfg, boot_seed)
    (run_dir / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n")
    flat = []
    for dname, a in analysis["directions"].items():
        for pw in a.get("per_window", []):
            flat.append({"direction": dname, "after_switch_index": pw["after_switch_index"],
                         "switched_mean": pw["switched_mean"],
                         "static_warm_mean": pw["static_warm_mean"],
                         "static_empty_mean": pw["static_empty_mean"],
                         "band_low": pw["band_low"], "band_high": pw["band_high"],
                         "excess_vs_warm": pw["excess_vs_warm"]["mean_diff"],
                         "excess_vs_warm_ci_low": pw["excess_vs_warm"]["ci_low"],
                         "excess_vs_warm_ci_high": pw["excess_vs_warm"]["ci_high"]})
    results.write_csv(run_dir / "analysis.csv", flat)
    (run_dir / "DONE").write_text("complete\n")
    print(json.dumps({k: {"settle_window": v.get("settle_window"),
                          "excess_vs_warm": v.get("excess_vs_warm_all_after_windows")}
                      for k, v in analysis["directions"].items()}, indent=1))


if __name__ == "__main__":
    main()
