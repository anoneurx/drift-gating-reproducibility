#!/usr/bin/env python3
"""libCacheSim's own S3-FIFO (and the rest of modern5) on every pair of a corpus, matched evaluation span.

Supervisor review round 5, point 4 ("libCacheSim as primary"). For each (trace, capacity) the
evaluation-span miss ratio is misses(N_warm + T*W) - misses(N_warm), divided by T*W, exactly as
in reproduction/run_libcachesim_matched_val.py (N_warm = min(100000, n//10), W = 50000).
S3-FIFO runs with the S3-FIFO-paper parameters used in the 18-configuration cross-check
(small 0.10, ghost 0.90, move-to-main-threshold 1) and with libCacheSim's shipped defaults.

Usage: lcs_static_s3fifo.py CORPUS   (holdout | independent | independent2 | case_study)
Writes results/lcs_primary/lcs_static_<CORPUS>.csv
Env: CACHESIM, LCS_TMP (default ~/.cache/hap_lcs), WORKERS.
"""
from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHESIM = os.environ.get("CACHESIM", str(Path.home() / "libCacheSim/_build/bin/cachesim"))
TMP = Path(os.environ.get("LCS_TMP", str(Path.home() / ".cache/hap_lcs")))
W = 50000
CAPS = (0.01, 0.05, 0.10)
S3_PAPER = "small-size-ratio=0.10,ghost-size-ratio=0.90,move-to-main-threshold=1"
ALGOS = [("S3-FIFO", "s3fifo", S3_PAPER, "paper"), ("S3-FIFO", "s3fifo", None, "lcs_default"),
         ("LRU", "lru", None, "default"), ("ARC", "arc", None, "default"),
         ("SIEVE", "sieve", None, "default"), ("2Q", "twoq", None, "default")]
MANIFEST = {"holdout": "results/holdout/manifest.csv", "independent": "results/independent/manifest.csv",
            "independent2": "results/independent2/manifest.csv"}


def to_bin(name, path):
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / f"{name}.oracleGeneral.bin"
    if not out.exists():
        ids = np.fromfile(path, dtype="<u4")
        rec = np.zeros(len(ids), dtype=[("ts", "<u4"), ("id", "<u8"), ("sz", "<u4"), ("nx", "<i8")])
        rec["ts"] = np.arange(len(ids), dtype="<u4")
        rec["id"] = ids
        rec["sz"] = 1
        rec["nx"] = -1
        tmp = out.with_suffix(".part")
        rec.tofile(tmp)
        tmp.rename(out)
    return out


def run(t, algo, params, C, n):
    cmd = [CACHESIM, str(t), "oracleGeneralBin", algo, str(C), "--ignore-obj-size=true", "-n", str(n)]
    if params:
        cmd += ["-e", params]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    m = re.search(r"(\d+) req, miss ratio\s+([0-9.]+)", r.stdout + r.stderr)
    if r.returncode or not m or int(m.group(1)) != n:
        return None
    return float(m.group(2))


def job(a):
    trace, tpath, n, wss, cap, pol, algo, params, variant = a
    C = max(1, round(cap * wss))
    n_warm = min(100000, n // 10)
    ev = ((n - n_warm) // W) * W
    mw, mf = run(tpath, algo, params, C, n_warm), run(tpath, algo, params, C, n_warm + ev)
    mr = None if mw is None or mf is None else (mf * (n_warm + ev) - mw * n_warm) / ev
    return dict(trace=trace, cap_frac=f"{cap:.2f}", C=C, policy=pol, lcs_algo=algo, variant=variant,
                lcs_params=params or "default", n_warm=n_warm, eval_refs=ev,
                lcs_eval_mr="" if mr is None else f"{mr:.6f}", status="ok" if mr is not None else "error")


def main():
    corpus = sys.argv[1]
    rows = list(csv.DictReader(open(ROOT / MANIFEST[corpus])))
    jobs = []
    for r in rows:
        p = ROOT / r["path"]
        n = p.stat().st_size // 4
        b = to_bin(r["trace"], p)
        for cap in CAPS:
            for pol, algo, params, variant in ALGOS:
                jobs.append((r["trace"], str(b), n, int(r["wss"]), cap, pol, algo, params, variant))
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        out = list(ex.map(job, jobs))
    dst = ROOT / f"results/lcs_primary/lcs_static_{corpus}.csv"
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"wrote {dst} ({len(out)} rows, {sum(o['status'] != 'ok' for o in out)} errors)")


if __name__ == "__main__":
    main()
