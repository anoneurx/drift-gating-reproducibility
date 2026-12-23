#!/usr/bin/env python3
"""Persistent-shadow sampling/capacity frontier.

Runs one representative trace per workload family (the longest trace in the
family) at 1%, 5% and 10% WSS.  Each variant reports miss ratio, measured
ns/reference and the shadow capacity in pages, so the gain can be plotted
against both CPU and memory cost.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from run_study import BIN, ROOT, discover, trace_info, write_csv

TMP_ROOT = Path("/tmp/opencode/pfrontier_tmp")


def run_job(job):
    label, family, source, path, cap_frac, cap, np_sz, window = job
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMP_ROOT) as td:
        pref = Path(td) / "out"
        cmd = [
            str(BIN), "--mode", "pfrontier", "--trace", str(path),
            "--label", label, "--family", family, "--source", source,
            "--cap-frac", cap_frac, "--C", str(cap), "--np", str(np_sz),
            "--window", str(window), "--out-prefix", str(pref),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"{label} C={cap}: {proc.stderr.strip()}")
        fp = Path(str(pref) + "_pfrontier.csv")
        with open(fp, newline="") as fh:
            return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--results-dir", default=str(ROOT / "results" / "raw"))
    ap.add_argument("--window", type=int, default=50000)
    args = ap.parse_args()

    by_family = defaultdict(list)
    for rec in discover():
        by_family[rec[1]].append(rec)
    selected = []
    for fam, recs in sorted(by_family.items()):
        # Longest trace in the family is the most informative representative.
        recs.sort(key=lambda r: trace_info(r[3])["refs"], reverse=True)
        selected.append(recs[0])

    jobs = []
    for label, family, source, path in selected:
        info = trace_info(path)
        for cf, cap in info["caps"]:
            jobs.append((label, family, source, path, cf, cap, info["np"], args.window))

    rows = []
    done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_job, j) for j in jobs]
        for fut in as_completed(futs):
            rows.extend(fut.result())
            done += 1
            if done % 10 == 0 or done == len(jobs):
                print(f"pfrontier: {done}/{len(jobs)}")
    rows.sort(key=lambda r: (r["trace"], float(r["cap_frac"]), float(r["sample_rate"]),
                             float(r["shadow_cap_frac"])))
    out = Path(args.results_dir) / "pfrontier.csv"
    write_csv(out, rows)
    print(f"wrote {out} ({len(rows)} rows, {len(selected)} traces)")


if __name__ == "__main__":
    main()
