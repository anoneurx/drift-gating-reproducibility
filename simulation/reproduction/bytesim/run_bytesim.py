#!/usr/bin/env python3
"""Object-size study (PREREG_ADDENDUM_REALSYSTEM.md section B): bytesim on 53 traces x 3 caps x 2 objectives.
Per-row cache results/bytesim/rows/<trace>__<cap>__<objective>.csv (atomic); then results/bytesim/rows.csv.
Env: WORKERS (default 6)."""
from __future__ import annotations

import csv
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = Path(os.environ.get("BYTESIM_BIN", ROOT / "src/bytesim"))
OUT = Path(os.environ.get("BYTESIM_OUT", ROOT / "results/bytesim"))
ROWS = OUT / "rows"
CAPS = (0.01, 0.05, 0.10)
OBJ = ("byte", "obj")


def target(trace, cap, obj):
    return ROWS / f"{trace}__{cap:.2f}__{obj}.csv"


def job(row, cap, obj):
    t = target(row["trace"], cap, obj)
    tmp = t.with_suffix(".tmp")
    cmd = [str(BIN), "--ids", str(ROOT / row["path"]), "--sizes",
           str(ROOT / "traces_holdout_sized" / f"{row['trace']}.size.bin"), "--cap-frac", f"{cap:.2f}",
           "--objective", obj, "--beam", "4", "--label", row["trace"], "--out", str(tmp)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-300:])
    rows = list(csv.DictReader(open(tmp)))
    if len(rows) != 1 or any(v in (None, "") for v in rows[0].values()):
        raise RuntimeError(f"incomplete output {tmp}")
    tmp.replace(t)
    return row["trace"], cap, obj


def main():
    ROWS.mkdir(parents=True, exist_ok=True)
    man = list(csv.DictReader(open(ROOT / "results/holdout/manifest.csv")))
    strat = {r["trace"]: r["stratum"] for r in man}
    jobs = [(r, c, o) for o in OBJ for c in CAPS for r in man if not target(r["trace"], c, o).exists()]
    print(f"bytesim: {len(jobs)} jobs", flush=True)
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "6"))) as ex:
        futs = {ex.submit(job, *j): (j[0]["trace"], j[1], j[2]) for j in jobs}
        for k, fu in enumerate(as_completed(futs), 1):
            try:
                fu.result()
                print(f"bytesim: {k}/{len(jobs)} {futs[fu]}", flush=True)
            except Exception as e:
                print(f"bytesim: FAILED {futs[fu]}: {e}", flush=True)
    allrows = []
    for f in sorted(ROWS.glob("*.csv")):
        r = next(csv.DictReader(open(f)))
        r["stratum"] = strat[r["trace"]]
        allrows.append(r)
    with open(OUT / "rows.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(allrows[0]))
        w.writeheader()
        w.writerows(allrows)
    print(f"bytesim: wrote {len(allrows)} rows", flush=True)


if __name__ == "__main__":
    main()
