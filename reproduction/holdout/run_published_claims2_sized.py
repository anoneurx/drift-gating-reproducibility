#!/usr/bin/env python3
"""Secondary version of the second published-claim audit (PREREG_ADDENDUM_REALSYSTEM.md section C, last
sentence): libCacheSim lru, arc, s3fifo, sieve, wtinyLFU WITHOUT --ignore-obj-size on the size-carrying
traces of section B. Sizes are fixed at first appearance and the capacity is round(f * byte-WSS) bytes, both
as in src/bytesim.cpp. Eval-span object and byte miss ratios use the matched span of S3 (full-run minus warm-up
prefix). Writes raw/libcachesim_policies2_sized.csv and results/holdout/published_claims2_sized.json.
Env: LCS_TMP_SIZED (conversion dir), WORKERS.
Seeds: rng [20261210, 9, k, 10 + j] (object MR) and [20261210, 9, k, 20 + j] (byte MR); j = 0 pair, 1 trace,
2 stratum."""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_published_claims as S3  # noqa: E402  (ci, CAPS, RAW, W, CACHESIM)

ROOT = S3.ROOT
TMP = Path(os.environ.get("LCS_TMP_SIZED", "/home/kashie/claude_work/lcs_holdout_sized"))
ALGOS = ["lru", "arc", "s3fifo", "sieve", "wtinyLFU"]
COMPARISONS = [("s3fifo", "arc"), ("s3fifo", "lru"), ("s3fifo", "wtinyLFU"), ("sieve", "arc"), ("sieve", "lru")]
OUT_CSV = S3.RAW / "libcachesim_policies2_sized.csv"


def convert(name, ids_path):
    """oracleGeneral binary with object sizes fixed at first appearance. Returns (path, byte_wss, cumbytes)."""
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / f"{name}.sized.oracleGeneral.bin"
    ids = np.fromfile(ids_path, dtype="<u4")
    sz = np.fromfile(ROOT / "traces_holdout_sized" / f"{name}.size.bin", dtype="<u4")
    assert len(sz) == len(ids)
    _, first, inv = np.unique(ids, return_index=True, return_inverse=True)
    fsz = sz[first][inv].astype(np.uint64)
    if not out.exists():
        rec = np.zeros(len(ids), dtype=[("ts", "<u4"), ("id", "<u8"), ("sz", "<u4"), ("nx", "<i8")])
        rec["ts"] = np.arange(len(ids), dtype="<u4")
        rec["id"] = ids
        rec["sz"] = fsz
        rec["nx"] = -1
        tmp = out.with_suffix(".tmp")
        rec.tofile(tmp)
        tmp.replace(out)
    return out, int(sz[first].astype(np.uint64).sum()), np.concatenate([[0], np.cumsum(fsz)])


def run(t, algo, cap, n):
    cmd = [S3.CACHESIM, str(t), "oracleGeneralBin", algo, str(cap), "-n", str(n)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    except subprocess.TimeoutExpired:
        return None
    m = re.search(r"(\d+) req, miss ratio\s+([0-9.]+), byte miss ratio\s+([0-9.]+)", r.stdout + r.stderr)
    if r.returncode or not m or int(m.group(1)) != n:
        return None
    return float(m.group(2)), float(m.group(3))


def job(a):
    trace, stratum, tpath, n, byte_wss, bw, bf, cap, algo = a
    capb = int(round(cap * byte_wss))
    n_warm = min(100000, n // 10)
    ev = ((n - n_warm) // S3.W) * S3.W
    rw, rf = run(tpath, algo, capb, n_warm), run(tpath, algo, capb, n_warm + ev)
    ok = rw is not None and rf is not None
    omr = (rf[0] * (n_warm + ev) - rw[0] * n_warm) / ev if ok else None
    bmr = (rf[1] * bf - rw[1] * bw) / (bf - bw) if ok else None
    return dict(trace=trace, stratum=stratum, cap_frac=f"{cap:.2f}", cap_bytes=capb, algo=algo, eval_refs=ev,
                eval_omr="" if omr is None else f"{omr:.6f}", eval_bmr="" if bmr is None else f"{bmr:.6f}",
                status="ok" if ok else "error_or_timeout")


def main():
    man = pd.read_csv(ROOT / "results/holdout/manifest.csv")
    rows, done = [], set()
    if OUT_CSV.exists():
        rows = [r for r in csv.DictReader(open(OUT_CSV)) if r["status"] == "ok"]
        done = {(r["trace"], r["cap_frac"], r["algo"]) for r in rows}
    jobs = []
    for _, r in man.iterrows():
        t, bwss, cum = convert(r.trace, ROOT / r.path)
        n = int(r.refs)
        n_warm = min(100000, n // 10)
        ev = ((n - n_warm) // S3.W) * S3.W
        for cap in S3.CAPS:
            for algo in ALGOS:
                if (r.trace, f"{cap:.2f}", algo) not in done:
                    jobs.append((r.trace, r.stratum, str(t), n, bwss, int(cum[n_warm]), int(cum[n_warm + ev]),
                                 cap, algo))
    print(f"claims2-sized: {len(jobs)} runs", flush=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        for k, r in enumerate(ex.map(job, jobs), 1):
            rows.append(r)
            if k % 20 == 0:
                print(f"claims2-sized: {k}/{len(jobs)}", flush=True)
            with open(OUT_CSV, "w", newline="") as fh:   # checkpoint
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    df = pd.DataFrame(rows)
    out = {"n_errors": int((df.status != "ok").sum())}
    df = df[df.status == "ok"]
    for metric, j0 in (("eval_omr", 10), ("eval_bmr", 20)):
        piv = df.assign(v=df[metric].astype(float)).pivot_table(
            index=["trace", "stratum", "cap_frac"], columns="algo", values="v").dropna()
        res = {"n_pairs_complete": int(len(piv))}
        for k, (a, b) in enumerate(COMPARISONS):
            d = (piv[a] - piv[b]).to_numpy()
            tr = piv.index.get_level_values("trace").to_numpy()
            st = piv.index.get_level_values("stratum").to_numpy()
            naive = S3.ci(d, np.arange(len(d)), [20261210, 9, k, j0])
            clus = S3.ci(d, tr, [20261210, 9, k, j0 + 1])
            strat = S3.ci(d, st, [20261210, 9, k, j0 + 2])
            res[f"{a}_minus_{b}"] = dict(
                mean=float(d.mean()), median=float(np.median(d)), n_pairs=int(len(d)),
                pairs_better=int((d < 0).sum()), pairs_worse=int((d > 0).sum()),
                naive_pair_ci=naive, trace_cluster_ci=clus, stratum_cluster_ci=strat,
                naive_excludes_zero=bool(naive[0] > 0 or naive[1] < 0),
                cluster_excludes_zero=bool(clus[0] > 0 or clus[1] < 0),
                claim_supported_cluster=bool(clus[1] < 0))
        out[metric.replace("eval_", "")] = res
    (ROOT / "results/holdout/published_claims2_sized.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
