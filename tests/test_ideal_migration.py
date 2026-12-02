#!/usr/bin/env python3
"""Smoke-test ideal-migration CSV output, candidate counts, and DP agreement."""
from __future__ import annotations

import csv
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "src" / "pathA_sim"


def main():
    with tempfile.TemporaryDirectory(prefix="test_ideal_migration_") as tmp:
        root = Path(tmp)
        trace = root / "tiny.bin"
        refs = [((i * 7) + (i // 5)) % 12 for i in range(100)]
        trace.write_bytes(b"".join(struct.pack("<I", value) for value in refs))
        prefix = root / "result"
        subprocess.run(
            [
                str(SIM), "--mode", "ideal", "--trace", str(trace),
                "--label", "tiny", "--family", "test", "--source", "synthetic",
                "--cap-frac", "0.50", "--C", "6", "--np", "16",
                "--window", "10", "--out-prefix", str(prefix),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        with Path(f"{prefix}_ideal.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
    by_model = {row["model"]: row for row in rows}
    expected = {"DP-beta0", "DP-beta1", "CUSUM-high", "Periodic-med", "OracleTrig"}
    assert set(by_model) == expected, set(by_model)
    assert int(by_model["DP-beta0"]["full_state_candidate_accesses"]) == 100 * 21
    assert int(by_model["CUSUM-high"]["full_state_candidate_accesses"]) == 100 * 6
    assert int(by_model["DP-beta0"]["selected_miss"]) == int(by_model["DP-beta0"]["total_miss"])
    assert int(by_model["DP-beta1"]["selected_miss"]) == int(by_model["DP-beta1"]["total_miss"])
    assert int(by_model["DP-beta0"]["cpu_ns"]) > 0
    assert int(by_model["DP-beta0"]["rss_after_bytes"]) > 0
    print("ideal-migration smoke test passed")


if __name__ == "__main__":
    main()
