#!/usr/bin/env python3
"""Run matched policy-pool oracle comparisons on the primary trace pairs."""
from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from run_study import BIN, ROOT, discover, trace_info

CONFIG = ROOT / "configs" / "policy_pool_comparison.json"
DEFAULT_STATIC = ROOT / "results" / "raw" / "policy_pool_static.csv"
DEFAULT_ORACLE = ROOT / "results" / "raw" / "policy_pool_oracle.csv"


def _job_results(job):
    label, family, source, trace_path, cap_frac, capacity, np_size, window = job
    with tempfile.TemporaryDirectory(prefix="pool_oracle_") as tmp:
        prefix = Path(tmp) / "pool"
        command = [
            str(BIN), "--mode", "pool-oracle", "--trace", str(trace_path),
            "--label", label, "--family", family, "--source", source,
            "--cap-frac", cap_frac, "--C", str(capacity), "--np", str(np_size),
            "--window", str(window), "--out-prefix", str(prefix),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(
                f"pool oracle failed for {label} C={capacity}: "
                f"{result.stderr.strip()}"
            )
        outputs = []
        for suffix in ("pool_static", "pool_oracle"):
            path = Path(f"{prefix}_{suffix}.csv")
            with path.open(newline="", encoding="utf-8") as stream:
                outputs.append(list(csv.DictReader(stream)))
        return outputs


def _write_new(path, rows):
    if path.exists():
        raise FileExistsError(f"refusing to overwrite {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write to {path}")
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--static-output", type=Path, default=DEFAULT_STATIC)
    parser.add_argument("--oracle-output", type=Path, default=DEFAULT_ORACLE)
    args = parser.parse_args()
    if args.static_output.exists() or args.oracle_output.exists():
        raise FileExistsError("refusing to overwrite policy-pool raw results")
    import json
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    window = int(config["window_size"])
    capacity_fractions = {f"{float(value):.2f}" for value in config["capacity_fractions"]}
    jobs = []
    for label, family, source, path in discover():
        info = trace_info(path)
        for cap_frac, capacity in info["caps"]:
            if cap_frac in capacity_fractions:
                jobs.append(
                    (label, family, source, path, cap_frac, capacity, info["np"], window)
                )
    if not jobs:
        raise ValueError("no trace-capacity jobs discovered")

    static_rows, oracle_rows = [], []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(_job_results, job) for job in jobs]
        for index, future in enumerate(as_completed(futures), start=1):
            static, oracle = future.result()
            static_rows.extend(static)
            oracle_rows.extend(oracle)
            if index % 20 == 0 or index == len(futures):
                print(f"policy-pool comparison: {index}/{len(futures)} pairs")

    static_rows.sort(key=lambda row: (row["trace"], float(row["cap_frac"]), row["pool"], row["policy"]))
    oracle_rows.sort(
        key=lambda row: (
            row["trace"], float(row["cap_frac"]), row["pool"],
            float(row["cost_frac"]),
        )
    )
    _write_new(args.static_output, static_rows)
    _write_new(args.oracle_output, oracle_rows)
    print(
        f"wrote {len(static_rows)} static-pool rows and {len(oracle_rows)} "
        f"oracle rows for {len(jobs)} trace-capacity pairs"
    )


if __name__ == "__main__":
    main()
