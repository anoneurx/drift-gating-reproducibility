"""R5c (larger memory) and R5d (production traces, controllers that switch). See docs/PLAN_R5.md.

Usage: python -m experiments.redis.r5cd --config experiments/redis/configs/r5c.yaml [--smoke]
       python -m experiments.redis.r5cd --resume results/r5c/RUN_ID   (after an interruption)
"""
import argparse
import datetime
import json
from collections import Counter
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
CELL = ("trace", "cache_fraction", "capacity_keys", "maxmemory")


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


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def run_key(t):
    return tuple(t.get(k) for k in ("seed", "direction", "trace", "cache_fraction", "condition"))


def load_finished(run_dir, n_windows):
    """Finished runs of an interrupted directory: {run_key: rows}. n_windows(row) is the planned number.

    Finished means: every planned window is there once, and there is one switch record per policy
    change seen in the windows. Anything else (a run cut short, a damaged line) is dropped and run
    again; the files as found are then kept as *.interrupted. Miss ratios are not looked at.
    """
    def read(name):
        rows, damaged = [], False
        for line in (run_dir / name).read_text(errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                damaged = True
        return rows, damaged

    (w, bad_w), (sw, bad_s) = read("windows.jsonl"), read("switches.jsonl")
    runs, n_sw = {}, Counter(run_key(x) for x in sw)
    for r in w:
        runs.setdefault(run_key(r), []).append(r)
    done = {k: v for k, v in runs.items() if [r["window"] for r in v] == list(range(n_windows(v[0])))
            and n_sw[k] == sum(a["policy"] != b["policy"] for a, b in zip(v, v[1:]))}
    keep = [x for x in sw if run_key(x) in done]
    if bad_w or bad_s or len(done) != len(runs) or len(keep) != len(sw):
        stamp = utcnow().strftime("%Y%m%dT%H%M%SZ")
        for name, rows in (("windows.jsonl", [r for v in done.values() for r in v]), ("switches.jsonl", keep)):
            (run_dir / name).rename(run_dir / f"{name}.{stamp}.interrupted")
            (run_dir / name).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    return done


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--config")
    g.add_argument("--resume", metavar="RUN_DIR")
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    cfg = yaml.safe_load((Path(args.resume) / "config.yaml" if args.resume else Path(args.config)).read_text())
    if args.resume:
        run_dir = Path(args.resume).resolve()
        if (run_dir / "DONE").exists():
            raise SystemExit(f"{run_dir} is complete")
        old = json.loads((run_dir / "metadata.json").read_text())
    else:
        run_dir = results.new_run_dir(("smoke/" if args.smoke else "") + cfg["results_name"])
        results.save_config(run_dir, args.config)
    meta, trace = {}, "cache_fractions" in cfg
    if trace:
        sel = json.loads((run_dir if args.resume else DIR).joinpath("selection.json").read_text())
        if not args.resume:
            (run_dir / "selection.json").write_text(json.dumps(sel, indent=1) + "\n")
        names = [c for c in sel["candidates"] if c["selected"]]
        if cfg.get("max_traces"):
            names = names[:cfg["max_traces"]]
        for c in names:
            if metadata.sha256_file(DIR / f"{c['trace']}.npy") != c["npy_sha256"]:
                raise RuntimeError(f"{c['trace']}: hash mismatch")
        if args.resume:  # keep the memory limits of the first part
            cells = [tuple(c[k] for k in CELL) for c in old["cells"]]
        else:
            _, per_key, base = calibrate_maxmemory("stock", run_dir, 1, cfg["value_bytes"], cfg["server"])
            cells = []
            for c in names:
                for f in cfg["cache_fractions"]:
                    cap = int(f * c["distinct"])
                    cells.append((c["trace"], f, cap, int(base + cap * per_key)))
        meta["cells"] = [dict(zip(CELL, c)) for c in cells]
        builds = {"stock", cfg["patched_build"]}
    else:
        builds = {v[0] for v in cfg["conditions"].values()}
    info = {f"redis_{b}": metadata.redis_build_info(BUILDS / b) for b in sorted(builds)}
    new = metadata.collect(seeds=cfg["seeds"], extra=dict(meta, **info))
    done = {}
    if args.resume:
        for k in info:
            if info[k] != old[k]:
                raise SystemExit(f"{k} differs from the interrupted run")
        lens = {c[0]: len(np.load(DIR / f"{c[0]}.npy", mmap_mode="r")) // cfg["window_requests"] for c in cells} if trace else {}
        done = load_finished(run_dir, lambda r: lens[r["trace"]] if trace
                             else cfg["windows_before_switch"] + cfg["windows_after_switch"])
        new["kept_runs"] = [list(k) for k in done]
        metadata.write(run_dir / f"metadata.resume-{utcnow():%Y%m%dT%H%M%SZ}.json", new)
        print(f"resuming, {len(done)} finished runs kept", flush=True)
    else:
        metadata.write(run_dir / "metadata.json", new)
    print(f"results -> {run_dir}", flush=True)
    wf = results.JsonlWriter(run_dir / "windows.jsonl")
    sf = results.JsonlWriter(run_dir / "switches.jsonl")

    def go(fn, jobs, tag_of):
        out = [(tag_of(j), done[run_key(tag_of(j))]) for j in jobs if run_key(tag_of(j)) in done]
        jobs = [j for j in jobs if run_key(tag_of(j)) not in done]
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
    trace_tag = lambda a: {"seed": a[5], "trace": a[1], "cache_fraction": a[2], "condition": a[6]}  # noqa: E731
    if not trace:
        go(job_switch, [(cfg, s, d, c, run_dir) for s in cfg["seeds"] for d in cfg["directions"] for c in cfg["conditions"]],
           lambda a: {"seed": a[1], "direction": a[2]["name"], "condition": a[3]})
    else:
        st = go(job_trace, [(cfg, *c, s, k, None, run_dir) for s in cfg["seeds"] for c in cells
                            for k in ("static_lru", "static_lfu")], trace_tag)
        sched = {}
        for name, f, _, _ in cells:
            m = {k: np.mean([[r["miss_ratio"] for r in rows] for t, rows in st
                             if (t["trace"], t["cache_fraction"], t["condition"]) == (name, f, k)], axis=0)
                 for k in ("static_lru", "static_lfu")}
            sched[name, f] = [LRU if a <= b else LFU for a, b in zip(m["static_lru"], m["static_lfu"])]
        (run_dir / "schedules.json").write_text(json.dumps({f"{n}|{f}": v for (n, f), v in sched.items()}) + "\n")
        go(job_trace, [(cfg, *c, s, k, sched[c[0], c[1]], run_dir) for s in cfg["seeds"] for c in cells
                       for k in cfg["conditions"] if not k.startswith("static")], trace_tag)
    wf.close()
    sf.close()
    (run_dir / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
