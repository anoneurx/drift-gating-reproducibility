#!/usr/bin/env python3
"""Run the broadened (exploratory) WAKMan audit on the 159 held-out pairs. Resumable.
Configs: two-policy pool {LRU,S3-FIFO} at W=10k/50k/250k; modern5 at W=50k/250k."""
import csv, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "reproduction/c1_broaden/wak_broaden"
OUT = ROOT / "results/c1_broaden"
POOLS = {"two": ["LRU", "S3-FIFO"], "modern5": ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]}
CONFIGS = [("two", 50000), ("modern5", 50000), ("two", 250000), ("modern5", 250000), ("two", 10000)]
VARS = ["cold", "warmup", "warm"]
CAPS = (0.01, 0.05, 0.10)


def cols(pool):
    c = ["trace", "C", "window", "nwin"] + ["mr_" + p for p in POOLS[pool]]
    for v in VARS:
        c += [f"{v}_live", f"{v}_replay", f"{v}_switches", f"{v}_win_nonlru"]
    return c


def job(row, f, pool, W):
    C = max(1, round(f * int(row["wss"])))
    cmd = [str(BIN), "--trace", str(ROOT / row["path"]), "--label", row["trace"], "--C", str(C),
           "--window", str(W), "--pool", ",".join(POOLS[pool])]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{row['trace']} f={f} {pool} W={W}: {p.stderr[-300:]}")
    vals = p.stdout.strip().split(",")
    assert len(vals) == len(cols(pool)), p.stdout
    return dict(zip(cols(pool), vals), cap_frac=f"{f:.2f}", stratum=row["stratum"])


def run(pool, W, workers):
    path = OUT / f"pairs_{pool}_w{W}.csv"
    done = set()
    if path.exists():
        with open(path) as fh:
            done = {(r["trace"], r["cap_frac"]) for r in csv.DictReader(fh)}
    rows = list(csv.DictReader(open(ROOT / "results/holdout/manifest.csv")))
    todo = [(r, f) for r in rows for f in CAPS if (r["trace"], f"{f:.2f}") not in done]
    new = not path.exists()
    with open(path, "a", newline="") as fh, ProcessPoolExecutor(workers) as ex:
        w = csv.DictWriter(fh, fieldnames=cols(pool) + ["cap_frac", "stratum"])
        if new:
            w.writeheader()
        futs = [ex.submit(job, r, f, pool, W) for r, f in todo]
        for k, fu in enumerate(as_completed(futs), 1):
            w.writerow(fu.result()); fh.flush()
            print(f"{pool} W={W}: {k}/{len(todo)}", flush=True)


if __name__ == "__main__":
    workers = int(os.environ.get("WK_WORKERS", "6"))
    only = sys.argv[1:]
    for pool, W in CONFIGS:
        if only and f"{pool}:{W}" not in only:
            continue
        run(pool, W, workers)
