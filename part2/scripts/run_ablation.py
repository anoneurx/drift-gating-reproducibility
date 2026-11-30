#!/usr/bin/env python3
"""Run the controller-component ablation on the Part-2 real corpus.

For every (trace, capacity) the simulator's ``--mode ablation`` compares four
configurations that isolate two design choices:

  FullShadow                 continuous shadow evaluation, no switch-cost term
  FullShadow-CostAware       + cost-aware switching (objective charges c=C)
  PersistentShadow           shadow state carried across epochs
  PersistentShadow-CostAware both

The difference between rows therefore attributes miss-ratio changes to
*cost-awareness* and to *carrying shadow state*, which is exactly the
"state carried" / "cost-aware" evidence Part 2 needs.

Writes ``part2/results/ablation.csv``.

Usage:
    python3 part2/scripts/run_ablation.py --workers 8
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
ROOT = PART2.parent
BIN = ROOT / "src" / "pathA_sim"
MANIFEST = PART2 / "traces" / "manifest.csv"
OUT = PART2 / "results"
TMP = OUT / "_abl_tmp"

CAP_FRACS = (0.01, 0.05, 0.10, 0.25, 0.50)
WINDOW = 50000


def trace_info(path: Path):
    ids = np.fromfile(path, dtype="<u4")
    return {"refs": int(ids.size), "wss": int(np.unique(ids).size),
            "np": int(ids.max()) + 1}


def run_one(job):
    label, family, source, path, cap_frac, cap, np_sz = job
    TMP.mkdir(parents=True, exist_ok=True)
    pref = TMP / f"{label}_{cap_frac}"
    cmd = [str(BIN), "--mode", "ablation", "--trace", str(path), "--label", label,
           "--family", family, "--source", source, "--cap-frac", str(cap_frac),
           "--C", str(cap), "--np", str(np_sz), "--window", str(WINDOW),
           "--out-prefix", str(pref)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{label} C={cap}: {proc.stderr.strip()}")
    fp = Path(str(pref) + "_ablation.csv")
    with open(fp, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for p in TMP.glob(pref.name + "_*.csv"):
        p.unlink(missing_ok=True)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)
    if not BIN.exists():
        print(f"missing simulator binary: {BIN}", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, newline="") as fh:
        traces = list(csv.DictReader(fh))

    jobs = []
    for r in traces:
        p = Path(r["path"])
        if not p.is_absolute():
            p = ROOT / p
        info = trace_info(p)
        for cf in CAP_FRACS:
            cap = max(1, round(info["wss"] * cf))
            jobs.append((r["trace"], r["family"], r["source"], p, cf, cap, info["np"]))

    acc, done = [], 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, j) for j in jobs]
        for fut in as_completed(futs):
            acc.extend(fut.result())
            done += 1
            if done % 40 == 0 or done == len(jobs):
                print(f"  {done}/{len(jobs)}")
    acc.sort(key=lambda r: (r["trace"], r["cap_frac"], r["controller"]))
    with open(OUT / "ablation.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(acc[0].keys()))
        w.writeheader()
        w.writerows(acc)
    print(f"wrote ablation.csv rows={len(acc)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
