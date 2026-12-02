#!/usr/bin/env python3
"""Summarize measured post-switch miss divergence for empirical-cost oracles."""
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
DEFAULT_INPUT = ROOT / "results" / "raw" / "live_oracle_calibration.csv"
DEFAULT_SWITCHTO = ROOT / "results" / "raw" / "switchto_bench.csv"
DEFAULT_OUTPUT = ROOT / "results" / "raw" / "switch_cost_calibration.csv"
DEFAULT_MODEL = ROOT / "results" / "reproduced_statistics" / "switch_cost_model.json"

OUTPUT_FIELDS = [
    "record_type", "trace", "family", "source", "cap_frac", "C", "wss",
    "window", "nwin", "independent_switches", "live_switches",
    "extra_misses_total", "extra_misses_after_switch",
    "abs_extra_misses_after_switch", "observed_signed_misses_per_switch",
    "observed_abs_misses_per_switch", "empirical_cost_misses",
    "cost_observation_status",
    "window_p90_cost_misses", "switching_impossible_by_window",
    "full_refill_switch_cost", "full_refill_switches",
    "full_refill_impossible_by_window",
]


def _number(row, field):
    try:
        return float(row[field])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric field {field!r} in row {row}") from exc


def _percentiles(values):
    values = np.asarray(values, dtype=float)
    if values.size == 0:
        return {"n": 0, "median": None, "p90": None, "max": None}
    return {
        "n": int(values.size),
        "median": float(np.median(values)),
        "p90": float(np.quantile(values, 0.90)),
        "max": float(values.max()),
    }


