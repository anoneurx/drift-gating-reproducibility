#!/usr/bin/env python3
"""PREREG_PUBLISHED_ADAPTIVE.md: run libCacheSim policies on a corpus with the pathA_sim-matched span.

Reusable on any corpus:
  python3 reproduction/published_adaptive/run_pa.py --manifest M.csv --traces-dir DIR --out OUT.csv \
      [--caps 0.001,0.01,0.05,0.10] [--algos lru,lfu,...] [--reuse EXISTING.csv ...] [--workers 6]

Manifest columns used: trace, stratum, path (or trace file name under --traces-dir), refs, wss.
Each finished cell is appended to OUT.csv immediately, so an interrupted run resumes where it stopped.
--reuse takes earlier libCacheSim CSVs with the same columns (trace, cap_frac, algo, eval_mr, status=ok)
computed by the identical method; matching cells are copied instead of rerun (logged as reused).
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CACHESIM = os.environ.get("CACHESIM", str(Path.home() / ".cache/lcs_experts/_build/bin/cachesim"))
TMP = Path(os.environ.get("LCS_TMP", str(Path.home() / ".cache/pub2_tmp")))
W = 50000
ALGOS = ["lru", "lfu", "arc", "lecar", "cacheus", "sr_lru", "cr_lfu", "s3fifo", "sieve", "wtinyLFU"]
FIELDS = ["trace", "stratum", "cap_frac", "C", "algo", "eval_refs", "eval_mr", "status", "source"]


def to_bin(name, path):
    """Write the uint32 trace as libCacheSim oracleGeneral binary (same IDs and order, unit size)."""
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / f"{name}.oracleGeneral.bin"
    if not out.exists():
        ids = np.fromfile(path, dtype="<u4")
        rec = np.zeros(len(ids), dtype=[("ts", "<u4"), ("id", "<u8"), ("sz", "<u4"), ("nx", "<i8")])
        rec["ts"] = np.arange(len(ids), dtype="<u4")
        rec["id"] = ids
        rec["sz"] = 1
        rec["nx"] = -1
        rec.tofile(out)
    return out


def run(t, algo, C, n):
    cmd = [CACHESIM, str(t), "oracleGeneralBin", algo, str(C), "--ignore-obj-size=true", "-n", str(n)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    except subprocess.TimeoutExpired:
        return None
    m = re.search(r"(\d+) req, miss ratio\s+([0-9.]+)", r.stdout + r.stderr)
    if r.returncode or not m or int(m.group(1)) != n:
        return None
    return float(m.group(2))


def job(a):
    trace, stratum, tpath, n, wss, cap, algo = a
    C = max(1, round(cap * wss))
    n_warm = min(100000, n // 10)
    ev = ((n - n_warm) // W) * W
    mw, mf = run(tpath, algo, C, n_warm), run(tpath, algo, C, n_warm + ev)
    mr = None if mw is None or mf is None else (mf * (n_warm + ev) - mw * n_warm) / ev
    return dict(trace=trace, stratum=stratum, cap_frac=fmt(cap), C=C, algo=algo, eval_refs=ev,
                eval_mr="" if mr is None else f"{mr:.6f}",
                status="ok" if mr is not None else "error_or_timeout", source="run")


def fmt(cap):
    return f"{cap:.3f}" if cap < 0.01 else f"{cap:.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--traces-dir", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--caps", default="0.001,0.01,0.05,0.10")
    ap.add_argument("--algos", default=",".join(ALGOS))
    ap.add_argument("--reuse", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=int(os.environ.get("WORKERS", "6")))
    a = ap.parse_args()
    caps = [float(x) for x in a.caps.split(",")]
    algos = a.algos.split(",")
    man = pd.read_csv(a.manifest)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for r in csv.DictReader(open(out)):
            if r["status"] == "ok":
                done.add((r["trace"], r["cap_frac"], r["algo"]))
    else:
        with open(out, "w", newline="") as fh:
            csv.DictWriter(fh, fieldnames=FIELDS).writeheader()
    reuse = {}
    for f in a.reuse:
        for r in csv.DictReader(open(f)):
            if r.get("status") == "ok":
                reuse[(r["trace"], fmt(float(r["cap_frac"])), r["algo"])] = r
    jobs, copied = [], []
    for _, r in man.iterrows():
        path = Path(a.traces_dir) / Path(r.path).name if a.traces_dir else ROOT / r.path
        stratum = r.stratum if "stratum" in r else r.family
        for cap in caps:
            for algo in algos:
                key = (r.trace, fmt(cap), algo)
                if key in done:
                    continue
                if key in reuse:
                    e = reuse[key]
                    copied.append(dict(trace=r.trace, stratum=stratum, cap_frac=fmt(cap), C=e["C"], algo=algo,
                                       eval_refs=e["eval_refs"], eval_mr=e["eval_mr"], status="ok", source="reused"))
                    continue
                jobs.append((r.trace, stratum, str(path), int(r.refs), int(r.wss), cap, algo))
    with open(out, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writerows(copied)
    print(f"reused {len(copied)}, to run {len(jobs)}, already done {len(done)}", flush=True)
    # convert traces once, in the parent, before forking workers
    bins = {}
    for j in jobs:
        if j[2] not in bins:
            bins[j[2]] = str(to_bin(j[0], j[2]))
    jobs = [(j[0], j[1], bins[j[2]], *j[3:]) for j in jobs]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(job, j) for j in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            row = f.result()
            with open(out, "a", newline="") as fh:
                csv.DictWriter(fh, fieldnames=FIELDS).writerow(row)
            if k % 50 == 0 or k == len(jobs):
                print(f"{k}/{len(jobs)} done", flush=True)
    print("ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
