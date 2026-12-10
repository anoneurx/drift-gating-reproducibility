#!/usr/bin/env python3
"""Summarize the state-aware beam-search oracle.

Reads the raw CSV written by ``run_state_aware.py`` and reports, per pool,
beam width, and normalized switch cost:

  * mean independent-replay miss ratio,
  * mean live (state-carrying) execution miss ratio of the DP schedule,
  * mean best-static miss ratio,
  * mean state-aware achievable miss/objective ratio and its gain over both
    baselines, with family-cluster percentile-bootstrap CIs.

The state-aware search carries real cache state across switches and keeps the
no-switch best static policy as a feasible fallback, so every reported value is
achievable.  A gain is therefore a lower bound on achievable gain; it is not a
universal upper bound on state-carrying misses.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CONFIG = ROOT / "configs" / "state_aware.json"
DEFAULT_INPUTS = [
    ROOT / "results" / "raw" / "state_aware.csv",
    ROOT / "results" / "raw" / "state_aware_mid.csv",
    ROOT / "results" / "raw" / "state_aware_modern6.csv",
    ROOT / "results" / "raw" / "state_aware_mid_modern6.csv",
    ROOT / "results" / "raw" / "state_aware_modern5.csv",
    ROOT / "results" / "raw" / "state_aware_mid_modern5.csv",
]
DEFAULT_JSON = ROOT / "results" / "reproduced_statistics" / "state_aware_summary.json"
DEFAULT_CSV = ROOT / "results" / "reproduced_statistics" / "state_aware_summary.csv"
DEFAULT_LATEX = ROOT / "drift_gating_latex_source" / "state_aware_results.tex"

SUMMARY_FIELDS = [
    "pool", "beam_width", "cost_frac", "n_pairs", "n_families",
    "stateaware_miss_ratio_mean", "stateaware_miss_ratio_ci95_low",
    "stateaware_miss_ratio_ci95_high",
    "best_static_miss_ratio_mean", "independent_replay_miss_ratio_mean",
    "independent_live_miss_ratio_mean",
    "gain_vs_best_static_mean", "gain_vs_best_static_ci95_low",
    "gain_vs_best_static_ci95_high",
    "gain_vs_independent_replay_mean",
    "gain_vs_independent_replay_ci95_low",
    "gain_vs_independent_replay_ci95_high",
    "gain_vs_independent_live_mean", "gain_vs_independent_live_ci95_low",
    "gain_vs_independent_live_ci95_high",
    "max_gain_vs_best_static", "max_gain_pair", "max_gain_C",
    "n_fallback", "n_better_than_best_static", "n_tied_best_static",
    "n_worse_than_best_static", "n_better_than_live", "n_tied_live",
    "n_worse_than_live", "n_gain_ge_0_02", "n_groups_clear_0_02",
    "n_groups_total", "n_c1_pairs", "n_gain_ge_0_02_excluding_c1",
    "gain_vs_best_static_excluding_c1_mean",
    "gain_vs_best_static_excluding_c1_ci95_low",
    "gain_vs_best_static_excluding_c1_ci95_high",
    "n_groups_clear_0_02_excluding_c1", "mean_switches",
    "mean_branch_simulations", "mean_cpu_ns_per_ref",
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _stable_seed(base, *parts) -> int:
    digest = hashlib.sha256(
        "|".join(map(str, (base, *parts))).encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], "little")


def _number(row, field) -> float:
    try:
        return float(row[field])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric field {field!r} in row {row}") from exc


def _family_cluster_ci(rows, field, config, seed_parts, transform=None):
    clusters = defaultdict(list)
    for row in rows:
        value = _number(row, field)
        if transform is not None:
            value = transform(row)
        clusters[row["family"]].append(value)
    families = sorted(clusters)
    if not families:
        return None
    family_arrays = [
        np.asarray(clusters[family], dtype=np.float64) for family in families
    ]
    point = float(np.mean(np.concatenate(family_arrays)))
    if len(families) == 1:
        return [point, point]
    resamples = int(config["bootstrap"]["resamples"])
    rng = np.random.default_rng(
        _stable_seed(config["bootstrap"]["seed"], *seed_parts)
    )
    draws = rng.integers(0, len(families), size=(resamples, len(families)))
    boot = np.empty(resamples, dtype=np.float64)
    for index, draw in enumerate(draws):
        boot[index] = np.mean(
            np.concatenate([family_arrays[family] for family in draw])
        )
    low, high = np.quantile(boot, config["bootstrap"]["interval"])
    return [float(low), float(high)]


def _gain_objective_vs_static(row) -> float:
    return _number(row, "best_static_miss_ratio") - _number(
        row, "stateaware_objective_ratio"
    )


def _gain_objective_vs_replay(row) -> float:
    return _number(row, "independent_miss_ratio") - _number(
        row, "stateaware_objective_ratio"
    )


def _gain_objective_vs_live(row) -> float:
    return _number(row, "independent_live_objective_ratio") - _number(
        row, "stateaware_objective_ratio"
    )


def _mean(rows, field) -> float:
    return float(np.mean([_number(row, field) for row in rows]))


def _count(rows, predicate) -> int:
    return sum(1 for row in rows if predicate(row))


def _group_clear_count(rows, gains) -> tuple[int, int]:
    groups = defaultdict(list)
    for row, gain in zip(rows, gains):
        groups[(row["family"], row["cap_frac"])].append(gain)
    cleared = sum(
        1 for values in groups.values()
        if np.mean(np.asarray(values) >= 0.02 - 1e-12) >= 2.0 / 3.0
    )
    return cleared, len(groups)


def summarize_configuration(rows, config, pool, beam, cost):
    tolerance = 1e-9
    state_ci = _family_cluster_ci(
        rows, "stateaware_miss_ratio", config, (pool, beam, cost, "stateaware")
    )
    gain_static_ci = _family_cluster_ci(
        rows, "stateaware_objective_ratio", config,
        (pool, beam, cost, "gain_static"), transform=_gain_objective_vs_static,
    )
    gain_replay_ci = _family_cluster_ci(
        rows, "stateaware_objective_ratio", config,
        (pool, beam, cost, "gain_replay"), transform=_gain_objective_vs_replay,
    )
    gain_live_ci = _family_cluster_ci(
        rows, "stateaware_objective_ratio", config,
        (pool, beam, cost, "gain_live"), transform=_gain_objective_vs_live,
    )
    gains_static = [_gain_objective_vs_static(row) for row in rows]
    groups_clear, groups_total = _group_clear_count(rows, gains_static)
    max_index = int(np.argmax(gains_static)) if gains_static else 0
    max_row = rows[max_index] if rows else None
    non_degenerate = [
        (row, gain) for row, gain in zip(rows, gains_static)
        if int(row["C"]) > 1
    ]
    non_degenerate_rows = [row for row, _ in non_degenerate]
    non_degenerate_gains = [gain for _, gain in non_degenerate]
    if non_degenerate_gains:
        nd_ci = _family_cluster_ci(
            non_degenerate_rows, "stateaware_objective_ratio", config,
            (pool, beam, cost, "gain_static_excluding_c1"),
            transform=_gain_objective_vs_static,
        )
        nd_groups_clear, _ = _group_clear_count(
            non_degenerate_rows, non_degenerate_gains
        )
    else:
        nd_ci = [None, None]
        nd_groups_clear = 0
    return {
        "pool": pool,
        "beam_width": int(beam),
        "cost_frac": float(cost),
        "n_pairs": len(rows),
        "n_families": len({row["family"] for row in rows}),
        "stateaware_miss_ratio_mean": _mean(rows, "stateaware_miss_ratio"),
        "stateaware_miss_ratio_ci95_low": state_ci[0],
        "stateaware_miss_ratio_ci95_high": state_ci[1],
        "best_static_miss_ratio_mean": _mean(rows, "best_static_miss_ratio"),
        "independent_replay_miss_ratio_mean": _mean(
            rows, "independent_miss_ratio"
        ),
        "independent_live_miss_ratio_mean": _mean(
            rows, "independent_live_miss_ratio"
        ),
        "gain_vs_best_static_mean": float(np.mean(gains_static)),
        "gain_vs_best_static_ci95_low": gain_static_ci[0],
        "gain_vs_best_static_ci95_high": gain_static_ci[1],
        "max_gain_vs_best_static": float(np.max(gains_static)),
        "max_gain_pair": (
            f"{max_row['trace']}@{max_row['cap_frac']}" if max_row else ""
        ),
        "max_gain_C": int(max_row["C"]) if max_row else 0,
        "gain_vs_independent_replay_mean": float(
            np.mean([_gain_objective_vs_replay(row) for row in rows])
        ),
        "gain_vs_independent_replay_ci95_low": gain_replay_ci[0],
        "gain_vs_independent_replay_ci95_high": gain_replay_ci[1],
        "gain_vs_independent_live_mean": float(
            np.mean([_gain_objective_vs_live(row) for row in rows])
        ),
        "gain_vs_independent_live_ci95_low": gain_live_ci[0],
        "gain_vs_independent_live_ci95_high": gain_live_ci[1],
        "n_fallback": _count(rows, lambda row: row["final_source"] != "beam"),
        "n_better_than_best_static": _count(
            rows,
            lambda row: _number(row, "stateaware_objective_ratio")
            < _number(row, "best_static_miss_ratio") - tolerance,
        ),
        "n_tied_best_static": _count(
            rows,
            lambda row: abs(
                _number(row, "stateaware_objective_ratio")
                - _number(row, "best_static_miss_ratio")
            )
            <= tolerance,
        ),
        "n_worse_than_best_static": _count(
            rows,
            lambda row: _number(row, "stateaware_objective_ratio")
            > _number(row, "best_static_miss_ratio") + tolerance,
        ),
        "n_better_than_live": _count(
            rows,
            lambda row: _number(row, "stateaware_objective_ratio")
            < _number(row, "independent_live_objective_ratio") - tolerance,
        ),
        "n_tied_live": _count(
            rows,
            lambda row: abs(
                _number(row, "stateaware_objective_ratio")
                - _number(row, "independent_live_objective_ratio")
            )
            <= tolerance,
        ),
        "n_worse_than_live": _count(
            rows,
            lambda row: _number(row, "stateaware_objective_ratio")
            > _number(row, "independent_live_objective_ratio") + tolerance,
        ),
        "n_gain_ge_0_02": _count(rows, lambda row: _gain_objective_vs_static(row) >= 0.02),
        "n_groups_clear_0_02": groups_clear,
        "n_groups_total": groups_total,
        "n_c1_pairs": len(rows) - len(non_degenerate_rows),
        "n_gain_ge_0_02_excluding_c1": sum(
            1 for gain in non_degenerate_gains if gain >= 0.02 - 1e-12
        ),
        "gain_vs_best_static_excluding_c1_mean": (
            float(np.mean(non_degenerate_gains)) if non_degenerate_gains else None
        ),
        "gain_vs_best_static_excluding_c1_ci95_low": nd_ci[0],
        "gain_vs_best_static_excluding_c1_ci95_high": nd_ci[1],
        "n_groups_clear_0_02_excluding_c1": nd_groups_clear,
        "mean_switches": _mean(rows, "stateaware_switches"),
        "mean_branch_simulations": _mean(rows, "branch_simulations"),
        "mean_cpu_ns_per_ref": _mean(rows, "cpu_ns_per_ref"),
    }


def build_summary(rows, config, input_paths):
    expected = (
        len(config["pools"])
        * len(config["beam_widths"])
        * len(config["switch_cost_fractions"])
    )
    per_pair = defaultdict(int)
    for row in rows:
        per_pair[(row["trace"], row["cap_frac"])] += 1
    if not per_pair:
        raise ValueError(f"empty state-aware input: {input_paths}")
    if set(per_pair.values()) != {expected}:
        raise ValueError(
            f"expected {expected} rows per pair, got {sorted(set(per_pair.values()))}"
        )
    expected_pairs = int(config["inputs"]["primary_pairs"])
    if len(per_pair) != expected_pairs:
        raise ValueError(
            f"expected {expected_pairs} primary pairs, got {len(per_pair)}"
        )

    configurations = []
    by_key = {}
    for pool in config["pools"]:
        for beam in config["beam_widths"]:
            for cost in config["switch_cost_fractions"]:
                selected = [
                    row for row in rows
                    if row["pool"] == pool
                    and int(row["beam_width"]) == int(beam)
                    and abs(_number(row, "cost_frac") - float(cost)) < 1e-12
                ]
                if len(selected) != expected_pairs:
                    raise ValueError(
                        f"{pool}/B={beam}/beta={cost}: {len(selected)} rows"
                    )
                item = summarize_configuration(
                    selected, config, pool, int(beam), float(cost)
                )
                configurations.append(item)
                by_key[(pool, int(beam), float(cost))] = item

    # Independent-replay and live values do not depend on beam width.  Use the
    # widest beam as the reporting copy and assert the duplicate rows agree.
    for pool in config["pools"]:
        for cost in config["switch_cost_fractions"]:
            values = {
                field: {
                    round(by_key[(pool, int(beam), float(cost))][field], 12)
                    for beam in config["beam_widths"]
                }
                for field in (
                    "best_static_miss_ratio_mean",
                    "independent_replay_miss_ratio_mean",
                    "independent_live_miss_ratio_mean",
                )
            }
            for field, distinct in values.items():
                if len(distinct) != 1:
                    raise ValueError(
                        f"{pool}/beta={cost}: {field} differs across beams: "
                        f"{sorted(distinct)}"
                    )

    # Per-pair best-found value across beam widths (an achievable schedule).
    best_found = defaultdict(lambda: float("inf"))
    best_beam = {}
    for row in rows:
        key = (row["trace"], row["cap_frac"], row["pool"], row["cost_frac"])
        objective = _number(row, "stateaware_objective_ratio")
        if objective < best_found[key]:
            best_found[key] = objective
            best_beam[key] = (
                row["trace"], row["cap_frac"], row["pool"],
                float(row["cost_frac"]), int(row["beam_width"]),
            )
    beam_counts = defaultdict(int)
    for key, (_, _, pool, cost, beam) in best_beam.items():
        beam_counts[(pool, cost, beam)] += 1

    # The subset where independently replayed DP schedules lose misses when
    # executed live.  This is the population the state-aware search should help.
    live_worse = []
    for row in rows:
        if row["pool"] != "all21" or abs(_number(row, "cost_frac")) > 1e-12:
            continue
        if int(row["beam_width"]) != max(config["beam_widths"]):
            continue
        if (
            _number(row, "independent_live_miss_ratio")
            > _number(row, "independent_miss_ratio") + 1e-9
        ):
            live_worse.append(row)
    live_worse_gain = [
        _number(row, "independent_live_objective_ratio")
        - _number(row, "stateaware_objective_ratio")
        for row in live_worse
    ]

    return {
        "experiment": config["experiment"],
        "status": config["status"],
        "config": {
            "path": _display_path(CONFIG),
            "sha256": _sha256(CONFIG),
        },
        "input": {
            "paths": [_display_path(path) for path in input_paths],
            "sha256": {
                _display_path(path): _sha256(path) for path in input_paths
            },
            "rows": len(rows),
            "pairs": len(per_pair),
            "families": len({row["family"] for row in rows}),
        },
        "method": {
            "search": config["search"]["kind"],
            "switch_point_granularity": config["search"]["switch_point_granularity"],
            "beam_widths": config["beam_widths"],
            "switch_cost_fractions": config["switch_cost_fractions"],
            "objective": config["search"]["objective"],
            "interpretation": config["search"]["interpretation"],
            "bootstrap": config["bootstrap"],
        },
        "configurations": configurations,
        "best_found_across_beams": {
            "description": (
                "For each pair, the lowest objective among the evaluated beam "
                "widths; still an achievable schedule."
            ),
            "beam_counts": [
                {
                    "pool": pool,
                    "cost_frac": float(cost),
                    "beam_width": int(beam),
                    "pairs": count,
                }
                for (pool, cost, beam), count in sorted(beam_counts.items())
            ],
        },
        "all21_zero_cost_live_worse_subset": {
            "n_pairs": len(live_worse),
            "mean_gain_vs_live_objective": (
                float(np.mean(live_worse_gain)) if live_worse_gain else None
            ),
            "n_improved_vs_live": sum(1 for value in live_worse_gain if value > 1e-9),
            "n_tied_live": sum(1 for value in live_worse_gain if abs(value) <= 1e-9),
        },
        "c1_degenerate_subset": {
            "description": (
                "C=1 pairs. Static policies are indistinguishable at this "
                "capacity; two stringmatch pairs dominate the all21 means "
                "because W-TinyLFU's admission filter freezes after "
                "initialization. Reported as a sensitivity, not a headline."
            ),
            "pairs": [
                {
                    "pool": row["pool"],
                    "trace": row["trace"],
                    "cap_frac": float(row["cap_frac"]),
                    "C": int(row["C"]),
                    "beam_width": int(row["beam_width"]),
                    "cost_frac": float(row["cost_frac"]),
                    "gain_vs_best_static": _gain_objective_vs_static(row),
                }
                for row in rows
                if int(row["C"]) == 1
                and row["pool"] in config["pools"]
                and int(row["beam_width"]) == max(config["beam_widths"])
                and abs(_number(row, "cost_frac")) < 1e-12
            ],
        },
    }


def write_summary_csv(configurations, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=SUMMARY_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for item in configurations:
            writer.writerow({
                field: _fmt(item[field]) for field in SUMMARY_FIELDS
            })


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (bool, np.bool_)):
        return "1" if bool(value) else "0"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if not math.isfinite(number):
            return ""
        return format(number, ".12g")
    return str(value)


def write_latex(summary, path):
    configurations = summary["configurations"]
    by_key = {
        (item["pool"], item["beam_width"], item["cost_frac"]): item
        for item in configurations
    }
    lines = [
        "% Generated by reproduction/pathA_study/analyze_state_aware.py.",
        "% State-aware beam search over switch points; every value is achievable.",
        "\\begin{tabular}{@{}lrrrrrrrrr@{}}",
        "\\toprule",
        "Pool & $B$ & $\\beta$ & State-aware & Best static & Replay & Live "
        "& Gain vs static & Gain vs live & Pairs/groups $\\geq0.02$ \\\\",
        "\\midrule",
    ]
    for pool in ("controller6", "modern6", "all21"):
        if pool != "controller6":
            lines.append("\\midrule")
        for cost in summary["method"]["switch_cost_fractions"]:
            for beam in (1, 4):
                item = by_key[(pool, beam, cost)]
                pool_label = (
                    "\\code{all21}$^\\dagger$" if pool == "all21"
                    else "\\code{%s}" % pool
                )
                lines.append(
                    "{pool} & {beam} & {cost:g} & {mr:.4f} & "
                    "{static:.4f} & {replay:.4f} & {live:.4f} & "
                    "{gain_static:.4f} [{gs_lo:+.4f},{gs_hi:+.4f}] & "
                    "{gain_live:.4f} [{gl_lo:+.4f},{gl_hi:+.4f}] & "
                    "{count}/{n} ({groups}/{ngroups}) \\\\".format(
                        pool=pool_label,
                        beam=beam,
                        cost=cost,
                        mr=item["stateaware_miss_ratio_mean"],
                        static=item["best_static_miss_ratio_mean"],
                        replay=item["independent_replay_miss_ratio_mean"],
                        live=item["independent_live_miss_ratio_mean"],
                        gain_static=item["gain_vs_best_static_mean"],
                        gs_lo=item["gain_vs_best_static_ci95_low"],
                        gs_hi=item["gain_vs_best_static_ci95_high"],
                        gain_live=item["gain_vs_independent_live_mean"],
                        gl_lo=item["gain_vs_independent_live_ci95_low"],
                        gl_hi=item["gain_vs_independent_live_ci95_high"],
                        count=item["n_gain_ge_0_02"],
                        n=item["n_pairs"],
                        groups=item["n_groups_clear_0_02"],
                        ngroups=item["n_groups_total"],
                    )
                )
    lines.extend([
        "\\bottomrule",
        "\\end{tabular}",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, action="append", default=None,
                        help="state-aware raw CSV; repeat to combine split files "
                             "(default: state_aware.csv and state_aware_mid.csv)")
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--latex", type=Path, default=DEFAULT_LATEX)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    inputs = args.input or DEFAULT_INPUTS
    rows = []
    for path in inputs:
        if not path.is_file():
            raise FileNotFoundError(f"missing state-aware raw CSV: {path}")
        with path.open(newline="", encoding="utf-8") as stream:
            rows.extend(csv.DictReader(stream))
    if not rows:
        raise ValueError(f"empty state-aware raw CSV: {inputs}")

    summary = build_summary(rows, config, inputs)
    outputs = (args.json, args.csv, args.latex)
    existing = [str(path) for path in outputs if path.exists()]
    if existing and not args.force:
        raise FileExistsError(
            f"refusing to overwrite existing outputs: {existing}; pass --force"
        )

    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(
        json.dumps(summary, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )
    write_summary_csv(summary["configurations"], args.csv)
    write_latex(summary, args.latex)
    print(f"wrote {args.json}")
    print(f"wrote {args.csv}")
    print(f"wrote {args.latex}")
    for item in summary["configurations"]:
        print(
            f"{item['pool']:12s} B={item['beam_width']} beta="
            f"{item['cost_frac']:.0f}: MR={item['stateaware_miss_ratio_mean']:.6f} "
            f"static={item['best_static_miss_ratio_mean']:.6f} "
            f"live={item['independent_live_miss_ratio_mean']:.6f} "
            f"gain_static={item['gain_vs_best_static_mean']:+.6f} "
            f"gain_live={item['gain_vs_independent_live_mean']:+.6f} "
            f"fallback={item['n_fallback']}/{item['n_pairs']} "
            f"ge0.02={item['n_gain_ge_0_02']}"
        )


if __name__ == "__main__":
    main()
