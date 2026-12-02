#!/usr/bin/env python3
"""Summarize calibrated-cost oracle gains for the paper and artifact."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CONFIG = ROOT / "configs" / "switch_cost_calibration.json"
DEFAULT_INPUT = ROOT / "results" / "raw" / "calibrated_oracle.csv"
DEFAULT_JSON = ROOT / "results" / "reproduced_statistics" / "calibrated_oracle_summary.json"
DEFAULT_TEX = ROOT / "drift_gating_latex_source" / "switch_cost_calibrated_results.tex"
THRESHOLDS = (0.005, 0.01, 0.02)


def _family_bootstrap(rows, seed, resamples):
    family_gains = defaultdict(list)
    for row in rows:
        family_gains[row["calibration_family"]].append(float(row["net_gain_vs_best"]))
    means = np.asarray(
        [np.mean(gains) for gains in family_gains.values()], dtype=float
    )
    if means.size == 0:
        raise ValueError("calibrated oracle has no family rows")
    rng = np.random.default_rng(seed)
    indexes = rng.integers(0, means.size, size=(resamples, means.size))
    boot = means[indexes].mean(axis=1)
    return {
        "family_count": int(means.size),
        "family_macro_mean_gain": float(means.mean()),
        "family_cluster_bootstrap_95ci": [
            float(np.quantile(boot, 0.025)),
            float(np.quantile(boot, 0.975)),
        ],
    }


def summarize_rows(rows, config):
    grouped = defaultdict(list)
    for row in rows:
        model = row["cost_model"]
        if model not in {"empirical", "upper_p90"}:
            raise ValueError(f"unknown cost model {model!r}")
        grouped[(int(row["window"]), model)].append(row)

    if not grouped:
        raise ValueError("calibrated oracle output is empty")

    summary = {
        "input": "results/raw/calibrated_oracle.csv",
        "gain_definition": "best static miss ratio minus calibrated DP objective ratio",
        "threshold_counts_are_pair_level": True,
        "by_window": {},
    }
    for window in sorted({key[0] for key in grouped}):
        window_summary = {}
        for model in ("empirical", "upper_p90"):
            subset = grouped.get((window, model), [])
            if not subset:
                raise ValueError(f"missing {model} rows for window {window}")
            gains = np.asarray(
                [float(row["net_gain_vs_best"]) for row in subset], dtype=float
            )
            window_summary[model] = {
                "pair_count": int(gains.size),
                "pair_mean_gain": float(gains.mean()),
                "pair_median_gain": float(np.median(gains)),
                "pair_gain_threshold_counts": {
                    f"{threshold:.3f}": int(np.count_nonzero(gains >= threshold))
                    for threshold in THRESHOLDS
                },
                **_family_bootstrap(
                    subset,
                    int(config["seed"]),
                    int(config["block_bootstrap_resamples"]),
                ),
            }
        window_summary["pair_count"] = window_summary["empirical"]["pair_count"]
        if (
            window_summary["empirical"]["pair_count"]
            != window_summary["upper_p90"]["pair_count"]
        ):
            raise ValueError(f"cost-model pair counts differ for window {window}")
        summary["by_window"][str(window)] = window_summary

    for model in ("empirical", "upper_p90"):
        subset = [row for row in rows if row["cost_model"] == model]
        gains = np.asarray(
            [float(row["net_gain_vs_best"]) for row in subset], dtype=float
        )
        summary[model] = {
            "pair_count": int(gains.size),
            "pair_mean_gain": float(gains.mean()),
            "pair_median_gain": float(np.median(gains)),
            "pair_gain_threshold_counts": {
                f"{threshold:.3f}": int(np.count_nonzero(gains >= threshold))
                for threshold in THRESHOLDS
            },
            **_family_bootstrap(
                subset,
                int(config["seed"]),
                int(config["block_bootstrap_resamples"]),
            ),
        }
    return summary


def render_table(summary):
    lines = [
        r"\begin{tabular}{crrrr}",
        r"\toprule",
        r"$W$ & Empirical-cost $g$ (95\% CI) & Pairs $\geq 0.02$ & "
        r"Window-p90 $g$ (95\% CI) & Pairs $\geq 0.02$ \\",
        r"\midrule",
    ]
    for window, values in summary["by_window"].items():
        empirical = values["empirical"]
        upper = values["upper_p90"]
        emp_ci = empirical["family_cluster_bootstrap_95ci"]
        upper_ci = upper["family_cluster_bootstrap_95ci"]
        emp_count = empirical["pair_gain_threshold_counts"]["0.020"]
        upper_count = upper["pair_gain_threshold_counts"]["0.020"]
        lines.append(
            f"{int(window):,} & "
            f"{empirical['family_macro_mean_gain']:.5f} "
            f"[{emp_ci[0]:.5f}, {emp_ci[1]:.5f}] & "
            f"{emp_count}/{empirical['pair_count']} & "
            f"{upper['family_macro_mean_gain']:.5f} "
            f"[{upper_ci[0]:.5f}, {upper_ci[1]:.5f}] & "
            f"{upper_count}/{upper['pair_count']} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--json-output", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--tex-output", type=Path, default=DEFAULT_TEX)
    args = parser.parse_args()
    if args.json_output.exists() or args.tex_output.exists():
        raise FileExistsError("refusing to overwrite calibrated-oracle summaries")
    with args.input.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    summary = summarize_rows(rows, config)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.tex_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    args.tex_output.write_text(render_table(summary), encoding="utf-8")
    print(f"wrote summary data to {args.json_output}")
    print(f"wrote generated manuscript table to {args.tex_output}")


if __name__ == "__main__":
    main()
