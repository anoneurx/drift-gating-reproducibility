#!/usr/bin/env python3
import sys
import unittest
import csv
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reproduction" / "pathA_study"))
import analyze_switch_costs as calibration
import summarize_calibrated_oracle as calibrated_summary


class SwitchCostCalibrationTest(unittest.TestCase):
    def setUp(self):
        self.config = {
            "empirical_cost_definition": "positive signed per-switch excess",
            "conservative_cost_definition": "window p90",
            "note": "empirical proxy",
            "seed": 20261201,
            "block_bootstrap_resamples": 50,
        }

    @staticmethod
    def row(trace, window, switched, delta, absolute, cost_frac="0.00"):
        return {
            "trace": trace, "family": "family-a", "source": "test",
            "cap_frac": "0.01", "C": "100", "wss": "1000",
            "window": str(window), "nwin": "10", "cost_frac": cost_frac,
            "switch_cost": str(100 * float(cost_frac)),
            "switched_windows": str(switched), "live_switches": str(switched),
            "independent_switches": str(switched),
            "extra_misses_total": str(delta),
            "extra_misses_after_switch": str(delta),
            "abs_extra_misses_after_switch": str(absolute),
        }

    def test_signed_and_positive_empirical_cost_and_window_upper_bound(self):
        rows = [
            self.row("a", 5000, 2, 20, 30),
            self.row("b", 5000, 2, -10, 10),
            self.row("c", 10000, 0, 0, 0),
            self.row("a", 5000, 0, 0, 0, cost_frac="1.00"),
        ]
        observations, model = calibration.analyze_rows(rows, self.config)
        self.assertEqual(len(observations), 3)
        self.assertEqual(observations[0]["observed_signed_misses_per_switch"], 10)
        self.assertEqual(observations[0]["observed_abs_misses_per_switch"], 15)
        self.assertEqual(observations[0]["empirical_cost_misses"], 10)
        self.assertEqual(observations[1]["observed_signed_misses_per_switch"], -5)
        self.assertEqual(observations[1]["empirical_cost_misses"], 0)
        self.assertEqual(observations[2]["empirical_cost_misses"], 0.0)
        self.assertEqual(
            observations[2]["cost_observation_status"], "no_switch_at_zero_cost"
        )
        self.assertEqual(observations[2]["switching_impossible_by_window"], 0)
        self.assertEqual(model["rows_without_observed_switches"], 1)
        self.assertEqual(model["global_positive_cost_p90_misses"], 10)
        self.assertEqual(
            len(model["family_cluster_bootstrap_95ci_positive_cost_mean_misses"]), 2
        )
        self.assertIn("log_linear_fit", model)

    def test_duplicate_zero_cost_pair_window_is_rejected(self):
        rows = [
            self.row("a", 5000, 1, 2, 2),
            self.row("a", 5000, 1, 2, 2),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate zero-cost"):
            calibration.analyze_rows(rows, self.config)

    def test_switchto_latency_is_reported_separately_from_miss_cost(self):
        summary = calibration.summarize_switchto([{
            "capacity": "64", "n_runs": "10", "n_trials_per_run": "50",
            "migration_median_us": "9.22", "min_run_migration_us": "9.01",
            "max_run_migration_us": "9.50", "end_to_end_median_us": "88.03",
            "p95_end_us": "125.93",
        }])
        self.assertEqual(summary["64"]["migration_median_us"], 9.22)
        self.assertEqual(summary["64"]["end_to_end_median_us"], 88.03)
        self.assertEqual(summary["64"]["n_runs"], 10)

    def test_calibrated_oracle_summary_uses_pair_thresholds_and_family_means(self):
        rows = [
            {
                "window": "5000", "cost_model": "empirical",
                "calibration_family": "f1", "net_gain_vs_best": "0.03",
            },
            {
                "window": "5000", "cost_model": "empirical",
                "calibration_family": "f2", "net_gain_vs_best": "0.01",
            },
            {
                "window": "5000", "cost_model": "upper_p90",
                "calibration_family": "f1", "net_gain_vs_best": "0.00",
            },
            {
                "window": "5000", "cost_model": "upper_p90",
                "calibration_family": "f2", "net_gain_vs_best": "0.005",
            },
        ]
        summary = calibrated_summary.summarize_rows(rows, self.config)
        empirical = summary["by_window"]["5000"]["empirical"]
        upper = summary["by_window"]["5000"]["upper_p90"]
        self.assertEqual(empirical["pair_gain_threshold_counts"]["0.020"], 1)
        self.assertAlmostEqual(empirical["family_macro_mean_gain"], 0.02)
        self.assertEqual(upper["pair_gain_threshold_counts"]["0.020"], 0)
        self.assertAlmostEqual(upper["family_macro_mean_gain"], 0.0025)
        table = calibrated_summary.render_table(summary)
        self.assertIn("1/2", table)
        self.assertIn("0/2", table)

    def test_calibrated_oracle_mode_reports_empirical_and_upper_cost(self):
        simulator = ROOT / "src" / "pathA_sim"
        if not simulator.exists():
            self.skipTest("build the simulator before running the calibrated-mode test")
        with tempfile.TemporaryDirectory(prefix="calibrated_oracle_test_") as tmp:
            base = Path(tmp)
            trace = base / "trace.bin"
            np.resize(np.array([0, 1, 2, 0, 3, 1, 2, 3], dtype="<u4"), 160).tofile(trace)
            prefix = base / "out"
            subprocess.run(
                [
                    str(simulator), "--mode", "calibrated", "--trace", str(trace),
                    "--label", "test", "--family", "test", "--source", "test",
                    "--cap-frac", "0.5", "--C", "2", "--np", "4", "--window", "10",
                    "--empirical-switch-cost", "1.5", "--upper-switch-cost", "10",
                    "--out-prefix", str(prefix),
                ],
                check=True, capture_output=True, text=True,
            )
            with Path(str(prefix) + "_calibrated.csv").open(newline="") as stream:
                results = list(csv.DictReader(stream))
            self.assertEqual([row["cost_model"] for row in results], ["empirical", "upper_p90"])
            self.assertEqual(float(results[0]["switch_cost"]), 1.5)
            self.assertEqual(results[0]["switching_impossible_by_window"], "0")
            self.assertEqual(results[1]["switching_impossible_by_window"], "1")


if __name__ == "__main__":
    unittest.main()
