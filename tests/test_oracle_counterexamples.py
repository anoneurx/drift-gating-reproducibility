#!/usr/bin/env python3
"""Verify the machine-readable output for the hand-checked oracle examples."""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reproduction" / "pathA_study"))
from verify_oracle_counterexamples import verify  # noqa: E402


class OracleCounterexampleOutputTest(unittest.TestCase):
    def test_examples_are_asserted_and_written_as_csv(self):
        with tempfile.TemporaryDirectory(prefix="oracle_counterexample_test_") as tmp:
            output = Path(tmp) / "counterexamples.csv"
            self.assertEqual(verify(output), 4)
            with output.open(newline="", encoding="utf-8") as stream:
                rows = {row["example"]: row for row in csv.DictReader(stream)}
        self.assertEqual(
            (rows["c2_full_trace_warm_state"]["independent_replay_misses"],
             rows["c2_full_trace_warm_state"]["state_carrying_misses"]),
            ("6", "5"),
        )
        self.assertEqual(
            (rows["c6_four_equal_windows"]["independent_replay_misses"],
             rows["c6_four_equal_windows"]["state_carrying_misses"]),
            ("39", "63"),
        )
        self.assertEqual(
            (rows["three_phase_dp_schedule"]["independent_replay_misses"],
             rows["three_phase_dp_schedule"]["state_carrying_misses"]),
            ("62", "62"),
        )


if __name__ == "__main__":
    unittest.main()
