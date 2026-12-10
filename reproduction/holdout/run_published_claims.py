#!/usr/bin/env python3
"""S3 of PREREGISTRATION_HOLDOUT.md: HAP P5 applied to published adaptive-policy claims.

libCacheSim's own LeCaR, Cacheus, ARC and LRU (commit 9fb64ef, --ignore-obj-size) on every
held-out trace-capacity pair; eval-span miss ratios matched to pathA_sim's span
(misses on the first N_warm+T*W requests minus misses on the first N_warm).

Writes results/holdout/raw/libcachesim_policies.csv and results/holdout/published_claims.json
"""
from __future__ import annotations

import csv
import json
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CACHESIM = os.environ.get("CACHESIM", str(Path.home() / "libCacheSim/_build/bin/cachesim"))
TMP = Path(os.environ.get("LCS_TMP", "/tmp/claude-lcs-holdout"))
RAW = ROOT / "results/holdout/raw"
W = 50000
CAPS = (0.01, 0.05, 0.10)
ALGOS = ["lru", "arc", "lecar", "cacheus"]
COMPARISONS = [("lecar", "arc"), ("lecar", "lru"), ("cacheus", "arc"), ("cacheus", "lru")]
B = 10_000


def txt(name, path):
    """Write the trace as libCacheSim oracleGeneral binary (24-byte records; same IDs and order).
    libCacheSim's txt reader needed >8 GB on 5M-request traces; the binary reader needs ~0.2 GB."""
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
    return dict(trace=trace, stratum=stratum, cap_frac=f"{cap:.2f}", C=C, algo=algo,
                eval_refs=ev, eval_mr="" if mr is None else f"{mr:.6f}",
                status="ok" if mr is not None else "error_or_timeout")


def ci(values, clusters, seed):
    df = pd.DataFrame({"v": values, "c": clusters})
    g = df.groupby("c").v.agg(["sum", "count"])
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(B, len(g)))
    boot = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return float(lo), float(hi)


def main():
    man = pd.read_csv(ROOT / "results/holdout/manifest.csv")
    jobs = []
    for _, r in man.iterrows():
        t = txt(r.trace, ROOT / r.path)
        for cap in CAPS:
            for algo in ALGOS:
                jobs.append((r.trace, r.stratum, str(t), int(r.refs), int(r.wss), cap, algo))
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        rows = list(ex.map(job, jobs))
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / "libcachesim_policies.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    df = pd.DataFrame(rows)
    df = df[df.status == "ok"].assign(eval_mr=lambda d: d.eval_mr.astype(float))
    piv = df.pivot_table(index=["trace", "stratum", "cap_frac"], columns="algo", values="eval_mr").dropna()
    out = {"n_pairs_complete": int(len(piv)), "n_errors": int(sum(r["status"] != "ok" for r in rows))}
    for k, (a, b) in enumerate(COMPARISONS):
        d = (piv[a] - piv[b]).to_numpy()
        tr = piv.index.get_level_values("trace").to_numpy()
        st = piv.index.get_level_values("stratum").to_numpy()
        pairs = np.arange(len(d))
        naive = ci(d, pairs, [20261210, 5, k, 0])
        clus = ci(d, tr, [20261210, 5, k, 1])
        strat = ci(d, st, [20261210, 5, k, 2])
        out[f"{a}_minus_{b}"] = dict(
            mean=float(d.mean()), median=float(np.median(d)), n_pairs=int(len(d)),
            pairs_better=int((d < 0).sum()), pairs_worse=int((d > 0).sum()),
            naive_pair_ci=naive, trace_cluster_ci=clus, stratum_cluster_ci=strat,
            naive_excludes_zero=bool(naive[0] > 0 or naive[1] < 0),
            cluster_excludes_zero=bool(clus[0] > 0 or clus[1] < 0),
            claim_supported_cluster=bool(clus[1] < 0))
    (ROOT / "results/holdout/published_claims.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
