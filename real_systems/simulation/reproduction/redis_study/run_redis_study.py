#!/usr/bin/env python3
"""Real-system study (PREREG_ADDENDUM_REALSYSTEM.md section A): per pair, static runs of each redis policy
(repeats A and B on fresh servers) and a live run of the beta=0 replay-oracle schedule from repeat A.

Per-pair cache: results/redis_study/pairs/<trace>__<cap>.json (atomic write; resumable).
Env: WORKERS (default 6).
"""
from __future__ import annotations

import csv
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redis_lib as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/redis_study"
PAIRS = OUT / "pairs"
CAPS = (0.01, 0.05, 0.10)


def pair_file(trace, cap):
    return PAIRS / f"{trace}__{cap:.2f}.json"


def job(row, cap):
    trace, path = row["trace"], ROOT / row["path"]
    C = max(1, round(cap * int(row["wss"])))
    mm, db = R.calibrate_live(path, C)
    res = {"trace": trace, "stratum": row["stratum"], "cap_frac": cap, "C": C, "maxmemory": mm,
           "calib_dbsize": db, "static": {}, "live": None}
    R.TMPROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=R.TMPROOT) as td:
        for rep in ("A", "B"):
            for p in R.POLICIES:
                rows = R.replay(path, mm, p, Path(td) / f"{p}_{rep}.csv")
                res["static"][f"{p}|{rep}"] = {"misses": [int(r["misses"]) for r in rows],
                                               "dbsize": [int(r["dbsize"]) for r in rows],
                                               "elapsed_s": [float(r["elapsed_s"]) for r in rows]}
        nwin = len(res["static"][f"{R.POLICIES[0]}|A"]["misses"])
        sched = [min(R.POLICIES, key=lambda p: (res["static"][f"{p}|A"]["misses"][w], R.POLICIES.index(p)))
                 for w in range(nwin)]
        rows = R.replay(path, mm, sched, Path(td) / "live.csv")
        res["live"] = {"schedule": sched, "misses": [int(r["misses"]) for r in rows],
                       "dbsize": [int(r["dbsize"]) for r in rows],
                       "elapsed_s": [float(r["elapsed_s"]) for r in rows]}
    res["window"] = 50000
    f = pair_file(trace, cap)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res))
    tmp.replace(f)
    return trace, cap


def main():
    PAIRS.mkdir(parents=True, exist_ok=True)
    man = list(csv.DictReader(open(ROOT / "results/holdout/manifest.csv")))
    jobs = [(r, c) for c in CAPS for r in man if not pair_file(r["trace"], c).exists()]
    print(f"redis study: {len(jobs)} pairs to run", flush=True)
    done = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        futs = {ex.submit(job, r, c): (r["trace"], c) for r, c in jobs}
        for fu in as_completed(futs):
            try:
                fu.result()
                done += 1
                print(f"redis study: {done}/{len(jobs)} {futs[fu]}", flush=True)
            except Exception as e:  # keep going; failed pairs are re-run on the next invocation
                print(f"redis study: FAILED {futs[fu]}: {e}", flush=True)


if __name__ == "__main__":
    main()
