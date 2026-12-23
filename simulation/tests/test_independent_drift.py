#!/usr/bin/env python3
"""Focused tests for the Phase 6 trace-only drift re-analysis.

The tests cover:
  * the drift metric formulas (frequency JSD, working-set turnover,
    reuse-interval histogram JSD) and their window/warmup accounting;
  * grouping being a function of trace metrics only, never of outcomes;
  * deterministic family-cluster bootstrap and contrast resampling;
  * short, empty, and degenerate traces;
  * consistency between the generated CSV and summary JSON.
"""
import csv
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reproduction" / "pathA_study"))
import analyze_independent_drift as drift  # noqa: E402

CSV_PATH = ROOT / "results" / "raw" / "independent_drift.csv"
JSON_PATH = (
    ROOT / "results" / "reproduced_statistics" / "independent_drift_summary.json"
)
CONFIG_PATH = ROOT / "configs" / "independent_drift_metrics.json"


def metric_config(window_refs=4, min_windows=2, n_bins=17,
                  warmup_max=0, warmup_fraction=0.0):
    return {
        "trace_metrics": {
            "window_refs": window_refs,
            "warmup_max_refs": warmup_max,
            "warmup_fraction": warmup_fraction,
            "min_windows": min_windows,
            "reuse_interval_jsd": {"n_bins": n_bins},
        }
    }


def grouping_config():
    return {
        "drift_grouping": {
            "primary": {
                "id": "primary",
                "metric": "frequency_jsd_mean",
                "threshold": 0.10,
                "comparison": ">=",
                "labels": {"high": "high_drift", "low": "low_drift"},
            },
            "secondary": [
                {
                    "id": "wss_turnover",
                    "metric": "wss_turnover_mean",
                    "threshold": 0.50,
                    "comparison": ">=",
                    "labels": {"high": "high_turnover", "low": "low_turnover"},
                },
                {
                    "id": "reuse_interval",
                    "metric": "reuse_interval_jsd_mean",
                    "threshold": 0.02,
                    "comparison": ">=",
                    "labels": {
                        "high": "high_reuse_shift",
                        "low": "low_reuse_shift",
                    },
                },
            ],
        }
    }


def bootstrap_config(resamples=200, seed=42):
    return {
        "bootstrap": {
            "resamples": resamples,
            "seed": seed,
            "interval": [0.025, 0.975],
        }
    }


def drift_row(trace, family, frequency, turnover=0.0, reuse=0.0, **outcomes):
    row = {
        "trace": trace,
        "family": family,
        "frequency_jsd_mean": frequency,
        "wss_turnover_mean": turnover,
        "reuse_interval_jsd_mean": reuse,
    }
    row.update(outcomes)
    return row


class JsdFormulaTest(unittest.TestCase):
    def test_identical_distributions_have_zero_jsd(self):
        p = np.array([0.2, 0.3, 0.5])
        self.assertAlmostEqual(drift._jsd(p, p.copy()), 0.0, places=12)

    def test_disjoint_distributions_have_ln2_jsd(self):
        p = np.array([1.0, 0.0])
        q = np.array([0.0, 1.0])
        self.assertAlmostEqual(drift._jsd(p, q), math.log(2.0), places=12)

    def test_jsd_is_zero_safe_with_empty_support_entries(self):
        p = np.array([0.0, 0.0, 1.0])
        q = np.array([0.5, 0.5, 0.0])
        value = drift._jsd(p, q)
        self.assertTrue(math.isfinite(value))
        self.assertGreaterEqual(value, 0.0)

    def test_sparse_jsd_matches_dense_jsd(self):
        rng = np.random.default_rng(7)
        u1 = np.array([1, 3, 5, 7])
        u2 = np.array([2, 3, 5, 9])
        p1 = rng.random(u1.size)
        p1 /= p1.sum()
        p2 = rng.random(u2.size)
        p2 /= p2.sum()
        union = np.union1d(u1, u2)
        dense_p = np.zeros(union.size)
        dense_q = np.zeros(union.size)
        dense_p[np.searchsorted(union, u1)] = p1
        dense_q[np.searchsorted(union, u2)] = p2
        self.assertAlmostEqual(
            drift._jsd_sparse(u1, p1, u2, p2),
            drift._jsd(dense_p, dense_q),
            places=12,
        )

    def test_jsd_rejects_mismatched_supports(self):
        with self.assertRaises(ValueError):
            drift._jsd(np.array([0.5, 0.5]), np.array([1.0]))


