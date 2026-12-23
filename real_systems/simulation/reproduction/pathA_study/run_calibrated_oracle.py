#!/usr/bin/env python3
"""Evaluate pair-specific empirical and window-p90 switch costs with the DP oracle."""
from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from run_study import BIN, ROOT, discover, trace_info

DEFAULT_INPUT = ROOT / "results" / "raw" / "switch_cost_calibration.csv"
DEFAULT_OUTPUT = ROOT / "results" / "raw" / "calibrated_oracle.csv"


def _read_inputs(calibration_path):
    with calibration_path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    lookup = {label: (family, source, path) for label, family, source, path in discover()}
    jobs = []
    skipped = 0
    for row in rows:
        if row["record_type"] != "pair_window":
            continue
        if row["empirical_cost_misses"] == "":
            skipped += 1
            continue
        try:
            family, source, trace_path = lookup[row["trace"]]
        except KeyError as exc:
            raise ValueError(f"trace missing from current manifest: {row['trace']}") from exc
        info = trace_info(trace_path)
        capacity = next(
            (cap for frac, cap in info["caps"] if frac == row["cap_frac"]), None
        )
        if capacity is None or capacity != int(row["C"]):
            raise ValueError(
                f"capacity mismatch for {row['trace']} {row['cap_frac']}: "
                f"{capacity} != {row['C']}"
            )
        jobs.append((
            row, family, source, trace_path, capacity, info["np"],
            float(row["empirical_cost_misses"]),
            float(row["window_p90_cost_misses"]),
        ))
    if not jobs:
        raise ValueError("no pair-window rows have an observed empirical switch cost")
    return jobs, skipped


def _run_job(job):
    row, family, source, trace_path, capacity, np_size, empirical, upper_p90 = job
    with tempfile.TemporaryDirectory(prefix="calibrated_oracle_") as tmp:
        prefix = Path(tmp) / "oracle"
        command = [
            str(BIN), "--mode", "calibrated", "--trace", str(trace_path),
            "--label", row["trace"], "--family", family, "--source", source,
            "--cap-frac", row["cap_frac"], "--C", str(capacity),
            "--np", str(np_size), "--window", row["window"],
            "--empirical-switch-cost", f"{empirical:.9f}",
            "--upper-switch-cost", f"{upper_p90:.9f}",
            "--out-prefix", str(prefix),
        ]
        proc = subprocess.run(command, capture_output=True, text=True)
        if proc.returncode:
            raise RuntimeError(
                f"calibrated oracle failed for {row['trace']} C={capacity} "
                f"W={row['window']}: {proc.stderr.strip()}"
            )
        with Path(str(prefix) + "_calibrated.csv").open(
            newline="", encoding="utf-8"
        ) as stream:
            output = list(csv.DictReader(stream))
        for result in output:
            status = row["cost_observation_status"]
            result["calibration_source"] = (
                "no_switch_at_zero_cost_assumption"
                if result["cost_model"] == "empirical"
                and status == "no_switch_at_zero_cost"
                else (
                    "observed_zero_cost_schedule"
                    if result["cost_model"] == "empirical"
                    else "window_p90_positive_post_switch_penalty"
                )
            )
            result["calibration_trace"] = row["trace"]
            result["calibration_family"] = row["family"]
            result["calibration_observation_status"] = status
            result["calibration_empirical_cost"] = row["empirical_cost_misses"]
            result["calibration_window_p90_cost"] = row["window_p90_cost_misses"]
        return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    jobs, skipped = _read_inputs(args.input)
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(_run_job, job) for job in jobs]
        for index, future in enumerate(as_completed(futures), start=1):
            rows.extend(future.result())
            if index % 20 == 0 or index == len(futures):
                print(f"calibrated oracle: {index}/{len(futures)} pair-windows")
    if not rows:
        raise ValueError("calibrated oracle emitted no rows")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with args.output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(
        f"wrote {len(rows)} results from {len(jobs)} pair-windows "
        f"to {args.output}; skipped {skipped} rows without an empirical cost input"
    )


if __name__ == "__main__":
    main()
