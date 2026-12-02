#!/usr/bin/env python3
"""Re-run the hand-checked oracle examples and save their asserted CSV results."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "oracle_counterexamples.json"
SOURCE = ROOT / "tests" / "validate_oracle_bound.cpp"
DEFAULT_OUTPUT = ROOT / "results" / "raw" / "oracle_counterexamples.csv"
FIELDS = [
    "example",
    "capacity",
    "windows",
    "window_length",
    "switch_cost",
    "independent_replay_misses",
    "state_carrying_misses",
    "state_carrying_schedule",
]


def verify(output: Path) -> int:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    expected = {item["id"]: item for item in config["examples"]}
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="oracle_counterexamples_") as tmp:
        executable = Path(tmp) / "validate_oracle_bound"
        generated = Path(tmp) / "oracle_counterexamples.csv"
        subprocess.run(
            [
                "g++", "-O2", "-std=c++17", "-Wall", "-Wextra",
                "-o", str(executable), str(SOURCE),
            ],
            check=True,
        )
        result = subprocess.run(
            [str(executable), str(generated)],
            check=True,
            capture_output=True,
            text=True,
        )
        print(result.stdout, end="")
        with generated.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))

    if {row["example"] for row in rows} != set(expected):
        raise ValueError("counterexample output does not match configured examples")
    for row in rows:
        spec = expected[row["example"]]
        for field in ("capacity", "switch_cost", "independent_replay_misses", "state_carrying_misses"):
            if int(row[field]) != int(spec[field]):
                raise AssertionError(
                    f"{row['example']} {field}: {row[field]} != {spec[field]}"
                )
        if row["state_carrying_schedule"] != spec["state_carrying_schedule"]:
            raise AssertionError(f"{row['example']}: unexpected schedule")
        expected_windows = spec.get("windows", len(spec.get("segment_lengths", [])))
        if int(row["windows"]) != expected_windows:
            raise AssertionError(
                f"{row['example']} windows: {row['windows']} != {expected_windows}"
            )
        expected_window_length = spec.get("window_length")
        if expected_window_length is not None and int(row["window_length"]) != expected_window_length:
            raise AssertionError(f"{row['example']}: unexpected window length")
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} verified examples to {output}")
    return len(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    verify(args.output)


if __name__ == "__main__":
    main()