def analyze_rows(rows, config):
    full_refill = {}
    for row in rows:
        if abs(_number(row, "cost_frac") - 1.0) < 1e-12:
            key = (row["trace"], row["cap_frac"], row["window"])
            full_refill[key] = row
    zero_cost = [
        row for row in rows
        if abs(_number(row, "cost_frac")) < 1e-12
    ]
    keys = set()
    observations = []
    for row in zero_cost:
        key = (row["trace"], row["cap_frac"], row["window"])
        if key in keys:
            raise ValueError(f"duplicate zero-cost calibration row for {key}")
        keys.add(key)
        switched = int(_number(row, "switched_windows"))
        signed = (
            _number(row, "extra_misses_after_switch") / switched
            if switched else None
        )
        absolute = (
            _number(row, "abs_extra_misses_after_switch") / switched
            if switched else None
        )
        if signed is None:
            empirical = 0.0
            status = "no_switch_at_zero_cost"
        elif signed <= 0.0:
            empirical = 0.0
            status = "nonpositive_observed_divergence"
        else:
            empirical = signed
            status = "measured_positive_divergence"
        observations.append({
            "record_type": "pair_window",
            "trace": row["trace"],
            "family": row["family"],
            "source": row["source"],
            "cap_frac": row["cap_frac"],
            "C": row["C"],
            "wss": row["wss"],
            "window": row["window"],
            "nwin": row["nwin"],
            "independent_switches": row["independent_switches"],
            "live_switches": row["live_switches"],
            "extra_misses_total": row["extra_misses_total"],
            "extra_misses_after_switch": row["extra_misses_after_switch"],
            "abs_extra_misses_after_switch": row["abs_extra_misses_after_switch"],
            "observed_signed_misses_per_switch": signed,
            "observed_abs_misses_per_switch": absolute,
            "empirical_cost_misses": empirical,
            "cost_observation_status": status,
            "window_p90_cost_misses": "",
            "switching_impossible_by_window": "",
            "full_refill_switch_cost": (
                full_refill[key]["switch_cost"] if key in full_refill else ""
            ),
            "full_refill_switches": (
                full_refill[key]["live_switches"] if key in full_refill else ""
            ),
            "full_refill_impossible_by_window": (
                int(_number(full_refill[key], "switch_cost") >= int(row["window"]))
                if key in full_refill else ""
            ),
        })

    switched_obs = [
        row for row in observations
        if row["observed_signed_misses_per_switch"] is not None
    ]
    positive = [
        row for row in switched_obs if row["empirical_cost_misses"] > 0
    ]
    if not positive:
        raise ValueError("no positive observed post-switch miss penalties")
    all_positive_costs = [row["empirical_cost_misses"] for row in positive]
    global_p90 = float(np.quantile(all_positive_costs, 0.90))
    by_window = defaultdict(list)
    by_family = defaultdict(list)
    for row in positive:
        by_window[int(row["window"])].append(row["empirical_cost_misses"])
        by_family[row["family"]].append(row["empirical_cost_misses"])
    family_means = np.asarray([
        np.mean(values) for values in by_family.values()
    ], dtype=float)
    rng = np.random.default_rng(int(config["seed"]))
    bootstrap_index = rng.integers(
        0, len(family_means),
        size=(int(config["block_bootstrap_resamples"]), len(family_means)),
    )
    family_bootstrap = family_means[bootstrap_index].mean(axis=1)

    for row in observations:
        window_costs = by_window.get(int(row["window"]), [])
        window_p90 = (
            float(np.quantile(window_costs, 0.90))
            if window_costs else global_p90
        )
        row["window_p90_cost_misses"] = window_p90
        cost = row["empirical_cost_misses"]
        row["switching_impossible_by_window"] = (
            "" if cost is None else int(cost >= int(row["window"]))
        )

    model_rows = [
        row for row in positive if row["empirical_cost_misses"] >= 0
    ]
    x = np.asarray([
        [1.0, np.log1p(float(row["C"])), np.log1p(float(row["window"]))]
        for row in model_rows
    ], dtype=float)
    y = np.log1p([
        row["empirical_cost_misses"] for row in model_rows
    ])
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    fitted = x @ coef
    residual = y - fitted
    denom = float(np.sum((y - y.mean()) ** 2))
    r_squared = 1.0 - float(np.sum(residual ** 2)) / denom if denom > 0 else None

    model = {
        "input": str(DEFAULT_INPUT.relative_to(ROOT)),
        "cost_definition": config["empirical_cost_definition"],
        "conservative_cost_definition": config["conservative_cost_definition"],
        "interpretation_note": config["note"],
        "rows_zero_cost": len(observations),
        "rows_with_observed_switches": len(switched_obs),
        "rows_without_observed_switches": len(observations) - len(switched_obs),
        "zero_cost_assumption_for_no_switch": (
            "A zero cost is supplied to the DP only for pairs whose zero-cost "
            "schedule had no switches. With nonnegative switch costs, that "
            "zero-cost-optimal static schedule remains optimal; this is not "
            "counted as an observed miss penalty."
        ),
        "positive_penalty_observations": len(positive),
        "overall_signed_misses_per_switch": _percentiles([
            row["observed_signed_misses_per_switch"] for row in switched_obs
        ]),
        "overall_absolute_misses_per_switch": _percentiles([
            row["observed_abs_misses_per_switch"] for row in switched_obs
        ]),
        "overall_positive_misses_per_switch": _percentiles(all_positive_costs),
        "family_macro_mean_positive_cost_misses": float(family_means.mean()),
        "family_cluster_bootstrap_95ci_positive_cost_mean_misses": [
            float(np.quantile(family_bootstrap, 0.025)),
            float(np.quantile(family_bootstrap, 0.975)),
        ],
        "family_count_positive_costs": len(family_means),
        "global_positive_cost_p90_misses": global_p90,
        "by_window_positive_cost": {
            str(window): {
                **_percentiles(values),
                "p90_conservative_cost_misses": float(np.quantile(values, 0.90)),
            }
            for window, values in sorted(by_window.items())
        },
        "p90_window_fallback": (
            "global positive per-switch p90 is used when a window has no observed "
            "positive switched pair"
        ),
        "log_linear_fit": {
            "model": "log1p(cost_misses) = b0 + bC*log1p(C) + bW*log1p(window_refs)",
            "coefficients": {
                "intercept": float(coef[0]),
                "log1p_C": float(coef[1]),
                "log1p_window_refs": float(coef[2]),
            },
            "r_squared_log_scale": r_squared,
            "n_observations": len(model_rows),
        },
        "switching_impossible_by_window": {
            str(window): sum(
                int(row["switching_impossible_by_window"] or 0)
                for row in observations if int(row["window"]) == window
            )
            for window in sorted({int(row["window"]) for row in observations})
        },
        "full_refill_impossible_pairs": [
            {
                "trace": key[0], "cap_frac": key[1],
                "C": int(row["C"]), "window": int(row["window"]),
                "switch_cost": _number(row, "switch_cost"),
            }
            for key, row in sorted(full_refill.items())
            if _number(row, "switch_cost") >= int(row["window"])
        ],
        "full_refill_impossible_pair_count_by_window": {
            str(window): sum(
                1 for row in full_refill.values()
                if int(row["window"]) == window
                and _number(row, "switch_cost") >= window
            )
            for window in sorted({int(row["window"]) for row in full_refill.values()})
        },
    }
    return observations, model


def summarize_switchto(rows):
    summary = {}
    for row in rows:
        capacity = str(int(_number(row, "capacity")))
        summary[capacity] = {
            "n_runs": int(_number(row, "n_runs")),
            "trials_per_run": int(_number(row, "n_trials_per_run")),
            "migration_median_us": _number(row, "migration_median_us"),
            "migration_min_run_us": _number(row, "min_run_migration_us"),
            "migration_max_run_us": _number(row, "max_run_migration_us"),
            "end_to_end_median_us": _number(row, "end_to_end_median_us"),
            "end_to_end_p95_us": _number(row, "p95_end_us"),
        }
    return summary


def write_outputs(observations, model, output, model_path):
    output.parent.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or model_path.exists():
        raise FileExistsError("refusing to overwrite calibration outputs")
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=OUTPUT_FIELDS, lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(observations)
    model_path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--switchto-input", type=Path, default=DEFAULT_SWITCHTO)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model-output", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    with args.input.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    observations, model = analyze_rows(rows, config)
    model["input"] = str(args.input.relative_to(ROOT))
    with args.switchto_input.open(newline="", encoding="utf-8") as stream:
        model["switchto_latency_us_by_capacity"] = summarize_switchto(
            list(csv.DictReader(stream))
        )
    write_outputs(observations, model, args.output, args.model_output)
    print(f"wrote {len(observations)} pair-window rows to {args.output}")
    print(f"wrote model summary to {args.model_output}")


if __name__ == "__main__":
    main()
