#!/usr/bin/env python3
"""tests/external_validation/test_cross_validation_zero_diff.py

Regression test for the S3-FIFO fix: assert that the C++ policies match the
independent Python reference with zero difference for all seven validated
policies on every validation configuration.

The explicit `lround` reference mode is used for S3-FIFO because C++ uses
``lround(0.10 * C)`` while Python's default ``round`` is banker's rounding.
That convention difference is documented separately; it is not a miss-count
bug.
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tests" / "external_validation" / "run_cross_validation.py"
VALIDATED = {"LRU", "FIFO", "ARC", "S3-FIFO", "SIEVE", "2Q", "CAR"}
EXPECTED_COMPARISONS = 11 * 7  # 11 trace-capacity configs x 7 policies


class TestCrossValidationZeroDiff(unittest.TestCase):
    def test_all_seven_policies_zero_diff(self):
        env = dict(os.environ)
        env.setdefault("PATH_A_TMP", os.environ.get("TMPDIR", "/tmp"))
        result = subprocess.run(
            [sys.executable, str(RUNNER), "--check"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("CHECK PASSED", result.stdout)
        self.assertIn(
            f"all {EXPECTED_COMPARISONS} policy/config comparisons match",
            result.stdout,
        )

        # Parse the printed table to verify zero difference and policy coverage.
        rows = []
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) == 8 and parts[2] in VALIDATED:
                rows.append(parts)
        self.assertEqual(len(rows), EXPECTED_COMPARISONS)
        self.assertEqual({row[2] for row in rows}, VALIDATED)
        nonzero = [row for row in rows if int(row[5]) != 0]
        self.assertEqual(nonzero, [])

    def test_validated_policy_set_is_exact(self):
        # Keep this test coupled to the documented validated set; a new policy
        # must be added to the runner and this test together.
        self.assertEqual(len(VALIDATED), 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
