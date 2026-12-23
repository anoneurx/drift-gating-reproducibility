#!/usr/bin/env python3
"""Run the state-aware beam-search oracle on the primary trace pairs.

Unlike the independent-replay DP, each beam node keeps one real cache state.
A switch transfers the current resident set and coarse access counts through
Policy::load(), exactly as the live/controller path does.  The best schedule
found is an achievable state-carrying schedule, so its gain is a lower bound
on achievable gain (not an upper bound on state-carrying misses).

Default configuration: W=50,000; capacities 1%, 5%, 10% WSS; beam widths
{1, 4}; normalized switch costs {0, 1}.  Both the state-preserving
controller6 pool and the full all21 pool are written.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from run_study import BIN, ROOT, discover, trace_info, write_csv

TMP_ROOT = Path("/tmp/opencode/state_aware_tmp")
DEFAULT_OUTPUT = ROOT / "results" / "raw" / "state_aware.csv"


def run_job(job):
    label, family, source, path, cap_frac, cap, np_sz, window, beam, costs, pools = job
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMP_ROOT) as td:
        pref = Path(td) / "out"
        cmd = [
            str(BIN), "--mode", "stateaware", "--trace", str(path),
            "--label", label, "--family", family, "--source", source,
            "--cap-frac", cap_frac, "--C", str(cap), "--np", str(np_sz),
            "--window", str(window), "--beam", beam, "--cost-fracs", costs,
            "--out-prefix", str(pref),
        ]
        if pools:
            cmd += ["--state-pools", pools]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"{label} C={cap}: {proc.stderr.strip()}")
        fp = Path(str(pref) + "_stateaware.csv")
        with open(fp, newline="") as fh:
            return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--results-dir", default=str(DEFAULT_OUTPUT.parent))
    ap.add_argument("--output", default=str(DEFAULT_OUTPUT))
    ap.add_argument("--window", type=int, default=50000)
    ap.add_argument("--beam", default="1,4")
    ap.add_argument("--cost-fracs", default="0,1")
    ap.add_argument("--pools", default="", help="comma list, e.g. modern6 (default: controller6,all21)")
    ap.add_argument("--force", action="store_true", help="replace an existing output CSV")
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists() and not args.force:
        raise FileExistsError(f"refusing to overwrite {out}; pass --force for a deliberate rerun")
    traces = discover()
    jobs = []
    for label, family, source, path in traces:
        info = trace_info(path)
        for cf, cap in info["caps"]:
            jobs.append((
                label, family, source, path, cf, cap, info["np"],
                args.window, args.beam, args.cost_fracs, args.pools,
            ))

    rows = []
    done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_job, j) for j in jobs]
        for fut in as_completed(futs):
            rows.extend(fut.result())
            done += 1
            if done % 10 == 0 or done == len(jobs):
                print(f"state-aware: {done}/{len(jobs)} pairs")

    rows.sort(key=lambda r: (
        r["trace"], float(r["cap_frac"]), r["pool"],
        int(r["beam_width"]), float(r["cost_frac"]),
    ))
    out.parent.mkdir(parents=True, exist_ok=True)
    write_csv(out, rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