class DriftMetricCalculationTest(unittest.TestCase):
    def test_constant_trace_has_zero_drift(self):
        config = metric_config()
        refs = np.ones(12, dtype="<u4")
        result = drift.trace_metrics(refs, config)
        self.assertEqual(result["nwin"], 3)
        self.assertEqual(result["metric_status"], "ok")
        self.assertAlmostEqual(result["frequency_jsd_mean"], 0.0, places=12)
        self.assertAlmostEqual(result["wss_turnover_mean"], 0.0, places=12)
        self.assertAlmostEqual(result["reuse_interval_jsd_mean"], 0.0, places=12)
        self.assertAlmostEqual(result["frequency_jsd_max"], 0.0, places=12)

    def test_disjoint_windows_have_max_frequency_jsd_and_full_turnover(self):
        config = metric_config()
        refs = np.array(
            [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3], dtype="<u4"
        )
        result = drift.trace_metrics(refs, config)
        self.assertAlmostEqual(
            result["frequency_jsd_mean"], math.log(2.0), places=12
        )
        self.assertAlmostEqual(
            result["frequency_jsd_max"], math.log(2.0), places=12
        )
        self.assertAlmostEqual(result["wss_turnover_mean"], 1.0, places=12)
        # Every window uses a single page, so the reuse-interval histogram is
        # identical from window to window.
        self.assertAlmostEqual(result["reuse_interval_jsd_mean"], 0.0, places=12)

    def test_reuse_interval_bin_rule(self):
        histogram = drift._reuse_interval_histogram(
            np.array([5, 5, 5, 5, 5], dtype="<u4"), 17
        )
        self.assertAlmostEqual(histogram[0], 0.2, places=12)
        self.assertAlmostEqual(histogram[1], 0.8, places=12)
        self.assertAlmostEqual(float(histogram.sum()), 1.0, places=12)
        distinct = drift._reuse_interval_histogram(
            np.array([1, 2, 3, 4], dtype="<u4"), 17
        )
        self.assertAlmostEqual(distinct[0], 1.0, places=12)

    def test_reuse_interval_bins_follow_power_of_two_rule(self):
        # Distances 0 and 3 map to bins 0 and 2.
        histogram = drift._reuse_interval_histogram(
            np.array([1, 2, 3, 1, 2, 3], dtype="<u4"), 17
        )
        self.assertAlmostEqual(histogram[0], 0.5, places=12)
        self.assertAlmostEqual(histogram[2], 0.5, places=12)
        # Distances 0 and 4 map to bins 0 and 3.
        histogram = drift._reuse_interval_histogram(
            np.array([1, 2, 3, 4, 1, 2, 3, 4], dtype="<u4"), 17
        )
        self.assertAlmostEqual(histogram[0], 0.5, places=12)
        self.assertAlmostEqual(histogram[3], 0.5, places=12)

    def test_turnover_formula(self):
        self.assertAlmostEqual(
            drift._turnover(np.array([1, 2, 3]), np.array([3, 4, 5])),
            2.0 / 3.0,
            places=12,
        )
        self.assertAlmostEqual(
            drift._turnover(np.array([1, 2]), np.array([1, 2])), 0.0
        )
        # The frozen rule defines empty next-window turnover as 0.0.
        self.assertAlmostEqual(
            drift._turnover(np.array([1, 2]), np.array([], dtype=int)), 0.0
        )

    def test_window_and_warmup_accounting(self):
        config = metric_config(
            window_refs=4, warmup_max=100, warmup_fraction=0.25
        )
        refs = np.arange(20, dtype="<u4")
        result = drift.trace_metrics(refs, config)
        self.assertEqual(result["warmup_refs"], 5)
        self.assertEqual(result["nwin"], 3)
        self.assertEqual(result["n_adjacent"], 2)

    def test_trailing_references_are_discarded_not_padded(self):
        config = metric_config(
            window_refs=4, warmup_max=100, warmup_fraction=0.25
        )
        base = np.array(
            [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
            dtype="<u4",
        )
        padded = np.concatenate([base, np.array([999], dtype="<u4")])
        first = drift.trace_metrics(base, config)
        second = drift.trace_metrics(padded, config)
        self.assertEqual(first["nwin"], second["nwin"])
        for field in (
            "frequency_jsd_mean",
            "frequency_jsd_max",
            "wss_turnover_mean",
            "wss_turnover_max",
            "reuse_interval_jsd_mean",
            "reuse_interval_jsd_max",
        ):
            self.assertAlmostEqual(first[field], second[field], places=12)

    def test_empirical_cdf(self):
        self.assertEqual(
            drift._empirical_cdf(np.array([1.0, 1.0, 2.0])),
            [[1.0, 2, 3], [2.0, 3, 3]],
        )
        self.assertEqual(drift._empirical_cdf([]), [])


class GroupingIndependenceTest(unittest.TestCase):
    def test_groups_depend_only_on_trace_metrics_not_outcomes(self):
        config = grouping_config()
        rows = [
            drift_row(
                "high_drift_low_gain", "f1", frequency=0.5,
                switching_headroom=-1.0, total_headroom=-1.0,
                per_pair_best_static_miss_ratio=0.9,
            ),
            drift_row(
                "low_drift_high_gain", "f2", frequency=0.01,
                switching_headroom=999.0, total_headroom=999.0,
                per_pair_best_static_miss_ratio=0.1,
            ),
        ]
        drift.assign_groups(rows, config)
        labels = {row["trace"]: row["group_primary"] for row in rows}
        self.assertEqual(labels["high_drift_low_gain"], "high_drift")
        self.assertEqual(labels["low_drift_high_gain"], "low_drift")

        # Rewriting every outcome field must not move a trace between groups.
        before = [dict(row) for row in rows]
        for row in rows:
            row["switching_headroom"] = -row["switching_headroom"]
            row["total_headroom"] = 12345.0
            row["per_pair_best_static_miss_ratio"] = 0.0
            row["oracle_objective_ratio"] = 0.0
        drift.assign_groups(rows, config)
        for old, new in zip(before, rows):
            self.assertEqual(old["group_primary"], new["group_primary"])
            self.assertEqual(old["group_wss_turnover"], new["group_wss_turnover"])
            self.assertEqual(old["group_reuse_interval"], new["group_reuse_interval"])

    def test_threshold_ties_are_assigned_to_high_group(self):
        config = grouping_config()
        rows = [drift_row("edge", "f", frequency=0.10)]
        drift.assign_groups(rows, config)
        self.assertEqual(rows[0]["group_primary"], "high_drift")

    def test_missing_metric_is_undefined(self):
        config = grouping_config()
        rows = [
            drift_row("missing", "f", frequency=None, turnover=None, reuse=None)
        ]
        drift.assign_groups(rows, config)
        self.assertEqual(rows[0]["group_primary"], "undefined")
        self.assertEqual(rows[0]["group_wss_turnover"], "undefined")
        self.assertEqual(rows[0]["group_reuse_interval"], "undefined")

    def test_grouping_specs_require_high_low_labels(self):
        config = grouping_config()
        config["drift_grouping"]["primary"]["labels"] = {
            "up": "high_drift", "down": "low_drift"
        }
        with self.assertRaises(ValueError):
            drift.grouping_specs(config)


class DegenerateTraceTest(unittest.TestCase):
    def test_short_trace_is_insufficient_and_not_imputed(self):
        config = metric_config(window_refs=4, min_windows=2)
        result = drift.trace_metrics(np.array([1, 2, 3, 4], dtype="<u4"), config)
        self.assertEqual(result["nwin"], 1)
        self.assertEqual(result["metric_status"], "insufficient_windows")
        for field in (
            "frequency_jsd_mean",
            "wss_turnover_mean",
            "reuse_interval_jsd_mean",
        ):
            self.assertIsNone(result[field])

    def test_empty_trace_raises(self):
        with self.assertRaises(ValueError):
            drift.trace_metrics(np.array([], dtype="<u4"), metric_config())

    def test_non_positive_window_raises(self):
        with self.assertRaises(ValueError):
            drift.trace_metrics(
                np.arange(12, dtype="<u4"), metric_config(window_refs=0)
            )

    def test_reuse_histogram_rejects_too_few_bins(self):
        with self.assertRaises(ValueError):
            drift._reuse_interval_histogram(np.array([1, 2], dtype="<u4"), 1)

    def test_empty_window_histograms_raise(self):
        with self.assertRaises(ValueError):
            drift._frequency_histogram(np.array([], dtype="<u4"))
        with self.assertRaises(ValueError):
            drift._reuse_interval_histogram(np.array([], dtype="<u4"), 17)


class BootstrapDeterminismTest(unittest.TestCase):
    def test_stable_seed_is_deterministic_and_part_sensitive(self):
        first = drift._stable_seed(42, "all21", "primary", "high_drift")
        second = drift._stable_seed(42, "all21", "primary", "high_drift")
        other = drift._stable_seed(42, "all21", "primary", "low_drift")
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)

    def test_family_cluster_ci_is_deterministic(self):
        config = bootstrap_config()
        rows = (
            [drift_row(f"t{i}", "a", 0.0, switching_headroom=0.01)
             for i in range(3)]
            + [drift_row(f"u{i}", "b", 0.0, switching_headroom=0.02)
               for i in range(2)]
            + [drift_row("v0", "c", 0.0, switching_headroom=0.03)]
        )
        first = drift._family_cluster_ci(
            rows, "switching_headroom", config, ("all21", "primary", "all")
        )
        second = drift._family_cluster_ci(
            rows, "switching_headroom", config, ("all21", "primary", "all")
        )
        self.assertEqual(first, second)

    def test_family_cluster_ci_is_pair_weighted(self):
        config = bootstrap_config(resamples=50)
        rows = (
            [drift_row(f"t{i}", "a", 0.0, switching_headroom=0.01)
             for i in range(4)]
            + [drift_row("u0", "b", 0.0, switching_headroom=0.09)]
        )
        summary = drift._metric_summary(
            rows, "switching_headroom", config, ("all21", "primary", "all")
        )
        self.assertAlmostEqual(
            summary["mean"], (4 * 0.01 + 0.09) / 5.0, places=12
        )
        # Family-macro mean gives each family equal weight instead.
        self.assertAlmostEqual(summary["family_macro_mean"], 0.05, places=12)

    def test_single_family_ci_collapses_to_point(self):
        config = bootstrap_config()
        rows = [
            drift_row("t0", "a", 0.0, switching_headroom=0.01),
            drift_row("t1", "a", 0.0, switching_headroom=0.03),
        ]
        ci = drift._family_cluster_ci(
            rows, "switching_headroom", config, ("all21", "primary", "all")
        )
        self.assertEqual(ci, [0.02, 0.02])

    def test_contrast_bootstrap_is_deterministic(self):
        config = grouping_config()
        config.update(bootstrap_config())
        config["headroom"] = {
            "primary_pool": "all21", "sensitivity_pools": []
        }
        config["noise_correction"] = {"applies_to_pool": "all21"}
        fields = {
            "selection_headroom": 0.30,
            "switching_headroom": 0.02,
            "total_headroom": 0.32,
            "relative_gain": 0.04,
            "corrected_switching_iid": 0.01,
            "corrected_total_iid": 0.31,
            "corrected_relative_gain_iid": 0.02,
        }
        rows = []
        for index in range(3):
            rows.append(drift_row(
                f"h{index}", f"hf{index}", 0.2, group_primary="high_drift",
                pool="all21", **fields,
            ))
            rows.append(drift_row(
                f"l{index}", f"lf{index}", 0.01, group_primary="low_drift",
                pool="all21", **{k: v / 2.0 for k, v in fields.items()},
            ))
        first = drift.build_contrasts(rows, {}, config)
        second = drift.build_contrasts(rows, {}, config)
        self.assertEqual(first, second)
        self.assertAlmostEqual(
            first["switching_headroom"]["high_minus_low"], 0.01, places=12
        )

    def test_resampled_cluster_mean_shares_family_multiplicity(self):
        sampled_families = ["high_only", "low_only", "shared", "shared"]
        high_clusters = {
            "shared": [0.01, 0.03],
            "high_only": [0.05],
        }
        low_clusters = {
            "shared": [0.02],
            "low_only": [0.04, 0.06],
        }
        self.assertAlmostEqual(
            drift._resampled_cluster_mean(high_clusters, sampled_families),
            (0.01 + 0.03 + 0.01 + 0.03 + 0.05) / 5,
        )
        self.assertAlmostEqual(
            drift._resampled_cluster_mean(low_clusters, sampled_families),
            (0.02 + 0.02 + 0.04 + 0.06) / 4,
        )
        self.assertIsNone(
            drift._resampled_cluster_mean(
                high_clusters, ["low_only", "low_only"]
            )
        )

    def test_contrast_bootstrap_pairs_shared_family_and_is_deterministic(self):
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        rows = [
            drift_row("shared-high-1", "shared", 0.2,
                      group_primary="high_drift", pool="all21",
                      switching_headroom=0.01),
            drift_row("shared-high-2", "shared", 0.2,
                      group_primary="high_drift", pool="all21",
                      switching_headroom=0.03),
            drift_row("shared-low", "shared", 0.01,
                      group_primary="low_drift", pool="all21",
                      switching_headroom=0.02),
            drift_row("high-only", "high-only", 0.2,
                      group_primary="high_drift", pool="all21",
                      switching_headroom=0.05),
            drift_row("low-only-1", "low-only", 0.01,
                      group_primary="low_drift", pool="all21",
                      switching_headroom=0.04),
            drift_row("low-only-2", "low-only", 0.01,
                      group_primary="low_drift", pool="all21",
                      switching_headroom=0.06),
        ]
        first = drift.build_contrasts(rows, {}, config)["switching_headroom"]
        second = drift.build_contrasts(rows, {}, config)["switching_headroom"]
        self.assertEqual(first, second)

        high_clusters = {
            "shared": [0.01, 0.03],
            "high-only": [0.05],
        }
        low_clusters = {
            "shared": [0.02],
            "low-only": [0.04, 0.06],
        }
        families = sorted(set(high_clusters) | set(low_clusters))
        seed = drift._stable_seed(
            config["bootstrap"]["seed"], "all21", "contrast",
            "switching_headroom",
        )
        paired_rng = np.random.default_rng(seed)
        paired_boot = []
        for _ in range(config["bootstrap"]["resamples"]):
            while True:
                sampled = [
                    families[index]
                    for index in paired_rng.integers(
                        0, len(families), size=len(families)
                    )
                ]
                high_mean = drift._resampled_cluster_mean(high_clusters, sampled)
                low_mean = drift._resampled_cluster_mean(low_clusters, sampled)
                if high_mean is not None and low_mean is not None:
                    paired_boot.append(high_mean - low_mean)
                    break

        independent_rng = np.random.default_rng(seed)
        independent_boot = []
        high_families = sorted(high_clusters)
        low_families = sorted(low_clusters)
        for _ in range(config["bootstrap"]["resamples"]):
            high_draws = [
                high_families[index]
                for index in independent_rng.integers(
                    0, len(high_families), size=len(high_families)
                )
            ]
            low_draws = [
                low_families[index]
                for index in independent_rng.integers(
                    0, len(low_families), size=len(low_families)
                )
            ]
            independent_boot.append(
                drift._resampled_cluster_mean(high_clusters, high_draws)
                - drift._resampled_cluster_mean(low_clusters, low_draws)
            )

        expected_ci = np.quantile(
            paired_boot, config["bootstrap"]["interval"]
        ).tolist()
        independent_ci = np.quantile(
            independent_boot, config["bootstrap"]["interval"]
        ).tolist()
        self.assertEqual(first["ci95"], expected_ci)
        self.assertNotEqual(first["ci95"], independent_ci)
        self.assertAlmostEqual(
            first["high_minus_low"],
            np.mean([0.01, 0.03, 0.05]) - np.mean([0.02, 0.04, 0.06]),
            places=12,
        )

    def test_spearman_is_rank_based(self):
        x = np.array([1.0, 2.0, 3.0])
        y = np.array([10.0, 20.0, 30.0])
        self.assertAlmostEqual(drift._spearman(x, y), 1.0, places=12)
        self.assertAlmostEqual(drift._spearman(x, -y), -1.0, places=12)


