#!/usr/bin/env python3
"""tests/external_validation/test_libcachesim_validation.py

Sanity checks for the Task 2 frozen config and blocked-path runner. This does
not claim libCacheSim validation; it verifies that the repository reports the
missing oracle honestly and that the independent-reference evidence is
internally consistent.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "libcachesim_validation.json"
RUNNER = ROOT / "reproduction" / "pathA_study" / "run_libcachesim_validation.py"
REF_CSV = ROOT / "tests" / "external_validation" / "independent_reference_validation.csv"
TMP = Path(os.environ.get("PATH_A_TMP", tempfile.gettempdir()))


class TestLibCacheSimValidation(unittest.TestCase):
    def test_config_schema(self):
        cfg = json.loads(CONFIG.read_text())
        self.assertEqual(cfg["status"], "blocked")
        val = set(cfg["policies"]["validated_by_independent_python_reference"])
        unval = set(cfg["policies"]["unvalidated_externally"])
        self.assertEqual(len(val), 7)
        self.assertEqual(len(unval), 14)
        self.assertEqual(len(val | unval), 21)
        self.assertFalse(val & unval)
        self.assertLessEqual(set(cfg["recommended_headline_pool"]["policies"]), val)
        for t in cfg["traces"]:
            for c in t["capacities"]:
                self.assertLessEqual(val, set(c["expected_pathA_eval_misses"]))

    def test_runner_check_mode(self):
        r = subprocess.run([sys.executable, str(RUNNER), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("CONFIG OK", r.stdout)

    def test_blocked_path_writes_no_numbers(self):
        out = TMP / "libcachesim_validation_test.csv"
        r = subprocess.run([sys.executable, str(RUNNER), "--out", str(out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        rows = list(csv.DictReader(open(out)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "blocked")
        for k in ("trace", "C", "policy", "pathA_eval_misses",
                  "libcachesim_eval_misses", "diff"):
            self.assertEqual(rows[0][k], "")

    def test_independent_reference_residual(self):
        rows = list(csv.DictReader(open(REF_CSV)))
        self.assertEqual(len(rows), 77)  # 11 configs x 7 policies
        unexpected = []
        for r in rows:
            diff = int(r["diff"])
            key = (r["trace"], int(r["C"]), r["policy"])
            if key == ("btree_s101", 565, "S3-FIFO"):
                self.assertEqual(diff, 42)  # lround vs banker's-rounding tie-break
            elif diff != 0:
                unexpected.append((key, diff))
        self.assertEqual(unexpected, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
