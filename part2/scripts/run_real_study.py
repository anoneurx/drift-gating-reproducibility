#!/usr/bin/env python3
"""Run the headroom study on the Part-2 real-application corpus.

For every (trace, capacity) it runs the validated simulator twice:
  * ``--mode all``     -> oracle ceiling, per-policy miss ratios, 17 controllers (W=50k)
  * ``--mode windows`` -> per-window series used for detection/reversal (W=5k)

Capacities are fractions of each trace's working-set size
{0.01, 0.05, 0.10, 0.25, 0.50}. Outputs land in ``part2/results/``:
  oracle_summary.csv, oracle_policy.csv, controllers.csv, windows.csv

Usage:
    python3 part2/scripts/run_real_study.py --workers 8
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
ROOT = PART2.parent
BIN = ROOT / "src" / "pathA_sim"
MANIFEST = PART2 / "traces" / "manifest.csv"
OUT = PART2 / "results"
TMP = OUT / "_tmp"

CAP_FRACS = (0.01, 0.05, 0.10, 0.25, 0.50)
W_MAIN = 50000
W_SERIES = 5000


def trace_info(path: Path):
    ids = np.fromfile(path, dtype="<u4")
    if ids.size == 0:
        raise ValueError(f"empty trace: {path}")
    return {"refs": int(ids.size), "wss": int(np.unique(ids).size),
            "np": int(ids.max()) + 1}


def run_one(job):
    label, family, source, path, cap_frac, cap, np_sz, window, mode = job
    TMP.mkdir(parents=True, exist_ok=True)
    pref = TMP / f"{label}_{cap_frac}_{window}_{mode}"
    cmd = [str(BIN), "--mode", mode, "--trace", str(path), "--label", label,
           "--family", family, "--source", source, "--cap-frac", str(cap_frac),
           "--C", str(cap), "--np", str(np_sz), "--window", str(window),
           "--out-prefix", str(pref)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{label} C={cap} w={window} {mode}: {proc.stderr.strip()}")
    res = {}
    for tag in ("oracle_summary", "policy", "controllers", "windows"):
        fp = Path(str(pref) + f"_{tag}.csv")
        if fp.exists():
            with open(fp, newline="") as fh:
                res[tag] = list(csv.DictReader(fh))
    # The simulator's windows mode omits capacity columns; inject them so the
    # combined windows.csv keeps the five capacities distinct.
    for row in res.get("windows", []):
        row["cap_frac"] = str(cap_frac)
        row["C"] = str(cap)
        row["window"] = str(window)
        row["family"] = family
        row["source"] = source
    for p in TMP.glob(pref.name + "_*.csv"):
        p.unlink(missing_ok=True)
    return res


def write_csv(path: Path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)

    if not BIN.exists():
        print(f"missing simulator binary: {BIN} (run `make build`)", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)

    with open(MANIFEST, newline="") as fh:
        traces = list(csv.DictReader(fh))

    jobs = []
    run_manifest = []
    for r in traces:
        p = Path(r["path"])
        if not p.is_absolute():
            p = ROOT / p
        info = trace_info(p)
        run_manifest.append({**{k: r[k] for k in ("trace", "family", "source")},
                             "path": str(p.relative_to(ROOT)), **info})
        for cf in CAP_FRACS:
            cap = max(1, round(info["wss"] * cf))
            jobs.append((r["trace"], r["family"], r["source"], p, cf, cap,
                         info["np"], W_MAIN, "all"))
            jobs.append((r["trace"], r["family"], r["source"], p, cf, cap,
                         info["np"], W_SERIES, "windows"))

    write_csv(OUT / "run_manifest.csv", run_manifest)
    print(f"{len(traces)} traces x {len(CAP_FRACS)} caps -> {len(jobs)} simulator runs")

    acc = {"oracle_summary": [], "policy": [], "controllers": [], "windows": []}
    done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, j) for j in jobs]
        for fut in as_completed(futs):
            res = fut.result()
            for k in acc:
                acc[k].extend(res.get(k, []))
            done += 1
            if done % 40 == 0 or done == len(jobs):
                print(f"  {done}/{len(jobs)}")

    for k, rows in acc.items():
        rows.sort(key=lambda r: (r.get("trace", ""), r.get("cap_frac", ""),
                                 r.get("window", r.get("window_idx", "")),
                                 r.get("controller", r.get("policy", ""))))
        write_csv(OUT / f"{k}.csv", rows)
    print("wrote:", ", ".join(f"{k}={len(v)}" for k, v in acc.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
