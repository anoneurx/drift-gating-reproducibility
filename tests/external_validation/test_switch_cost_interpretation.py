#!/usr/bin/env python3
"""tests/external_validation/test_switch_cost_interpretation.py

Task 4 audit: verify that the calibrated "transition cost" is exactly the
positive part of signed post-switch divergence on the zero-cost schedule, that
no-switch pairs are assumptions rather than measurements, that the p90 scenario
is not an upper bound, and that the calibrated oracle reuses each pair's own
calibration observation (in-sample, not an independent test).

These tests do not assert that switching is good or bad. They pin down what
the estimator measures so the report can state its causal limits precisely.
"""
import csv
import json
import statistics
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAL_CSV = ROOT / "results" / "raw" / "switch_cost_calibration.csv"
CAL_ORACLE = ROOT / "results" / "raw" / "calibrated_oracle.csv"
MODEL = ROOT / "results" / "reproduced_statistics" / "switch_cost_model.json"
CONFIG = ROOT / "configs" / "switch_cost_calibration.json"


class TestSwitchCostInterpretation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with CAL_CSV.open(newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        with CAL_ORACLE.open(newline="") as stream:
            cls.oracle = list(csv.DictReader(stream))
        cls.model = json.loads(MODEL.read_text())
        cls.config = json.loads(CONFIG.read_text())
        cls.by_pair = {
            (r["trace"], r["cap_frac"], r["window"]): r for r in cls.rows
        }

    def test_config_describes_observational_proxy(self):
        text = (self.config["empirical_cost_definition"] + " "
                + self.config["note"]).lower()
        self.assertIn("positive part", text)
        self.assertIn("not isolated causal cost", text)
        self.assertIn("proxy", text)
        self.assertEqual(self.config["input_control_cost_fraction"], 0.0)

    def test_empirical_cost_is_positive_part_of_signed_mean(self):
        statuses = Counter()
        for row in self.rows:
            signed = row["observed_signed_misses_per_switch"]
            empirical = float(row["empirical_cost_misses"])
            if signed == "":
                self.assertEqual(empirical, 0.0)
                self.assertEqual(row["cost_observation_status"],
                                 "no_switch_at_zero_cost")
                statuses["no_switch_at_zero_cost"] += 1
                continue
            expected = max(0.0, float(signed))
            self.assertAlmostEqual(empirical, expected, places=9)
            if expected == 0.0:
                self.assertEqual(row["cost_observation_status"],
                                 "nonpositive_observed_divergence")
                statuses["nonpositive_observed_divergence"] += 1
            else:
                self.assertEqual(row["cost_observation_status"],
                                 "measured_positive_divergence")
                statuses["measured_positive_divergence"] += 1
        self.assertEqual(statuses, {
            "no_switch_at_zero_cost": 455,
            "nonpositive_observed_divergence": 16,
            "measured_positive_divergence": 849,
        })

    def test_negative_window_differences_cancel_before_positive_part(self):
        # abs_extra is a sum of per-window absolute differences; signed extra is
        # the net sum.  Rows with abs > signed prove negative windows exist and
        # are netted before the positive part is taken.
        cancellation = [
            row for row in self.rows
            if row["observed_signed_misses_per_switch"] != ""
            and float(row["abs_extra_misses_after_switch"])
            > float(row["extra_misses_after_switch"]) + 1e-9
        ]
        self.assertGreater(len(cancellation), 0)
        negative = [
            float(row["observed_signed_misses_per_switch"])
            for row in self.rows
            if row["observed_signed_misses_per_switch"] != ""
            and float(row["observed_signed_misses_per_switch"]) < 0
        ]
        self.assertGreater(len(negative), 0)
        self.assertLess(min(negative), -4000.0)

    def test_p90_is_not_an_upper_bound(self):
        above = 0
        positive = 0
        for row in self.rows:
            cost = float(row["empirical_cost_misses"])
            if cost <= 0:
                continue
            positive += 1
            if cost > float(row["window_p90_cost_misses"]):
                above += 1
        self.assertEqual(positive, 849)
        self.assertGreater(above, 0)
        self.assertGreater(max(
            float(r["empirical_cost_misses"]) for r in self.rows
            if float(r["empirical_cost_misses"]) > 0
        ), self.model["global_positive_cost_p90_misses"])

    def test_calibrated_oracle_reuses_same_pair_observation(self):
        # Each empirical cost is calibrated on the same trace-capacity-window
        # that it is then evaluated on.  This is an in-sample descriptive
        # exercise, not an out-of-sample validation of the cost.
        checked = 0
        for row in self.oracle:
            key = (row["trace"], row["cap_frac"], row["window"])
            source = self.by_pair[key]
            if row["cost_model"] == "empirical":
                self.assertAlmostEqual(
                    float(row["calibration_empirical_cost"]),
                    float(source["empirical_cost_misses"]), places=9,
                )
                self.assertEqual(row["calibration_observation_status"],
                                 source["cost_observation_status"])
            else:
                self.assertAlmostEqual(
                    float(row["calibration_window_p90_cost"]),
                    float(source["window_p90_cost_misses"]), places=9,
                )
            checked += 1
        self.assertEqual(checked, 2640)
        self.assertEqual(len({(r["trace"], r["cap_frac"], r["window"])
                              for r in self.oracle}), 1320)

    def test_no_switch_zero_is_assumption_not_measurement(self):
        no_switch = [r for r in self.rows
                     if r["cost_observation_status"] == "no_switch_at_zero_cost"]
        self.assertEqual(len(no_switch), 455)
        for row in no_switch:
            self.assertEqual(row["observed_signed_misses_per_switch"], "")
            self.assertEqual(float(row["empirical_cost_misses"]), 0.0)
        self.assertEqual(self.model["rows_without_observed_switches"], 455)
        self.assertEqual(self.model["rows_zero_cost"], 1320)
        self.assertEqual(self.model["rows_with_observed_switches"], 865)

    def test_family_macro_mean_conditions_on_positive_families(self):
        positive_by_family = defaultdict(list)
        all_families = set()
        for row in self.rows:
            all_families.add(row["family"])
            if float(row["empirical_cost_misses"]) > 0:
                positive_by_family[row["family"]].append(
                    float(row["empirical_cost_misses"]))
        self.assertEqual(len(all_families), 30)
        self.assertEqual(len(positive_by_family), 26)
        means = [statistics.mean(v) for v in positive_by_family.values()]
        self.assertAlmostEqual(
            statistics.mean(means),
            self.model["family_macro_mean_positive_cost_misses"], places=9,
        )
        self.assertEqual(self.model["family_count_positive_costs"], 26)

    def test_empirical_cost_below_window_but_full_refill_not(self):
        self.assertTrue(all(
            float(r["empirical_cost_misses"]) < int(r["window"])
            for r in self.rows
        ))
        self.assertEqual(
            self.model["switching_impossible_by_window"],
            {"5000": 0, "10000": 0, "25000": 0, "50000": 0, "100000": 0},
        )
        self.assertEqual(
            self.model["full_refill_impossible_pair_count_by_window"],
            {"5000": 33, "10000": 19, "25000": 6, "50000": 2, "100000": 0},
        )

    def test_switchto_latency_is_separate_from_miss_cost(self):
        latency = self.model["switchto_latency_us_by_capacity"]
        self.assertEqual(sorted(latency, key=int), ["64", "512", "4096", "16384"])
        for capacity, summary in latency.items():
            self.assertGreater(summary["migration_median_us"], 0)
            self.assertGreater(summary["end_to_end_median_us"],
                               summary["migration_median_us"])
        # The miss-cost model has no field converting these microseconds into
        # misses; the two measurements are reported separately.
        self.assertNotIn("migration_us_per_switch", self.model)
        self.assertNotIn("physical_cost", self.model)


if __name__ == "__main__":
    unittest.main(verbosity=2)
