#!/usr/bin/env python3
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reproduction" / "pathA_study"))
import run_noise_floor as noise_floor


class NoiseFloorControlsTest(unittest.TestCase):
    def test_analysis_summaries_survive_csv_serialization(self):
        config = {
            "window_sizes": [5000],
            "switch_cost_fractions": [0.0],
            "thresholds": [0.005, 0.01, 0.02],
            "bootstrap_resamples": 50,
            "seed": 20261201,
            "shuffle_block_size": 50000,
        }
        common = {
            "trace": "trace-a", "family": "family-a", "source": "test",
            "cap_frac": "0.01", "C": "10", "wss": "4", "control_wss": "4",
            "window": "5000",
            "nwin": "2", "cost_frac": "0.00", "switch_cost": "0",
            "best_static": "LRU", "best_static_miss_ratio": "0.2",
            "s3fifo_miss_ratio": "0.2", "oracle_objective_ratio": "0.19",
            "net_gain_vs_best": "0.01",
        }
        real = {**common, "control_type": "real"}
        controls = [
            {
                **common, "control_type": kind, "control_id": f"{kind}-{index}",
                "alpha": "1.1" if kind in {"iid_zipf", "support_matched_zipf"} else "",
                "net_gain_vs_best": str(0.001 * (index + 1)),
            }
            for index, kind in enumerate(
                ["iid_zipf"] * 3 + ["support_matched_zipf"] * 3
                + ["window_order_shuffle", "within_block_shuffle"]
            )
        ]
        rows = noise_floor.analyze([real], controls, config)
        summary = next(r for r in rows if r["record_type"] == "control_summary"
                       and r["control_type"] == "pooled_controls")
        corrected = next(r for r in rows if r["record_type"] == "noise_corrected_summary")
        zipf_wss = next(
            r for r in rows if r["record_type"] == "zipf_wss_summary"
            and r["control_type"] == "iid_zipf"
        )
        self.assertAlmostEqual(summary["mean_gain"], 0.0045)
        self.assertAlmostEqual(
            corrected["noise_corrected_family_macro_mean"], 0.008
        )
        self.assertNotIn(
            "iid_zipf_plus_shuffle",
            {r["correction_panel"] for r in rows
             if r["record_type"] == "noise_corrected_summary"},
        )
        self.assertEqual(zipf_wss["median_control_wss"], 4.0)
        with tempfile.TemporaryDirectory(prefix="noise_floor_csv_test_") as tmp:
            path = Path(tmp) / "summary.csv"
            noise_floor._write_output(rows, path)
            self.assertTrue(path.read_bytes().startswith(b"record_type,"))
            self.assertNotIn(b"\r\n", path.read_bytes())
            with path.open(newline="") as stream:
                written = list(csv.DictReader(stream))
            stored = next(r for r in written if r["record_type"] == "control_summary"
                          and r["control_type"] == "pooled_controls")
            corrected_stored = next(
                r for r in written if r["record_type"] == "noise_corrected_summary"
            )
            zipf_observation = next(
                r for r in written
                if r["record_type"] == "observation"
                and r["control_type"] == "iid_zipf"
            )
            self.assertEqual(float(stored["mean_gain"]), 0.0045)
            self.assertNotEqual(corrected_stored["noise_corrected_family_macro_mean"], "")
            self.assertEqual(zipf_observation["wss"], "4")
            self.assertEqual(zipf_observation["control_wss"], "4")

    def test_stationary_control_is_iid_reproducible_and_length_matched(self):
        first = noise_floor.generate_stationary_control(12000, 800, 1.3, 20261201)
        repeated = noise_floor.generate_stationary_control(12000, 800, 1.3, 20261201)
        self.assertEqual(len(first), 12000)
        self.assertLessEqual(np.unique(first).size, 800)
        self.assertTrue(np.all(first < 800))
        np.testing.assert_array_equal(first, repeated)
        ranks = np.arange(1, 801, dtype=np.float64)
        probabilities = ranks ** -1.3
        probabilities /= probabilities.sum()
        expected = np.random.default_rng(20261201).choice(
            800, size=12000, p=probabilities
        ).astype(np.uint32)
        np.testing.assert_array_equal(first, expected)

    def test_stationary_control_rejects_impossible_support(self):
        with self.assertRaises(ValueError):
            noise_floor.generate_stationary_control(99, 100, 1.3, 1)

    def test_window_shuffle_preserves_blocks_and_warmup(self):
        refs = np.arange(250000, dtype=np.uint32) % 4096
        shuffled = noise_floor.shuffle_control(refs, 50000, "window_order_shuffle", 5)
        warm = min(100000, len(refs) // 10)
        np.testing.assert_array_equal(shuffled[:warm], refs[:warm])
        original_blocks = sorted(
            refs[warm + i * 50000:warm + (i + 1) * 50000].tobytes() for i in range(4)
        )
        shuffled_blocks = sorted(
            shuffled[warm + i * 50000:warm + (i + 1) * 50000].tobytes() for i in range(4)
        )
        self.assertEqual(original_blocks, shuffled_blocks)
        self.assertFalse(np.array_equal(shuffled, refs))
        self.assertEqual(np.unique(shuffled).size, np.unique(refs).size)

    def test_within_block_shuffle_preserves_each_block_multiset(self):
        refs = np.random.default_rng(7).integers(0, 2048, size=250000, dtype=np.uint32)
        shuffled = noise_floor.shuffle_control(refs, 50000, "within_block_shuffle", 11)
        warm = min(100000, len(refs) // 10)
        np.testing.assert_array_equal(shuffled[:warm], refs[:warm])
        for start in range(warm, warm + 4 * 50000, 50000):
            np.testing.assert_array_equal(
                np.sort(shuffled[start:start + 50000]),
                np.sort(refs[start:start + 50000]),
            )
        self.assertFalse(np.array_equal(shuffled, refs))

    def test_multifinesweep_matches_single_window_results(self):
        simulator = ROOT / "src" / "pathA_sim"
        trace = ROOT / "reproduction" / "public_split" / (
            "fiu_homes-110108-112108.oracleGeneral.test.bin"
        )
        if not simulator.exists() or not trace.exists():
            self.skipTest("build simulator and obtain the FIU test trace first")
        with tempfile.TemporaryDirectory(prefix="noise_floor_test_") as tmp:
            base = Path(tmp)
            common = [
                str(simulator), "--trace", str(trace), "--label", "test",
                "--family", "test", "--source", "test", "--cap-frac", "0.01",
                "--C", "2455", "--np", "418692",
            ]
            multi_prefix = base / "multi"
            subprocess.run(
                common + [
                    "--mode", "multifinesweep", "--windows", "5000,10000,25000,50000,100000",
                    "--out-prefix", str(multi_prefix),
                ],
                check=True, capture_output=True, text=True,
            )
            with open(str(multi_prefix) + "_finesweep.csv", newline="") as stream:
                multi_rows = list(csv.DictReader(stream))
            self.assertEqual(len(multi_rows), 45)
            compare_fields = [
                "cost_frac", "switch_cost", "best_static", "best_static_miss_ratio",
                "s3fifo_miss_ratio", "oracle_miss_ratio", "oracle_switches",
                "oracle_objective_ratio", "net_gain_vs_best", "net_gain_vs_s3fifo",
            ]
            for window in (5000, 10000, 25000, 50000, 100000):
                single_prefix = base / f"single_{window}"
                subprocess.run(
                    common + [
                        "--mode", "finesweep", "--window", str(window),
                        "--out-prefix", str(single_prefix),
                    ],
                    check=True, capture_output=True, text=True,
                )
                with open(str(single_prefix) + "_finesweep.csv", newline="") as stream:
                    single_rows = list(csv.DictReader(stream))
                multi_selected = [
                    tuple(row[field] for field in compare_fields)
                    for row in multi_rows if int(row["window"]) == window
                ]
                single_selected = [
                    tuple(row[field] for field in compare_fields) for row in single_rows
                ]
                self.assertEqual(multi_selected, single_selected, f"window={window}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
