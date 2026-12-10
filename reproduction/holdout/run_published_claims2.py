#!/usr/bin/env python3
"""Second published-claim audit (PREREG_ADDENDUM_REALSYSTEM.md section C): libCacheSim s3fifo, sieve, wtinyLFU on
all 159 held-out pairs (matched spans, --ignore-obj-size, same conversion as S3); LRU and ARC reused from
results/holdout/raw/libcachesim_policies.csv. Writes raw/libcachesim_policies2.csv and published_claims2.json.
Env: LCS_TMP (oracleGeneral conversions), WORKERS."""
from __future__ import annotations

import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_published_claims as S3  # noqa: E402  (txt, job, ci, CAPS, RAW)

ROOT = S3.ROOT
ALGOS = ["s3fifo", "sieve", "wtinyLFU"]
COMPARISONS = [("s3fifo", "arc"), ("s3fifo", "lru"), ("s3fifo", "wtinyLFU"), ("sieve", "arc"), ("sieve", "lru")]


def ci(values, clusters, seed):
    return S3.ci(values, clusters, seed)


def main():
    man = pd.read_csv(ROOT / "results/holdout/manifest.csv")
    out_csv = S3.RAW / "libcachesim_policies2.csv"
    done = set()
    if out_csv.exists():
        for r in csv.DictReader(open(out_csv)):
            if r["status"] == "ok":
                done.add((r["trace"], r["cap_frac"], r["algo"]))
    jobs = []
    for _, r in man.iterrows():
        t = S3.txt(r.trace, ROOT / r.path)
        for cap in S3.CAPS:
            for algo in ALGOS:
                if (r.trace, f"{cap:.2f}", algo) not in done:
                    jobs.append((r.trace, r.stratum, str(t), int(r.refs), int(r.wss), cap, algo))
    print(f"claims2: {len(jobs)} runs", flush=True)
    rows = [r for r in csv.DictReader(open(out_csv))] if out_csv.exists() else []
    rows = [r for r in rows if r["status"] == "ok"]
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        for k, r in enumerate(ex.map(S3.job, jobs), 1):
            rows.append(r)
            if k % 20 == 0:
                print(f"claims2: {k}/{len(jobs)}", flush=True)
            with open(out_csv, "w", newline="") as fh:   # checkpoint
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    old = pd.read_csv(S3.RAW / "libcachesim_policies.csv", dtype={"cap_frac": str})
    old = old[old.algo.isin(["lru", "arc"])]
    df = pd.concat([old, pd.DataFrame(rows).astype({"cap_frac": str})])
    df = df[df.status == "ok"].assign(eval_mr=lambda d: d.eval_mr.astype(float))
    piv = df.pivot_table(index=["trace", "stratum", "cap_frac"], columns="algo", values="eval_mr").dropna()
    out = {"n_pairs_complete": int(len(piv)), "n_errors": int(sum(r["status"] != "ok" for r in rows))}
    for k, (a, b) in enumerate(COMPARISONS):
        d = (piv[a] - piv[b]).to_numpy()
        tr = piv.index.get_level_values("trace").to_numpy()
        st = piv.index.get_level_values("stratum").to_numpy()
        naive = ci(d, np.arange(len(d)), [20261210, 9, k, 0])
        clus = ci(d, tr, [20261210, 9, k, 1])
        strat = ci(d, st, [20261210, 9, k, 2])
        out[f"{a}_minus_{b}"] = dict(
            mean=float(d.mean()), median=float(np.median(d)), n_pairs=int(len(d)),
            pairs_better=int((d < 0).sum()), pairs_worse=int((d > 0).sum()),
            naive_pair_ci=naive, trace_cluster_ci=clus, stratum_cluster_ci=strat,
            naive_excludes_zero=bool(naive[0] > 0 or naive[1] < 0),
            cluster_excludes_zero=bool(clus[0] > 0 or clus[1] < 0),
            claim_supported_cluster=bool(clus[1] < 0))
    (ROOT / "results/holdout/published_claims2.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
