#!/usr/bin/env python3
"""EXPLORATORY (added after the second supervisor review, 2026-12-10): HC4 on the held-out corpus with the
modern5 pool (modern6 without CAR, whose implementation differs from libCacheSim and from published CAR).
Runs src/pathA_sim --mode stateaware --state-pools modern5 --beam 1 --cost-fracs 0 per pair (only the P1
oracle value is used), then applies analyze_holdout.hc4's decomposition and seeds unchanged.
Per-pair cache: results/holdout/raw/exploratory_modern5/<trace>__<cap>.csv. Output:
results/holdout/exploratory_hc4_modern5.json. Env: WORKERS."""
import csv
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_holdout as A  # noqa: E402
import run_holdout as H  # noqa: E402

CACHE = A.RAW / "exploratory_modern5"


def job(row, cap):
    out = CACHE / f"{row['trace']}__{cap:.2f}.csv"
    if out.exists():
        return out
    C = max(1, round(cap * int(row["wss"])))
    tmpd = Path(os.environ.get("HOLDOUT_TMP", str(A.ROOT / ".work/holdout_tmp")))
    tmpd.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmpd) as td:
        H.sim("stateaware", A.ROOT / row["path"], row["trace"], row["trace"], cap, C, int(row["wss"]),
              Path(td) / "m5", ["--state-pools", "modern5", "--beam", "1", "--cost-fracs", "0"])
        rows = H.read(Path(td) / "m5_stateaware.csv")
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    tmp.replace(out)
    return out


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    man = list(csv.DictReader(open(A.OUT / "manifest.csv")))
    jobs = [(r, c) for r in man for c in H.CAPS]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "7"))) as ex:
        futs = [ex.submit(job, r, c) for r, c in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            f.result()
            if k % 20 == 0:
                print(f"modern5: {k}/{len(jobs)}", flush=True)
    sa = pd.concat([pd.read_csv(f) for f in sorted(CACHE.glob("*.csv"))])
    assert len(sa) == 159, len(sa)
    A.POOL_POLICIES["modern5"] = ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]
    orig = A.state_aware
    strat = pd.read_csv(A.OUT / "manifest.csv")[["trace", "stratum"]]
    sa = sa.drop(columns=[c for c in ("stratum",) if c in sa.columns]).merge(strat, on="trace")
    A.state_aware = lambda pool, beta: sa if pool == "modern5" else orig(pool, beta)
    res = A.hc4("modern5")
    res["label"] = "exploratory"
    (A.OUT / "exploratory_hc4_modern5.json").write_text(json.dumps(res, indent=2, default=float) + "\n")
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
