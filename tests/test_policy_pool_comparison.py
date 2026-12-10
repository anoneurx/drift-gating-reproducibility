#!/usr/bin/env python3
import csv
import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reproduction" / "pathA_study"))
import analyze_pool_comparison as pool_analysis

SIM = ROOT / "src" / "pathA_sim"
CONFIG = json.loads(
    (ROOT / "configs" / "policy_pool_comparison.json").read_text(encoding="utf-8")
)


class PolicyPoolComparisonTest(unittest.TestCase):
    def test_pool_definitions_match_the_requested_matched_sets(self):
        pools = CONFIG["pools"]
        self.assertEqual(len(pools["controller6"]), 6)
        self.assertEqual(len(pools["modern6"]), 6)
        self.assertTrue({"CAR", "SIEVE"}.issubset(pools["modern6"]))
        self.assertEqual(len(pools["all21"]), 21)
        self.assertEqual(
            set(pools["controller6"]) & set(pools["modern6"]),
            {"LRU", "2Q", "S3-FIFO", "ARC"},
        )

    def test_summary_separates_global_static_selection_and_switching_headroom(self):
        static_rows = []
        oracle_rows = []
        for pool in CONFIG["pools"]:
            for trace, family, cap_frac in (("t1", "f1", "0.01"), ("t2", "f2", "0.01")):
                policies = CONFIG["pools"][pool]
                for index, policy in enumerate(policies):
                    miss_ratio = 0.6 - 0.001 * index + (0.01 if trace == "t2" else 0)
                    static_rows.append({
                        "trace": trace, "family": family, "cap_frac": cap_frac,
                        "pool": pool, "policy": policy, "miss_ratio": str(miss_ratio),
                    })
                best_row = min(
                    (
                        row for row in static_rows
                        if row["pool"] == pool and row["trace"] == trace
                    ),
                    key=lambda row: (float(row["miss_ratio"]), row["policy"]),
                )
                best = float(best_row["miss_ratio"])
                for beta, gain in ((0.0, 0.01), (0.25, 0.002), (1.0, 0.0)):
                    oracle_rows.append({
                        "trace": trace, "family": family, "cap_frac": cap_frac,
                        "pool": pool, "cost_frac": str(beta),
                        "per_pair_best_static": best_row["policy"],
                        "per_pair_best_static_miss_ratio": str(best),
                        "oracle_objective_ratio": str(best - gain),
                        "gain_vs_per_pair_best": str(gain),
                    })
        config = dict(CONFIG)
        config["switch_cost_fractions"] = [0.0, 0.25, 1.0]
        summary = pool_analysis.summarize(static_rows, oracle_rows, config)
        self.assertEqual(summary["pair_count"], 2)
        self.assertEqual(
            summary["global_best_static_by_pool"]["controller6"]["policy"],
            "ARC",
        )
        item = summary["by_pool_and_cost"]["modern6|0.25"]
        self.assertAlmostEqual(item["mean_switching_headroom"], 0.002)
        self.assertAlmostEqual(item["mean_selection_headroom"], 0.0)
        self.assertEqual(item["pair_count"], 2)
        self.assertAlmostEqual(item["switching_share_of_total_headroom"], 1.0)
        self.assertAlmostEqual(
            item["selection_share_of_total_headroom"]
            + item["switching_share_of_total_headroom"],
            1.0,
        )
        ci = item["switching_headroom_cluster_bootstrap"][
            "pair_weighted_cluster_bootstrap_95ci"
        ]
        self.assertEqual(len(ci), 2)
        self.assertLessEqual(ci[0], ci[1])

    def test_simulator_emits_matched_static_and_dp_rows(self):
        if not SIM.exists():
            self.skipTest("build the simulator before running the pool-mode test")
        with tempfile.TemporaryDirectory(prefix="pool_oracle_test_") as tmp:
            base = Path(tmp)
            trace = base / "trace.bin"
            pages = [0, 1, 2, 0, 3, 1, 2, 3] * 20
            with trace.open("wb") as stream:
                for page in pages:
                    stream.write(struct.pack("<I", page))
            prefix = base / "result"
            subprocess.run(
                [
                    str(SIM), "--mode", "pool-oracle", "--trace", str(trace),
                    "--label", "t", "--family", "f", "--source", "test",
                    "--cap-frac", "0.50", "--C", "2", "--np", "4",
                    "--window", "10", "--out-prefix", str(prefix),
                ],
                check=True, capture_output=True, text=True, timeout=60,
            )
            with Path(f"{prefix}_pool_static.csv").open(newline="") as stream:
                static = list(csv.DictReader(stream))
            with Path(f"{prefix}_pool_oracle.csv").open(newline="") as stream:
                oracle = list(csv.DictReader(stream))
            # The simulator also emits the exploratory modern5 pool (added in 2d1ebe8),
            # which is not in the config; check the configured pools and that any extra
            # pool is modern5 = modern6 without CAR.
            extra = {row["pool"] for row in static} - set(CONFIG["pools"])
            self.assertLessEqual(extra, {"modern5"})
            if "modern5" in extra:
                self.assertEqual(
                    {row["policy"] for row in static if row["pool"] == "modern5"},
                    set(CONFIG["pools"]["modern6"]) - {"CAR"},
                )
            static = [row for row in static if row["pool"] in CONFIG["pools"]]
            oracle = [row for row in oracle if row["pool"] in CONFIG["pools"]]
            self.assertEqual(len(static), sum(len(p) for p in CONFIG["pools"].values()))
            self.assertEqual(len(oracle), 3 * len(CONFIG["switch_cost_fractions"]))
            for pool, policies in CONFIG["pools"].items():
                self.assertEqual(
                    {row["policy"] for row in static if row["pool"] == pool},
                    set(policies),
                )
            by_pool = {}
            for row in oracle:
                by_pool.setdefault(row["pool"], []).append(row)
                self.assertLessEqual(
                    float(row["oracle_objective_ratio"]),
                    float(row["per_pair_best_static_miss_ratio"]) + 1e-9,
                )
            for rows in by_pool.values():
                gains = {float(row["cost_frac"]): float(row["gain_vs_per_pair_best"]) for row in rows}
                self.assertGreaterEqual(gains[0.0], gains[0.25] - 1e-9)
                self.assertGreaterEqual(gains[0.25], gains[1.0] - 1e-9)


if __name__ == "__main__":
    unittest.main()