@unittest.skipUnless(
    CSV_PATH.is_file() and JSON_PATH.is_file() and CONFIG_PATH.is_file(),
    "generated Phase 6 outputs are not present",
)
class CsvSummaryConsistencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with CSV_PATH.open(newline="", encoding="utf-8") as stream:
            cls.csv_rows = list(csv.DictReader(stream))
        cls.summary = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        cls.config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    def pair_rows(self, pool):
        return [
            row for row in self.csv_rows
            if row["record_type"] == "pair" and row["pool"] == pool
        ]

    def test_csv_hash_matches_summary(self):
        digest = hashlib.sha256(CSV_PATH.read_bytes()).hexdigest()
        self.assertEqual(self.summary["checks"]["csv_sha256"], digest)

    def test_config_hash_matches_summary(self):
        digest = hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()
        self.assertEqual(self.summary["config"]["sha256"], digest)

    def test_record_counts_match_summary_checks(self):
        trace_rows = [
            row for row in self.csv_rows if row["record_type"] == "trace_drift"
        ]
        control_rows = [
            row for row in self.csv_rows
            if row["record_type"] == "control_replicate"
        ]
        pairs = self.pair_rows("all21")
        self.assertEqual(len(trace_rows), self.summary["checks"]["trace_count"])
        self.assertEqual(
            len(control_rows), self.summary["checks"]["control_replicate_rows"]
        )
        self.assertEqual(len(pairs), self.summary["checks"]["pair_count"])
        self.assertEqual(
            len({row["family"] for row in trace_rows}),
            self.summary["checks"]["family_count"],
        )

    def test_group_means_match_csv(self):
        primary = self.summary["headroom"]["groups"]["all21"]["primary"]
        for group, csv_group in (
            ("all", None),
            ("high_drift", "high_drift"),
            ("low_drift", "low_drift"),
        ):
            rows = self.pair_rows("all21")
            if csv_group is not None:
                rows = [row for row in rows if row["group_primary"] == csv_group]
            for field in ("switching_headroom", "corrected_switching_iid"):
                expected = float(
                    np.mean([float(row[field]) for row in rows])
                )
                stored = primary[group]["metrics"][field]["mean"]
                self.assertAlmostEqual(
                    expected, stored,
                    delta=self.config["validation"]["csv_json_mean_tolerance"],
                )
            self.assertEqual(primary[group]["n_pairs"], len(rows))

    def test_threshold_counts_match_csv(self):
        threshold = float(self.config["reporting"]["primary_threshold"])
        key = f"{threshold:.3f}"
        column = f"switch_gain_ge_{drift._threshold_suffix(threshold)}"
        primary = self.summary["headroom"]["groups"]["all21"]["primary"]
        for group in ("high_drift", "low_drift"):
            rows = [
                row for row in self.pair_rows("all21")
                if row["group_primary"] == group
            ]
            expected = sum(int(row[column]) for row in rows)
            stored = primary[group]["threshold_counts"][key][
                "switching_headroom"
            ]
            self.assertEqual(expected, stored)
            corrected_column = (
                f"corrected_iid_gain_ge_{drift._threshold_suffix(threshold)}"
            )
            corrected = sum(int(row[corrected_column]) for row in rows)
            self.assertEqual(
                corrected,
                primary[group]["threshold_counts"][key][
                    "corrected_switching_iid"
                ],
            )

    def test_cdf_rows_match_json_and_corrected_series_non_empty(self):
        grouped = {}
        for row in self.csv_rows:
            if row["record_type"] != "cdf_point":
                continue
            key = (
                row["pool"], row["grouping"], row["group_label"],
                row["cdf_series"],
            )
            grouped.setdefault(key, []).append([
                float(row["cdf_value"]),
                int(row["cdf_cumulative_count"]),
                int(row["cdf_n"]),
            ])
        for (pool, grouping, group, series), points in grouped.items():
            stored = self.summary["cdf"][pool][grouping][group][series]
            self.assertEqual(len(points), len(stored),
                             msg=f"CDF length mismatch for {pool}/{grouping}/{group}/{series}")
            for csv_point, json_point in zip(points, stored):
                self.assertAlmostEqual(
                    csv_point[0], json_point[0], places=9,
                    msg=f"CDF value mismatch for {pool}/{grouping}/{group}/{series}",
                )
                self.assertEqual(csv_point[1], json_point[1])
                self.assertEqual(csv_point[2], json_point[2])
        primary_all = self.summary["cdf"]["all21"]["primary"]["all"]
        for series in self.config["reporting"]["cdf_series"]:
            self.assertTrue(
                primary_all[series],
                msg=f"corrected/expected CDF series {series} is empty",
            )

    def test_corrected_cdf_matches_direct_recomputation(self):
        rows = self.pair_rows("all21")
        threshold = float(self.config["reporting"]["primary_threshold"])
        field_map = {
            "switching_headroom_corrected_iid": (
                "corrected_switching_iid",
                "corrected_iid_gain_ge_%s"
                % drift._threshold_suffix(threshold),
            ),
            "relative_gain_corrected_iid": (
                "corrected_relative_gain_iid", None
            ),
        }
        for label, (field, flag_column) in field_map.items():
            csv_values = [float(row[field]) for row in rows]
            points = self.summary["cdf"]["all21"]["primary"]["all"][label]
            self.assertTrue(points, msg=f"{label} CDF is empty")
            values = [point[0] for point in points]
            self.assertEqual(values, sorted(set(values)))
            self.assertEqual(points[-1][1], len(rows))
            self.assertEqual(points[-1][2], len(rows))
            # Every .12g-rounded CSV value must sit next to the full-precision
            # value retained in the JSON CDF.
            for value in set(csv_values):
                index = int(np.searchsorted(values, value))
                candidates = values[max(0, index - 1):index + 1]
                self.assertLess(
                    min(abs(value - candidate) for candidate in candidates),
                    1e-9,
                    msg=f"CSV value {value} has no matching CDF point in {label}",
                )
            if flag_column is not None:
                # The CDF tail at the threshold must equal the per-pair flags.
                tail = 0
                previous = 0
                for value, cumulative, _ in points:
                    if value >= threshold - 1e-12:
                        tail += cumulative - previous
                    previous = cumulative
                flagged = sum(int(row[flag_column]) for row in rows)
                self.assertEqual(tail, flagged)


if __name__ == "__main__":
    unittest.main()
