#!/usr/bin/env python3
"""Run the idealized parallel-policy-state counterfactual."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from run_study import BIN, ROOT, discover, trace_info

CONFIG = ROOT / "configs" / "ideal_migration.json"
DEFAULT_OUTPUT = ROOT / "results" / "raw" / "ideal_migration.csv"
EXPECTED_MODELS = {"DP-beta0", "DP-beta1", "CUSUM-high", "Periodic-med", "OracleTrig"}


def _run_job(job):
    label, family, source, trace_path, cap_frac, capacity, np_size, window, seed = job
    with tempfile.TemporaryDirectory(prefix="ideal_migration_") as tmp:
        prefix = Path(tmp) / "ideal"
        command = [
            str(BIN), "--mode", "ideal", "--trace", str(trace_path),
            "--label", label, "--family", family, "--source", source,
            "--cap-frac", cap_frac, "--C", str(capacity), "--np", str(np_size),
            "--window", str(window), "--seed", str(seed), "--out-prefix", str(prefix),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(
                f"ideal-migration run failed for {label} C={capacity}: "
                f"{result.stderr.strip()}"
            )
        with Path(f"{prefix}_ideal.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
    models = {row["model"] for row in rows}
    if models != EXPECTED_MODELS:
        raise ValueError(f"{label} C={capacity}: unexpected ideal models {models}")
    if len(rows) != len(EXPECTED_MODELS):
        raise ValueError(f"{label} C={capacity}: expected five ideal-model rows")
    for row in rows:
        if int(row["selected_miss"]) != int(row["total_miss"]):
            raise ValueError(f"{label} {row['model']}: inconsistent miss totals")
        if int(row["full_state_candidate_accesses"]) <= 0 or int(row["cpu_ns"]) <= 0:
            raise ValueError(f"{label} {row['model']}: missing execution-cost measurement")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, help="run only the first N sorted pairs (for smoke tests)")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    window = int(config["window_size"])
    seed = int(config["seed"])
    fractions = {f"{float(value):.2f}" for value in config["capacity_fractions"]}
    jobs = []
    for label, family, source, path in discover():
        info = trace_info(path)
        for cap_frac, capacity in info["caps"]:
            if cap_frac in fractions:
                jobs.append((label, family, source, path, cap_frac, capacity, info["np"], window, seed))
    jobs.sort(key=lambda job: (job[0], float(job[4])))
    if args.limit is not None:
        if args.limit < 1:
            raise ValueError("--limit must be positive")
        jobs = jobs[:args.limit]
    if not jobs:
        raise ValueError("no trace-capacity jobs discovered")

    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(_run_job, job) for job in jobs]
        for index, future in enumerate(as_completed(futures), start=1):
            rows.extend(future.result())
            if index % 20 == 0 or index == len(futures):
                print(f"ideal migration: {index}/{len(futures)} trace-capacity pairs")
    rows.sort(key=lambda row: (
        row["trace"], float(row["cap_frac"]), row["model"]
    ))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows for {len(jobs)} trace-capacity pairs to {args.output}")


if __name__ == "__main__":
    main()
