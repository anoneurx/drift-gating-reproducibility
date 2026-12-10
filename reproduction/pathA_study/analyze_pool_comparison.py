#!/usr/bin/env python3
"""Aggregate matched policy-pool static and oracle results."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from headroom_bootstrap import cluster_ci  # noqa: E402

CONFIG = ROOT / "configs" / "policy_pool_comparison.json"
DEFAULT_STATIC = ROOT / "results" / "raw" / "policy_pool_static.csv"
DEFAULT_ORACLE = ROOT / "results" / "raw" / "policy_pool_oracle.csv"
DEFAULT_SUMMARY = ROOT / "results" / "reproduced_statistics" / "policy_pool_summary.json"
DEFAULT_TEX = ROOT / "drift_gating_latex_source" / "policy_pool_results.tex"


def _family_ci(rows, field, seed, resamples, seed_parts):
    by_family = defaultdict(list)
    for row in rows:
        by_family[row["family"]].append(float(row[field]))
    if not by_family:
        raise ValueError("no family clusters in aggregate")
    family_means = np.asarray(
        [np.mean(values) for values in by_family.values()]
    )
    _, low, high = cluster_ci(
        by_family,
        seed_parts,
        base_seed=seed,
        resamples=resamples,
    )
    return {
        "family_count": int(family_means.size),
        "family_macro_mean": float(family_means.mean()),
        "pair_weighted_cluster_bootstrap_95ci": [low, high],
    }


def summarize(static_rows, oracle_rows, config):
    pool_policies = config["pools"]
    expected_pools = set(pool_policies)
    if {row["pool"] for row in static_rows} != expected_pools:
        raise ValueError("static results do not contain exactly the configured pools")
    unique_pair_keys = {(row["trace"], row["cap_frac"]) for row in static_rows}
    if not unique_pair_keys:
        raise ValueError("static pool results are empty")

    global_best = {}
    for pool, policies in pool_policies.items():
        pool_rows = [row for row in static_rows if row["pool"] == pool]
        if len(pool_rows) != len(unique_pair_keys) * len(policies):
            raise ValueError(
                f"{pool}: expected {len(unique_pair_keys) * len(policies)} static rows, "
                f"got {len(pool_rows)}"
            )
        policy_means = {}
        for policy in policies:
            policy_rows = [row for row in pool_rows if row["policy"] == policy]
            policy_pair_keys = {
                (row["trace"], row["cap_frac"]) for row in policy_rows
            }
            if len(policy_rows) != len(unique_pair_keys) or policy_pair_keys != unique_pair_keys:
                raise ValueError(f"{pool}/{policy}: incomplete static-policy coverage")
            values = [float(row["miss_ratio"]) for row in policy_rows]
            policy_means[policy] = float(np.mean(values))
        global_policy = min(policy_means, key=lambda policy: (policy_means[policy], policy))
        global_best[pool] = {
            "policy": global_policy,
            "mean_miss_ratio": policy_means[global_policy],
            "mean_by_policy": policy_means,
        }

    summary = {
        "input_static": "results/raw/policy_pool_static.csv",
        "input_oracle": "results/raw/policy_pool_oracle.csv",
        "pair_count": len(unique_pair_keys),
        "window_size": int(config["window_size"]),
        "pool_definitions": pool_policies,
        "aggregation": config["aggregation"],
        "global_best_static_by_pool": global_best,
        "by_pool_and_cost": {},
    }
    grouped = defaultdict(list)
    for row in oracle_rows:
        grouped[(row["pool"], float(row["cost_frac"]))].append(row)
    expected_n = len(unique_pair_keys)
    expected_betas = {float(value) for value in config["switch_cost_fractions"]}
    if set(grouped) != {
        (pool, beta) for pool in expected_pools for beta in expected_betas
    }:
        raise ValueError("oracle results do not cover every configured pool and cost")
    for (pool, beta), rows in sorted(grouped.items()):
        if len(rows) != expected_n:
            raise ValueError(f"{pool}/beta={beta}: expected {expected_n} oracle rows, got {len(rows)}")
        pair_keys = {(row["trace"], row["cap_frac"]) for row in rows}
        if len(pair_keys) != expected_n or pair_keys != unique_pair_keys:
            raise ValueError(f"{pool}/beta={beta}: duplicate or missing trace-capacity pairs")
        static_lookup = {
            (row["trace"], row["cap_frac"], row["policy"]): float(row["miss_ratio"])
            for row in static_rows if row["pool"] == pool
        }
        pool_policy_order = pool_policies[pool]
        for row in rows:
            pair_values = [
                (static_lookup[(row["trace"], row["cap_frac"], policy)], policy)
                for policy in pool_policy_order
            ]
            expected_best_mr, expected_best_policy = min(
                pair_values, key=lambda value: (value[0], value[1])
            )
            if (
                abs(expected_best_mr - float(row["per_pair_best_static_miss_ratio"])) > 2e-8
                or expected_best_policy != row["per_pair_best_static"]
            ):
                raise ValueError(
                    f"{pool}/beta={beta}: per-pair best static does not match static rows"
                )
            if abs(
                float(row["gain_vs_per_pair_best"])
                - (
                    float(row["per_pair_best_static_miss_ratio"])
                    - float(row["oracle_objective_ratio"])
                )
            ) > 2e-8:
                raise ValueError(f"{pool}/beta={beta}: reported gain is inconsistent")
        global_policy = global_best[pool]["policy"]
        global_ratio = global_best[pool]["mean_miss_ratio"]
        for row in rows:
            # Use the global policy's miss ratio *on this pair*, not the pooled
            # mean, so that family-cluster resampling compares like with like.
            pair_global_static = static_lookup[
                (row["trace"], row["cap_frac"], global_policy)
            ]
            row["gain_vs_global_static"] = (
                pair_global_static - float(row["oracle_objective_ratio"])
            )
            row["selection_headroom"] = (
                pair_global_static
                - float(row["per_pair_best_static_miss_ratio"])
            )
            row["switching_headroom"] = float(row["gain_vs_per_pair_best"])
        if beta == 0.0:
            total_parts = ("headroom", pool, "total")
            switching_parts = ("headroom", pool, "pair_to_oracle")
        else:
            total_parts = ("pool_comparison", pool, f"{beta:.2f}", "total")
            switching_parts = (
                "pool_comparison", pool, f"{beta:.2f}", "switching"
            )
        selection_parts = ("pool_comparison", pool, f"{beta:.2f}", "selection")
        mean_total_headroom = float(
            np.mean([row["gain_vs_global_static"] for row in rows])
        )
        mean_selection_headroom = float(
            np.mean([row["selection_headroom"] for row in rows])
        )
        mean_switching_headroom = float(
            np.mean([row["switching_headroom"] for row in rows])
        )
        summary["by_pool_and_cost"][f"{pool}|{beta:.2f}"] = {
            "pool": pool,
            "beta": beta,
            "pair_count": len(rows),
            "global_best_static_policy": global_best[pool]["policy"],
            "global_best_static_mean_miss_ratio": global_ratio,
            "per_pair_best_static_mean_miss_ratio": float(
                np.mean([float(row["per_pair_best_static_miss_ratio"]) for row in rows])
            ),
            "oracle_mean_objective_ratio": float(
                np.mean([float(row["oracle_objective_ratio"]) for row in rows])
            ),
            "mean_gain_vs_global_static": mean_total_headroom,
            "mean_selection_headroom": mean_selection_headroom,
            "mean_switching_headroom": mean_switching_headroom,
            "selection_share_of_total_headroom": (
                mean_selection_headroom / mean_total_headroom
                if mean_total_headroom > 0 else None
            ),
            "switching_share_of_total_headroom": (
                mean_switching_headroom / mean_total_headroom
                if mean_total_headroom > 0 else None
            ),
            "pair_count_with_gain_at_least": {
                f"{threshold:.3f}": sum(
                    float(row["switching_headroom"]) >= threshold for row in rows
                )
                for threshold in (0.005, 0.01, 0.02)
            },
            "gain_vs_global_static_cluster_bootstrap": _family_ci(
                rows, "gain_vs_global_static", int(config["seed"]),
                int(config["bootstrap_resamples"]), total_parts,
            ),
            "selection_headroom_cluster_bootstrap": _family_ci(
                rows, "selection_headroom", int(config["seed"]),
                int(config["bootstrap_resamples"]), selection_parts,
            ),
            "switching_headroom_cluster_bootstrap": _family_ci(
                rows, "switching_headroom", int(config["seed"]),
                int(config["bootstrap_resamples"]), switching_parts,
            ),
        }
    return summary


def render_table(summary):
    lines = [
        r"\begin{tabular}{lrrrrr}",
        r"\toprule",
        r"Pool & Global static (MR) & Per-pair best & Oracle objective & "
        r"Switching gain (95\% CI) & $\beta$ \\",
        r"\midrule",
    ]
    for pool in ("controller6", "modern6", "all21"):
        for beta in (0.0, 0.02, 0.05, 0.10, 0.25, 1.0):
            item = summary["by_pool_and_cost"][f"{pool}|{beta:.2f}"]
            lines.append(
                f"{pool} & "
                f"{item['global_best_static_policy']} "
                f"({item['global_best_static_mean_miss_ratio']:.4f}) & "
                f"{item['per_pair_best_static_mean_miss_ratio']:.4f} & "
                f"{item['oracle_mean_objective_ratio']:.4f} & "
                f"{item['mean_switching_headroom']:.4f} "
                f"[{item['switching_headroom_cluster_bootstrap']['pair_weighted_cluster_bootstrap_95ci'][0]:.4f}, "
                f"{item['switching_headroom_cluster_bootstrap']['pair_weighted_cluster_bootstrap_95ci'][1]:.4f}] & "
                f"{beta:g} \\\\"
            )
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--static", type=Path, default=DEFAULT_STATIC)
    parser.add_argument("--oracle", type=Path, default=DEFAULT_ORACLE)
    parser.add_argument("--json-output", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--tex-output", type=Path, default=DEFAULT_TEX)
    parser.add_argument("--force", action="store_true", help="overwrite existing outputs")
    args = parser.parse_args()
    if (args.json_output.exists() or args.tex_output.exists()) and not args.force:
        raise FileExistsError("refusing to overwrite policy-pool summary outputs (use --force)")
    with args.static.open(newline="", encoding="utf-8") as stream:
        static_rows = list(csv.DictReader(stream))
    with args.oracle.open(newline="", encoding="utf-8") as stream:
        oracle_rows = list(csv.DictReader(stream))
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    summary = summarize(static_rows, oracle_rows, config)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.tex_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    args.tex_output.write_text(render_table(summary), encoding="utf-8")
    print(f"wrote {args.json_output}")
    print(f"wrote {args.tex_output}")


if __name__ == "__main__":
    main()
