#!/usr/bin/env python3
"""tools/hap_audit.py must reproduce the pre-specified held-out results (HC1-HC5)
of results/lcs_primary/holdout/summary.json from the per-pair outputs in results/lcs_primary/holdout/pairs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hap_audit  # noqa: E402

TOL = 1e-12


class HapAuditHoldoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = json.loads((ROOT / "results/lcs_primary/holdout/summary.json").read_text())
        with tempfile.TemporaryDirectory() as td:
            cls.res = hap_audit.main(["--pairs-dir", str(ROOT / "results/lcs_primary/holdout/pairs"),
                                      "--pool", "modern6", "--out", td])

    def assertCI(self, got, ref):
        for k in ("mean", "ci_low", "ci_high", "n_pairs", "n_clusters"):
            self.assertAlmostEqual(got[k], ref[k], delta=TOL, msg=k)

    def test_hc1_live_audit(self):
        ref = self.ref["HC1_live_vs_replay_modern6"]
        self.assertCI(self.res["P2"], ref["trace_cluster"])
        self.assertEqual(self.res["P2"]["counts"], ref["counts"])
        self.assertEqual(self.res["P2"]["pairs_abs_ge_delta"], 24)

    def test_hc2_beam_gain(self):
        ref = self.ref["HC2_beam_gain_modern6"]
        self.assertCI(self.res["P6"], ref["trace_cluster"])
        self.assertEqual(self.res["P6"]["pairs_ge_delta"], ref["pairs_ge_delta"])

    def test_hc3_controllers(self):
        ref = self.ref["HC3_controllers_modern6"]
        p5 = self.res["P5"]
        self.assertEqual(p5["n"], ref["n_primary"])
        self.assertEqual(p5["non_superior"], ref["non_superiority"])
        self.assertEqual(p5["equivalent"], ref["equivalence"])
        self.assertAlmostEqual(p5["largest_compatible_improvement"],
                               ref["largest_compatible_improvement"], delta=TOL)

    def test_hc4_decomposition(self):
        ref = self.ref["HC4_decomposition_modern6"]
        p4 = self.res["P4"]
        self.assertEqual(p4["global_best_static"], ref["global_best_static"])
        self.assertCI(p4["T_minus_S"], ref["T_minus_S"]["trace_cluster"])
        for k in ("T", "P", "S"):
            self.assertAlmostEqual(p4["shares_pct"][k], ref["shares_pct"][k], delta=1e-9)

    def test_hc5_noise_floor(self):
        ref = self.ref["HC5_p3_control"]
        p3 = self.res["P3"]
        self.assertEqual(p3["n_control_pairs"], ref["n_control_pairs"])
        self.assertEqual(p3["n_ge_delta"], ref["n_ge_delta"])
        self.assertAlmostEqual(p3["max_gain"], ref["max_gain"], delta=TOL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
