#!/usr/bin/env python3
"""Execute the independent-replay DP schedule in a live, state-carrying cache.

For every (trace, capacity) pair at W=50k this writes one row for c=0 and one
for c=C.  The live execution migrates resident pages and coarse access counts
at each DP boundary with Policy::load(), so the gap to the independent-replay
oracle is a measured state-transfer penalty, not an assumed fraction of C.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from run_study import BIN, ROOT, discover, trace_info, write_csv

TMP_ROOT = Path("/tmp/opencode/live_oracle_tmp")


def run_job(job):
    label, family, source, path, cap_frac, cap, np_sz, window = job
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMP_ROOT) as td:
        pref = Path(td) / "out"
        cmd = [
            str(BIN), "--mode", "live", "--trace", str(path),
            "--label", label, "--family", family, "--source", source,
            "--cap-frac", cap_frac, "--C", str(cap), "--np", str(np_sz),
            "--window", str(window), "--out-prefix", str(pref),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"{label} C={cap}: {proc.stderr.strip()}")
        fp = Path(str(pref) + "_live.csv")
        with open(fp, newline="") as fh:
            return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--results-dir", default=str(ROOT / "results" / "raw"))
    ap.add_argument("--window", type=int, default=50000)
    ap.add_argument(
        "--windows",
        help="comma-separated evaluation windows; overrides --window",
    )
    ap.add_argument(
        "--output",
        help="output CSV path; defaults to <results-dir>/live_oracle.csv",
    )
    ap.add_argument("--force", action="store_true", help="replace an existing output CSV")
    args = ap.parse_args()

    windows = (
        [int(value) for value in args.windows.split(",")]
        if args.windows else [args.window]
    )
    if not windows or any(window <= 0 for window in windows):
        ap.error("window sizes must be positive")
    out = (
        Path(args.output) if args.output
        else Path(args.results_dir) / "live_oracle.csv"
    )
    if out.exists() and not args.force:
        raise FileExistsError(f"refusing to overwrite {out}; choose a new path or pass --force")
    traces = discover()
    jobs = []
    for label, family, source, path in traces:
        info = trace_info(path)
        for cf, cap in info["caps"]:
            for window in windows:
                jobs.append((label, family, source, path, cf, cap, info["np"], window))

    rows = []
    done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_job, j) for j in jobs]
        for fut in as_completed(futs):
            rows.extend(fut.result())
            done += 1
            if done % 20 == 0 or done == len(jobs):
                print(f"live oracle: {done}/{len(jobs)}")

    rows.sort(key=lambda r: (
        r["trace"], float(r["cap_frac"]), int(r["window"]),
        float(r["switch_cost"]),
    ))
    out.parent.mkdir(parents=True, exist_ok=True)
    write_csv(out, rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
