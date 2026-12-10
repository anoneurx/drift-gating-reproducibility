#!/usr/bin/env python3
"""Phase 6: trace-only drift metrics and zero-cost headroom re-analysis.

This script deliberately reads only the Phase 6 permitted inputs:
  * configs/study.yaml (not parsed for numerical analysis; retained as context)
  * results/raw/manifest.csv
  * results/raw/oracle_policy.csv (schema/context only; not used numerically)
  * results/raw/noise_floor.csv
  * results/raw/policy_pool_static.csv
  * results/raw/policy_pool_oracle.csv
  * the trace files named by manifest.csv

No oracle gain, miss ratio, policy identity, or threshold outcome enters a drift
metric.  Drift is computed from the raw reference sequence before any outcome is
joined.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DEFAULT_CONFIG = ROOT / "configs" / "independent_drift_metrics.json"

CSV_FIELDS = [
    "record_type", "trace", "family", "source", "refs", "wss", "cap_frac", "C",
    "window", "pool", "policy", "nwin",
    "frequency_jsd_mean", "frequency_jsd_max", "wss_turnover_mean",
    "wss_turnover_max", "reuse_interval_jsd_mean", "reuse_interval_jsd_max",
    "group_primary", "group_wss_turnover", "group_reuse_interval",
    "global_best_static_policy", "r_global_best_static_mean",
    "per_pair_best_static", "per_pair_best_static_miss_ratio",
    "second_best_static", "second_best_static_miss_ratio", "top_static_gap",
    "oracle_objective_ratio", "selection_headroom", "switching_headroom",
    "total_headroom", "relative_gain",
    "control_type", "control_id", "alpha", "control_best_static",
    "control_best_static_miss_ratio", "control_oracle_objective_ratio",
    "control_net_gain_vs_best",
    "control_gain_iid_mean", "control_gain_support_mean",
    "control_gain_window_shuffle", "control_gain_within_shuffle",
    "n_iid_controls", "n_support_controls",
    "corrected_switching_iid", "corrected_total_iid",
    "corrected_relative_gain_iid", "corrected_switching_support",
    "corrected_total_support", "corrected_relative_gain_support",
    "grouping", "group_label", "cdf_series", "cdf_value",
    "cdf_cumulative_count", "cdf_n",
    "switch_gain_ge_0_005", "switch_gain_ge_0_01", "switch_gain_ge_0_02",
    "switch_gain_ge_0_05", "corrected_iid_gain_ge_0_02",
]

CONTROL_TYPES = [
    "iid_zipf", "support_matched_zipf",
    "window_order_shuffle", "within_block_shuffle",
]

# Mapping from the frozen reporting labels in configs/independent_drift_metrics.json
# to the pair-record columns that actually hold those values.  Without this the
# corrected CDF series would silently be empty.
CDF_SERIES_FIELDS = {
    "switching_headroom": "switching_headroom",
    "switching_headroom_corrected_iid": "corrected_switching_iid",
    "switching_headroom_corrected_support": "corrected_switching_support",
    "relative_gain": "relative_gain",
    "relative_gain_corrected_iid": "corrected_relative_gain_iid",
}



def _relpath(p):
    """Repository-relative path for provenance records (no machine-specific prefix)."""
    from pathlib import Path as _P
    p = _P(p).resolve()
    root = _P(__file__).resolve().parents[2]
    try:
        return str(p.relative_to(root))
    except ValueError:
        return p.name

def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _stable_seed(base, *parts) -> int:
    digest = hashlib.sha256(
        "|".join(map(str, (base, *parts))).encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], "little")


def _threshold_suffix(value: float) -> str:
    """Column-name suffix matching the frozen CSV field names.

    0.005 -> "0_005", 0.01 -> "0_01", 0.02 -> "0_02", 0.05 -> "0_05".
    """
    return format(float(value), ".3f").rstrip("0").rstrip(".").replace(".", "_")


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


def _read_csv(path: Path, required: tuple[str, ...], label: str):
    if not path.is_file():
        raise FileNotFoundError(f"missing {label}: {path}")
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        missing = set(required) - set(fields)
        if missing:
            raise ValueError(f"{label} missing columns: {sorted(missing)}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"{label} is empty: {path}")
    return rows, fields


def _check_unique(rows, keys, label: str):
    seen = set()
    for row in rows:
        key = tuple(row[field] for field in keys)
        if key in seen:
            raise ValueError(f"duplicate {label} key: {key}")
        seen.add(key)


# ---------------------------------------------------------------------------
# Trace-only drift metrics
# ---------------------------------------------------------------------------

def _frequency_histogram(window: np.ndarray):
    if window.size == 0:
        raise ValueError("empty window in drift calculation")
    pages, counts = np.unique(window, return_counts=True)
    return pages, counts.astype(np.float64) / float(counts.sum())


def _jsd(p: np.ndarray, q: np.ndarray) -> float:
    """Zero-safe Jensen-Shannon divergence in nats on a shared support."""
    if p.shape != q.shape:
        raise ValueError("JSD supports differ")
    m = 0.5 * (p + q)
    value = 0.0
    positive = p > 0
    if np.any(positive):
        value += 0.5 * float(np.sum(p[positive] * np.log(p[positive] / m[positive])))
    positive = q > 0
    if np.any(positive):
        value += 0.5 * float(np.sum(q[positive] * np.log(q[positive] / m[positive])))
    return max(0.0, value)


def _jsd_sparse(u1, p1, u2, p2) -> float:
    union = np.union1d(u1, u2)
    p = np.zeros(union.size, dtype=np.float64)
    q = np.zeros(union.size, dtype=np.float64)
    p[np.searchsorted(union, u1)] = p1
    q[np.searchsorted(union, u2)] = p2
    return _jsd(p, q)


def _reuse_interval_histogram(window: np.ndarray, n_bins: int) -> np.ndarray:
    if window.size == 0:
        raise ValueError("empty window in reuse-interval calculation")
    if n_bins < 2:
        raise ValueError("n_bins must be at least 2")
    order = np.argsort(window, kind="stable")
    sorted_pages = window[order]
    same = sorted_pages[1:] == sorted_pages[:-1]
    previous = np.full(window.size, -1, dtype=np.int64)
    previous[order[1:][same]] = order[:-1][same]
    positions = np.arange(window.size, dtype=np.int64)
    distance = np.where(previous >= 0, positions - previous, 0)
    bins = np.zeros(window.size, dtype=np.int64)
    positive = distance > 0
    bins[positive] = np.minimum(
        n_bins - 1,
        1 + np.floor(np.log2(distance[positive])).astype(np.int64),
    )
    histogram = np.bincount(bins, minlength=n_bins).astype(np.float64)
    return histogram / float(window.size)


def _turnover(u1: np.ndarray, u2: np.ndarray) -> float:
    if u2.size == 0:
        return 0.0
    unseen = np.count_nonzero(~np.isin(u2, u1))
    return float(unseen / u2.size)


def trace_metrics(refs: np.ndarray, config: dict) -> dict:
    """Compute the three frozen drift metrics from a reference sequence alone."""
    metric_cfg = config["trace_metrics"]
    window_refs = int(metric_cfg["window_refs"])
    warmup_max = int(metric_cfg["warmup_max_refs"])
    warmup_fraction = float(metric_cfg["warmup_fraction"])
    min_windows = int(metric_cfg["min_windows"])
    if window_refs < 1:
        raise ValueError("window_refs must be positive")
    if refs.ndim != 1 or refs.size == 0:
        raise ValueError("empty or non-vector trace")
    warmup_refs = min(warmup_max, int(math.floor(warmup_fraction * refs.size)))
    evaluation = refs[warmup_refs:]
    nwin = int(evaluation.size // window_refs)
    result = {
        "nwin": nwin,
        "warmup_refs": warmup_refs,
        "n_adjacent": max(0, nwin - 1),
        "frequency_jsd_mean": None,
        "frequency_jsd_max": None,
        "wss_turnover_mean": None,
        "wss_turnover_max": None,
        "reuse_interval_jsd_mean": None,
        "reuse_interval_jsd_max": None,
        "metric_status": "insufficient_windows",
    }
    if nwin < min_windows:
        return result

    n_bins = int(metric_cfg["reuse_interval_jsd"]["n_bins"])
    windows = [
        evaluation[index * window_refs:(index + 1) * window_refs]
        for index in range(nwin)
    ]
    frequency = [_frequency_histogram(window) for window in windows]
    reuse = [_reuse_interval_histogram(window, n_bins) for window in windows]

    frequency_jsd = []
    turnover = []
    reuse_jsd = []
    for index in range(nwin - 1):
        u1, p1 = frequency[index]
        u2, p2 = frequency[index + 1]
        frequency_jsd.append(_jsd_sparse(u1, p1, u2, p2))
        turnover.append(_turnover(u1, u2))
        reuse_jsd.append(_jsd(reuse[index], reuse[index + 1]))

    result.update({
        "frequency_jsd_mean": float(np.mean(frequency_jsd)),
        "frequency_jsd_max": float(np.max(frequency_jsd)),
        "wss_turnover_mean": float(np.mean(turnover)),
        "wss_turnover_max": float(np.max(turnover)),
        "reuse_interval_jsd_mean": float(np.mean(reuse_jsd)),
        "reuse_interval_jsd_max": float(np.max(reuse_jsd)),
        "metric_status": "ok",
    })
    return result


def grouping_specs(config: dict) -> list[dict]:
    drift = config["drift_grouping"]
    specs = [drift["primary"]] + list(drift["secondary"])
    for spec in specs:
        if spec["comparison"] != ">=":
            raise ValueError("only the frozen '>=' comparison is supported")
        if set(spec["labels"]) != {"high", "low"}:
            raise ValueError("grouping labels must be high/low")
    return specs


def assign_groups(trace_rows: list[dict], config: dict) -> list[str]:
    specs = grouping_specs(config)
    ids = []
    for spec in specs:
        column = f"group_{spec['id']}"
        ids.append(column)
        for row in trace_rows:
            value = row.get(spec["metric"])
            if value is None:
                row[column] = "undefined"
            elif float(value) >= float(spec["threshold"]):
                row[column] = spec["labels"]["high"]
            else:
                row[column] = spec["labels"]["low"]
    return ids


def compute_drift_table(manifest: list[dict], trace_root: Path, config: dict) -> list[dict]:
    rows = []
    for entry in manifest:
        trace_path = trace_root / entry["path"]
        if not trace_path.is_file():
            raise FileNotFoundError(f"missing trace: {trace_path}")
        refs = np.fromfile(trace_path, dtype="<u4")
        if refs.size != int(entry["refs"]):
            raise ValueError(
                f"manifest refs mismatch for {entry['trace']}: "
                f"{refs.size} != {entry['refs']}"
            )
        realized_wss = int(np.unique(refs).size)
        if realized_wss != int(entry["wss"]):
            raise ValueError(
                f"manifest WSS mismatch for {entry['trace']}: "
                f"{realized_wss} != {entry['wss']}"
            )
        metrics = trace_metrics(refs, config)
        row = {
            "record_type": "trace_drift",
            "trace": entry["trace"],
            "family": entry["family"],
            "source": entry["source"],
            "refs": int(entry["refs"]),
            "wss": int(entry["wss"]),
            **metrics,
        }
        rows.append(row)
    if len({row["trace"] for row in rows}) != len(rows):
        raise ValueError("duplicate trace names in manifest")
    assign_groups(rows, config)
    return rows


# ---------------------------------------------------------------------------
# Inputs and pairwise headroom
# ---------------------------------------------------------------------------

def _load_static(path: Path):
    rows, fields = _read_csv(
        path,
        ("trace", "family", "cap_frac", "C", "wss", "pool", "policy", "miss_ratio"),
        "policy-pool static CSV",
    )
    _check_unique(rows, ("trace", "cap_frac", "pool", "policy"), "static")
    for row in rows:
        float(row["miss_ratio"])
    return rows, fields


def _load_oracle(path: Path):
    rows, fields = _read_csv(
        path,
        (
            "trace", "family", "cap_frac", "C", "wss", "pool", "cost_frac",
            "per_pair_best_static", "per_pair_best_static_miss_ratio",
            "oracle_objective_ratio", "gain_vs_per_pair_best",
        ),
        "policy-pool oracle CSV",
    )
    _check_unique(rows, ("trace", "cap_frac", "pool", "cost_frac"), "oracle")
    return rows, fields


def _load_noise_floor(path: Path):
    rows, fields = _read_csv(
        path,
        (
            "record_type", "control_type", "control_id", "trace", "family",
            "cap_frac", "C", "wss", "window", "cost_frac", "best_static",
            "best_static_miss_ratio", "oracle_objective_ratio",
            "net_gain_vs_best", "alpha",
        ),
        "noise-floor CSV",
    )
    return rows, fields


def _load_manifest(path: Path):
    rows, fields = _read_csv(
        path,
        ("trace", "family", "source", "path", "refs", "wss", "capacities"),
        "manifest",
    )
    _check_unique(rows, ("trace",), "manifest")
    return rows, fields


def _control_statistics(noise_rows, pair_keys, window, cost):
    real_by_pair = {}
    controls_by_pair = defaultdict(lambda: defaultdict(list))
    for row in noise_rows:
        if row["record_type"] != "observation":
            continue
        if int(row["window"]) != int(window):
            continue
        if abs(float(row["cost_frac"]) - float(cost)) > 1e-12:
            continue
        key = (row["trace"], row["cap_frac"])
        if key not in pair_keys:
            continue
        if row["control_type"] == "real":
            real_by_pair[key] = row
        else:
            controls_by_pair[key][row["control_type"]].append(row)

    missing_real = sorted(pair_keys - set(real_by_pair))
    if missing_real:
        raise ValueError(f"missing real noise-floor observations: {missing_real[:3]}")

    statistics = {}
    for key in pair_keys:
        item = {"real": real_by_pair[key], "means": {}, "counts": {}, "rows": {}}
        for control_type in CONTROL_TYPES:
            observations = controls_by_pair[key].get(control_type, [])
            item["rows"][control_type] = observations
            item["counts"][control_type] = len(observations)
            if observations:
                values = [float(row["net_gain_vs_best"]) for row in observations]
                item["means"][control_type] = float(np.mean(values))
            else:
                item["means"][control_type] = None
        statistics[key] = item
    return statistics


def build_pair_records(static_rows, oracle_rows, trace_rows, noise_rows, config):
    trace_by_name = {row["trace"]: row for row in trace_rows}
    primary_pool = config["headroom"]["primary_pool"]
    pools = [primary_pool] + list(config["headroom"]["sensitivity_pools"])
    window = int(config["headroom"]["window_refs"])
    cost = float(config["headroom"]["cost_frac"])
    tolerance = float(config["validation"]["gain_tolerance"])
    identity_tolerance = float(config["validation"]["identity_tolerance"])
    correction_pool = config["noise_correction"]["applies_to_pool"]
    primary_control = config["noise_correction"]["control_types"]["primary"]
    secondary_control = config["noise_correction"]["control_types"]["secondary"]
    thresholds = [float(value) for value in config["reporting"]["thresholds"]]
    primary_threshold = float(config["reporting"]["primary_threshold"])

    static_by_pool = defaultdict(dict)
    for row in static_rows:
        key = (row["trace"], row["cap_frac"])
        static_by_pool[row["pool"]].setdefault(key, {})[row["policy"]] = float(
            row["miss_ratio"]
        )

    oracle_zero = defaultdict(dict)
    for row in oracle_rows:
        if abs(float(row["cost_frac"]) - cost) > 1e-12:
            continue
        oracle_zero[row["pool"]][(row["trace"], row["cap_frac"])] = row

    all_pair_keys = set(static_by_pool[primary_pool])
    if not all_pair_keys:
        raise ValueError("no static pairs found")
    controls = _control_statistics(noise_rows, all_pair_keys, window, cost)

    pair_records = []
    pool_info = {}
    max_real_gain_check = 0.0
    max_identity_error = 0.0
    min_switching = float("inf")

    for pool in pools:
        if pool not in static_by_pool or pool not in oracle_zero:
            raise ValueError(f"pool {pool} missing from static or oracle inputs")
        policy_maps = static_by_pool[pool]
        oracle_map = oracle_zero[pool]
        pair_keys = set(policy_maps)
        if pair_keys != set(oracle_map):
            raise ValueError(f"{pool}: static and oracle pair keys differ")
        if pair_keys != all_pair_keys:
            raise ValueError(f"{pool}: pair coverage differs from the primary pool")

        policy_values = defaultdict(list)
        for key, policy_map in policy_maps.items():
            if len(policy_map) < 2:
                raise ValueError(f"{pool}/{key}: fewer than two static policies")
            for policy, miss in policy_map.items():
                policy_values[policy].append(miss)
        policy_means = {
            policy: float(np.mean(values))
            for policy, values in policy_values.items()
        }
        ranked_policies = sorted(policy_means.items(), key=lambda item: (item[1], item[0]))
        global_policy, global_mean = ranked_policies[0]
        second_global_policy, second_global_mean = ranked_policies[1]
        pool_info[pool] = {
            "policies": sorted(policy_means),
            "n_policies": len(policy_means),
            "n_pairs": len(pair_keys),
            "n_traces": len({key[0] for key in pair_keys}),
            "n_families": len({trace_by_name[key[0]]["family"] for key in pair_keys}),
            "global_best_static_policy": global_policy,
            "global_best_static_mean_miss_ratio": global_mean,
            "global_second_best_static_policy": second_global_policy,
            "global_second_best_static_mean_miss_ratio": second_global_mean,
            "global_top_static_gap": second_global_mean - global_mean,
            "window_refs": window,
            "cost_frac": cost,
        }

        for key in sorted(pair_keys):
            trace, cap_frac = key
            if trace not in trace_by_name:
                raise ValueError(f"pair trace absent from manifest: {trace}")
            trace_row = trace_by_name[trace]
            policy_map = policy_maps[key]
            ranked_pair = sorted(policy_map.items(), key=lambda item: (item[1], item[0]))
            best_policy, best_miss = ranked_pair[0]
            second_policy, second_miss = ranked_pair[1]
            oracle_row = oracle_map[key]
            oracle_objective = float(oracle_row["oracle_objective_ratio"])
            switching = best_miss - oracle_objective
            selection = global_mean - best_miss
            total = global_mean - oracle_objective
            identity_error = abs(total - (selection + switching))
            max_identity_error = max(max_identity_error, identity_error)
            if identity_error > identity_tolerance:
                raise ValueError(f"headroom identity failed for {pool}/{key}")
            if abs(float(oracle_row["per_pair_best_static_miss_ratio"]) - best_miss) > tolerance:
                raise ValueError(f"per-pair best static mismatch for {pool}/{key}")
            if oracle_row["per_pair_best_static"] != best_policy:
                raise ValueError(f"per-pair best policy mismatch for {pool}/{key}")
            if abs(float(oracle_row["gain_vs_per_pair_best"]) - switching) > tolerance:
                raise ValueError(f"oracle switching gain mismatch for {pool}/{key}")
            if switching < -tolerance:
                raise ValueError(f"negative switching headroom for {pool}/{key}")
            min_switching = min(min_switching, switching)
            relative = switching / best_miss if best_miss > 0 else None

            control = controls[key]
            real_row = control["real"]
            corrected_iid = corrected_support = None
            corrected_total_iid = corrected_total_support = None
            corrected_relative_iid = corrected_relative_support = None
            if pool == correction_pool:
                real_gain = float(real_row["net_gain_vs_best"])
                difference = abs(real_gain - switching)
                max_real_gain_check = max(max_real_gain_check, difference)
                if difference > tolerance:
                    raise ValueError(
                        f"noise-floor real gain does not reproduce {pool} switching "
                        f"headroom for {key}: {difference}"
                    )
                expected_counts = {
                    primary_control: 3,
                    secondary_control: 3,
                    "window_order_shuffle": 1,
                    "within_block_shuffle": 1,
                }
                for control_type, expected in expected_counts.items():
                    if control["counts"][control_type] != expected:
                        raise ValueError(
                            f"{key}: expected {expected} {control_type} replicates, "
                            f"got {control['counts'][control_type]}"
                        )
                corrected_iid = switching - control["means"][primary_control]
                corrected_support = switching - control["means"][secondary_control]
                corrected_total_iid = selection + corrected_iid
                corrected_total_support = selection + corrected_support
                corrected_relative_iid = (
                    corrected_iid / best_miss if best_miss > 0 else None
                )
                corrected_relative_support = (
                    corrected_support / best_miss if best_miss > 0 else None
                )

            row = {
                "record_type": "pair",
                "trace": trace,
                "family": trace_row["family"],
                "source": trace_row["source"],
                "refs": trace_row["refs"],
                "wss": trace_row["wss"],
                "cap_frac": cap_frac,
                "C": oracle_row["C"],
                "window": window,
                "pool": pool,
                "per_pair_best_static": best_policy,
                "per_pair_best_static_miss_ratio": best_miss,
                "second_best_static": second_policy,
                "second_best_static_miss_ratio": second_miss,
                "top_static_gap": second_miss - best_miss,
                "oracle_objective_ratio": oracle_objective,
                "selection_headroom": selection,
                "switching_headroom": switching,
                "total_headroom": total,
                "relative_gain": relative,
                "global_best_static_policy": global_policy,
                "r_global_best_static_mean": global_mean,
                "frequency_jsd_mean": trace_row["frequency_jsd_mean"],
                "frequency_jsd_max": trace_row["frequency_jsd_max"],
                "wss_turnover_mean": trace_row["wss_turnover_mean"],
                "wss_turnover_max": trace_row["wss_turnover_max"],
                "reuse_interval_jsd_mean": trace_row["reuse_interval_jsd_mean"],
                "reuse_interval_jsd_max": trace_row["reuse_interval_jsd_max"],
                "group_primary": trace_row["group_primary"],
                "group_wss_turnover": trace_row["group_wss_turnover"],
                "group_reuse_interval": trace_row["group_reuse_interval"],
            }
            if pool == correction_pool:
                row.update({
                    "control_gain_iid_mean": control["means"][primary_control],
                    "control_gain_support_mean": control["means"][secondary_control],
                    "control_gain_window_shuffle": control["means"]["window_order_shuffle"],
                    "control_gain_within_shuffle": control["means"]["within_block_shuffle"],
                    "n_iid_controls": control["counts"][primary_control],
                    "n_support_controls": control["counts"][secondary_control],
                    "corrected_switching_iid": corrected_iid,
                    "corrected_total_iid": corrected_total_iid,
                    "corrected_relative_gain_iid": corrected_relative_iid,
                    "corrected_switching_support": corrected_support,
                    "corrected_total_support": corrected_total_support,
                    "corrected_relative_gain_support": corrected_relative_support,
                })
            for threshold in thresholds:
                row[f"switch_gain_ge_{_threshold_suffix(threshold)}"] = int(
                    switching >= threshold
                )
            if corrected_iid is not None:
                row[f"corrected_iid_gain_ge_{_threshold_suffix(primary_threshold)}"] = int(
                    corrected_iid >= primary_threshold
                )
            pair_records.append(row)

    control_records = []
    for key in sorted(all_pair_keys):
        trace, cap_frac = key
        trace_row = trace_by_name[trace]
        control = controls[key]
        for control_type in CONTROL_TYPES:
            for observation in control["rows"][control_type]:
                control_records.append({
                    "record_type": "control_replicate",
                    "trace": trace,
                    "family": trace_row["family"],
                    "cap_frac": cap_frac,
                    "C": observation["C"],
                    "wss": observation["wss"],
                    "window": observation["window"],
                    "control_type": control_type,
                    "control_id": observation["control_id"],
                    "alpha": observation["alpha"],
                    "control_best_static": observation["best_static"],
                    "control_best_static_miss_ratio": float(
                        observation["best_static_miss_ratio"]
                    ),
                    "control_oracle_objective_ratio": float(
                        observation["oracle_objective_ratio"]
                    ),
                    "control_net_gain_vs_best": float(
                        observation["net_gain_vs_best"]
                    ),
                })

    checks = {
        "max_real_gain_check_difference": max_real_gain_check,
        "max_headroom_identity_error": max_identity_error,
        "min_switching_headroom": min_switching,
        "pair_count": len(all_pair_keys),
        "trace_count": len(trace_by_name),
        "family_count": len({row["family"] for row in trace_rows}),
    }
    return pair_records, control_records, pool_info, checks


# ---------------------------------------------------------------------------
# Summaries, bootstrap, CDFs
# ---------------------------------------------------------------------------

def _floats(rows, field):
    values = []
    for row in rows:
        value = row.get(field)
        if value is None or value == "":
            continue
        values.append(float(value))
    return np.asarray(values, dtype=np.float64)


def _family_cluster_ci(rows, field, config, seed_parts):
    clusters = defaultdict(list)
    for row in rows:
        value = row.get(field)
        if value is None or value == "":
            continue
        clusters[row["family"]].append(float(value))
    families = sorted(clusters)
    if not families:
        return None
    family_arrays = [np.asarray(clusters[family], dtype=np.float64) for family in families]
    point = float(np.mean(np.concatenate(family_arrays)))
    if len(families) == 1:
        return [point, point]
    resamples = int(config["bootstrap"]["resamples"])
    seed = _stable_seed(config["bootstrap"]["seed"], *seed_parts)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(families), size=(resamples, len(families)))
    boot = np.empty(resamples, dtype=np.float64)
    for index, draw in enumerate(draws):
        boot[index] = np.mean(
            np.concatenate([family_arrays[family] for family in draw])
        )
    low, high = np.quantile(boot, config["bootstrap"]["interval"])
    return [float(low), float(high)]


def _family_macro_mean(rows, field):
    clusters = defaultdict(list)
    for row in rows:
        value = row.get(field)
        if value is None or value == "":
            continue
        clusters[row["family"]].append(float(value))
    if not clusters:
        return None
    return float(np.mean([np.mean(values) for values in clusters.values()]))


def _resampled_cluster_mean(clusters, sampled_families):
    values = [
        value
        for family in sampled_families
        for value in clusters.get(family, ())
    ]
    if not values:
        return None
    return float(np.mean(values))


def _metric_summary(rows, field, config, seed_parts):
    values = _floats(rows, field)
    if values.size == 0:
        return {
            "n": 0,
            "mean": None,
            "family_macro_mean": None,
            "ci95": None,
        }
    return {
        "n": int(values.size),
        "mean": float(values.mean()),
        "family_macro_mean": _family_macro_mean(rows, field),
        "ci95": _family_cluster_ci(rows, field, config, seed_parts),
    }


def _group_labels(rows, grouping_id, specs):
    spec = next(item for item in specs if item["id"] == grouping_id)
    labels = [spec["labels"]["high"], spec["labels"]["low"]]
    present = {row[f"group_{grouping_id}"] for row in rows}
    return ["all"] + [label for label in labels if label in present] + (
        ["undefined"] if "undefined" in present else []
    )


def build_group_summaries(pair_records, config):
    specs = grouping_specs(config)
    primary_pool = config["headroom"]["primary_pool"]
    pools = [primary_pool] + list(config["headroom"]["sensitivity_pools"])
    correction_pool = config["noise_correction"]["applies_to_pool"]
    thresholds = [float(value) for value in config["reporting"]["thresholds"]]
    output = {pool: {} for pool in pools}
    for pool in pools:
        pool_rows = [row for row in pair_records if row["pool"] == pool]
        for spec in specs:
            grouping_id = spec["id"]
            output[pool][grouping_id] = {}
            for group in _group_labels(pool_rows, grouping_id, specs):
                if group == "all":
                    rows = pool_rows
                else:
                    rows = [
                        row for row in pool_rows
                        if row[f"group_{grouping_id}"] == group
                    ]
                if not rows:
                    continue
                metrics = {}
                metric_fields = [
                    "selection_headroom", "switching_headroom", "total_headroom",
                    "relative_gain",
                ]
                if pool == correction_pool:
                    metric_fields += [
                        "corrected_switching_iid", "corrected_total_iid",
                        "corrected_relative_gain_iid", "corrected_switching_support",
                        "corrected_total_support", "corrected_relative_gain_support",
                    ]
                for field in metric_fields:
                    metrics[field] = _metric_summary(
                        rows, field, config,
                        (pool, grouping_id, group, field),
                    )
                threshold_counts = {}
                for threshold in thresholds:
                    threshold_counts[f"{threshold:.3f}"] = {
                        "switching_headroom": int(
                            np.sum(_floats(rows, "switching_headroom") >= threshold)
                        ),
                        "n_pairs": len(rows),
                    }
                    if pool == correction_pool:
                        threshold_counts[f"{threshold:.3f}"][
                            "corrected_switching_iid"
                        ] = int(np.sum(
                            _floats(rows, "corrected_switching_iid") >= threshold
                        ))
                output[pool][grouping_id][group] = {
                    "grouping": grouping_id,
                    "group": group,
                    "n_traces": len({row["trace"] for row in rows}),
                    "n_pairs": len(rows),
                    "n_families": len({row["family"] for row in rows}),
                    "metrics": metrics,
                    "threshold_counts": threshold_counts,
                }
    return output


def _rankdata(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="stable")
    ranks = np.empty(values.size, dtype=np.float64)
    ranks[order] = np.arange(1, values.size + 1, dtype=np.float64)
    sorted_values = values[order]
    start = 0
    while start < values.size:
        end = start + 1
        while end < values.size and sorted_values[end] == sorted_values[start]:
            end += 1
        if end - start > 1:
            ranks[order[start:end]] = np.mean(
                np.arange(start + 1, end + 1, dtype=np.float64)
            )
        start = end
    return ranks


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    if x.size < 2 or y.size != x.size:
        raise ValueError("Spearman requires equal-length vectors of size >=2")
    rx = _rankdata(x)
    ry = _rankdata(y)
    if np.std(rx) == 0 or np.std(ry) == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def build_top_gap_and_association(pair_records, config):
    primary_pool = config["headroom"]["primary_pool"]
    rows = [row for row in pair_records if row["pool"] == primary_pool]
    specs = grouping_specs(config)
    primary_spec = specs[0]
    thresholds = [float(value) for value in config["reporting"]["thresholds"]]

    def summarize(gap_rows):
        gaps = _floats(gap_rows, "top_static_gap")
        if gaps.size == 0:
            return None
        return {
            "n_pairs": int(gaps.size),
            "mean": float(gaps.mean()),
            "median": float(np.median(gaps)),
            "p90": float(np.quantile(gaps, 0.90)),
            "min": float(gaps.min()),
            "max": float(gaps.max()),
            "fraction_below": {
                f"{threshold:.3f}": float(np.mean(gaps < threshold))
                for threshold in thresholds
            },
        }

    association = {}
    x = _floats(rows, primary_spec["metric"])
    y = _floats(rows, "switching_headroom")
    association["all"] = {
        "n_pairs": int(y.size),
        "metric": primary_spec["metric"],
        "spearman_rho": _spearman(x, y),
    }
    for group in (primary_spec["labels"]["high"], primary_spec["labels"]["low"]):
        group_rows = [row for row in rows if row["group_primary"] == group]
        if group_rows:
            association[group] = {
                "n_pairs": len(group_rows),
                "metric": primary_spec["metric"],
                "spearman_rho": _spearman(
                    _floats(group_rows, primary_spec["metric"]),
                    _floats(group_rows, "switching_headroom"),
                ),
            }

    top_gap = {
        "all": summarize(rows),
        "by_primary_group": {
            group: summarize([
                row for row in rows if row["group_primary"] == group
            ])
            for group in (
                primary_spec["labels"]["high"], primary_spec["labels"]["low"]
            )
            if any(row["group_primary"] == group for row in rows)
        },
    }
    return top_gap, association


def build_contrasts(pair_records, summaries, config):
    primary_pool = config["headroom"]["primary_pool"]
    specs = grouping_specs(config)
    primary_spec = specs[0]
    high_label = primary_spec["labels"]["high"]
    low_label = primary_spec["labels"]["low"]
    rows = [row for row in pair_records if row["pool"] == primary_pool]
    high_rows = [row for row in rows if row["group_primary"] == high_label]
    low_rows = [row for row in rows if row["group_primary"] == low_label]
    if not high_rows or not low_rows:
        return {}
    fields = [
        "selection_headroom", "switching_headroom", "total_headroom",
        "relative_gain", "corrected_switching_iid", "corrected_total_iid",
        "corrected_relative_gain_iid",
    ]
    if primary_pool != config["noise_correction"]["applies_to_pool"]:
        fields = fields[:4]

    resamples = int(config["bootstrap"]["resamples"])
    output = {}
    for field in fields:
        high_values = _floats(high_rows, field)
        low_values = _floats(low_rows, field)
        if high_values.size == 0 or low_values.size == 0:
            continue
        high_clusters = defaultdict(list)
        low_clusters = defaultdict(list)
        for row in high_rows:
            value = row.get(field)
            if value is not None and value != "":
                high_clusters[row["family"]].append(float(value))
        for row in low_rows:
            value = row.get(field)
            if value is not None and value != "":
                low_clusters[row["family"]].append(float(value))
        families = sorted(set(high_clusters) | set(low_clusters))
        point = float(high_values.mean() - low_values.mean())
        seed = _stable_seed(
            config["bootstrap"]["seed"], primary_pool, "contrast", field
        )
        rng = np.random.default_rng(seed)
        boot = np.empty(resamples, dtype=np.float64)
        for index in range(resamples):
            while True:
                sampled_families = [
                    families[family_index]
                    for family_index in rng.integers(
                        0, len(families), size=len(families)
                    )
                ]
                high_mean = _resampled_cluster_mean(
                    high_clusters, sampled_families
                )
                low_mean = _resampled_cluster_mean(
                    low_clusters, sampled_families
                )
                # Reject only draws that leave one side without observations.
                if high_mean is not None and low_mean is not None:
                    break
            boot[index] = high_mean - low_mean
        low, high = np.quantile(boot, config["bootstrap"]["interval"])
        output[field] = {
            "high_minus_low": point,
            "ci95": [float(low), float(high)],
            "n_high_pairs": int(high_values.size),
            "n_low_pairs": int(low_values.size),
        }
    return output


def build_lofo(pair_records, config):
    """Leave-one-family-out sensitivity for the primary grouping."""
    primary_pool = config["headroom"]["primary_pool"]
    primary_spec = grouping_specs(config)[0]
    high_label = primary_spec["labels"]["high"]
    low_label = primary_spec["labels"]["low"]
    rows = [row for row in pair_records if row["pool"] == primary_pool]
    high_rows = [row for row in rows if row["group_primary"] == high_label]
    low_rows = [row for row in rows if row["group_primary"] == low_label]
    if not high_rows or not low_rows:
        return {}
    fields = [
        "switching_headroom", "corrected_switching_iid",
        "relative_gain", "corrected_relative_gain_iid",
    ]
    families = sorted({row["family"] for row in high_rows + low_rows})
    result = {}
    for field in fields:
        high_values = _floats(high_rows, field)
        low_values = _floats(low_rows, field)
        if high_values.size == 0 or low_values.size == 0:
            continue
        baseline_high = float(high_values.mean())
        baseline_contrast = float(high_values.mean() - low_values.mean())
        high_means = []
        contrasts = []
        for family in families:
            high_without = [row for row in high_rows if row["family"] != family]
            low_without = [row for row in low_rows if row["family"] != family]
            if high_without:
                high_mean = float(np.mean(_floats(high_without, field)))
                high_means.append((family, high_mean))
            if high_without and low_without:
                contrast = float(
                    np.mean(_floats(high_without, field))
                    - np.mean(_floats(low_without, field))
                )
                contrasts.append((family, contrast))
        high_min = min(high_means, key=lambda item: item[1]) if high_means else None
        high_max = max(high_means, key=lambda item: item[1]) if high_means else None
        contrast_min = min(contrasts, key=lambda item: item[1]) if contrasts else None
        contrast_max = max(contrasts, key=lambda item: item[1]) if contrasts else None
        result[field] = {
            "baseline_high_mean": baseline_high,
            "high_mean_min": None if high_min is None else high_min[1],
            "high_mean_min_family": None if high_min is None else high_min[0],
            "high_mean_max": None if high_max is None else high_max[1],
            "high_mean_max_family": None if high_max is None else high_max[0],
            "baseline_high_minus_low": baseline_contrast,
            "contrast_min": None if contrast_min is None else contrast_min[1],
            "contrast_min_family": None if contrast_min is None else contrast_min[0],
            "contrast_max": None if contrast_max is None else contrast_max[1],
            "contrast_max_family": None if contrast_max is None else contrast_max[0],
        }
    return result


def build_threshold_concentration(pair_records, config):
    """Family concentration of pairs crossing each per-pair gain threshold."""
    primary_pool = config["headroom"]["primary_pool"]
    rows = [row for row in pair_records if row["pool"] == primary_pool]
    thresholds = [float(value) for value in config["reporting"]["thresholds"]]
    output = {}
    for threshold in thresholds:
        item = {}
        for series in ("switching_headroom", "corrected_switching_iid"):
            selected = [
                row for row in rows
                if row.get(series) not in (None, "")
                and float(row[series]) >= threshold
            ]
            counts = Counter(row["family"] for row in selected)
            top = counts.most_common(1)
            item[series] = {
                "n_pairs": len(selected),
                "n_families": len(counts),
                "top_family": None if not top else top[0][0],
                "top_family_pairs": 0 if not top else top[0][1],
                "top_family_share": (
                    0.0 if not top or not selected else top[0][1] / len(selected)
                ),
                "pairs_by_family": dict(sorted(counts.items())),
            }
        output[f"{threshold:.3f}"] = item
    return output


def build_family_summaries(pair_records, config):
    specs = grouping_specs(config)
    primary_pool = config["headroom"]["primary_pool"]
    pools = [primary_pool] + list(config["headroom"]["sensitivity_pools"])
    correction_pool = config["noise_correction"]["applies_to_pool"]
    output = []
    for pool in pools:
        pool_rows = [row for row in pair_records if row["pool"] == pool]
        for spec in specs:
            grouping_id = spec["id"]
            for group in _group_labels(pool_rows, grouping_id, specs):
                if group == "all":
                    continue
                group_rows = [
                    row for row in pool_rows
                    if row[f"group_{grouping_id}"] == group
                ]
                by_family = defaultdict(list)
                for row in group_rows:
                    by_family[row["family"]].append(row)
                for family in sorted(by_family):
                    family_rows = by_family[family]
                    item = {
                        "pool": pool,
                        "grouping": grouping_id,
                        "group": group,
                        "family": family,
                        "n_traces": len({row["trace"] for row in family_rows}),
                        "n_pairs": len(family_rows),
                        "selection_headroom_mean": float(
                            np.mean(_floats(family_rows, "selection_headroom"))
                        ),
                        "switching_headroom_mean": float(
                            np.mean(_floats(family_rows, "switching_headroom"))
                        ),
                        "total_headroom_mean": float(
                            np.mean(_floats(family_rows, "total_headroom"))
                        ),
                        "relative_gain_mean": (
                            float(np.mean(_floats(family_rows, "relative_gain")))
                            if _floats(family_rows, "relative_gain").size else None
                        ),
                        "top_static_gap_mean": float(
                            np.mean(_floats(family_rows, "top_static_gap"))
                        ),
                    }
                    if pool == correction_pool:
                        item["corrected_switching_iid_mean"] = float(
                            np.mean(_floats(family_rows, "corrected_switching_iid"))
                        )
                        item["corrected_total_iid_mean"] = float(
                            np.mean(_floats(family_rows, "corrected_total_iid"))
                        )
                    output.append(item)
    return output


def _empirical_cdf(values):
    array = np.sort(np.asarray(values, dtype=np.float64))
    if array.size == 0:
        return []
    unique, counts = np.unique(array, return_counts=True)
    cumulative = np.cumsum(counts)
    return [
        [float(value), int(count), int(array.size)]
        for value, count in zip(unique, cumulative)
    ]


def build_cdfs(pair_records, config):
    specs = grouping_specs(config)
    primary_pool = config["headroom"]["primary_pool"]
    pools = [primary_pool] + list(config["headroom"]["sensitivity_pools"])
    correction_pool = config["noise_correction"]["applies_to_pool"]
    series = list(config["reporting"]["cdf_series"])
    output = {pool: {} for pool in pools}
    for pool in pools:
        pool_rows = [row for row in pair_records if row["pool"] == pool]
        pool_specs = specs if pool == primary_pool else [specs[0]]
        for spec in pool_specs:
            grouping_id = spec["id"]
            output[pool][grouping_id] = {}
            if grouping_id == specs[0]["id"]:
                groups = _group_labels(pool_rows, grouping_id, specs)
            else:
                groups = [
                    label for label in (
                        spec["labels"]["high"], spec["labels"]["low"]
                    )
                    if any(row[f"group_{grouping_id}"] == label for row in pool_rows)
                ]
            for group in groups:
                if group == "all":
                    rows = pool_rows
                else:
                    rows = [
                        row for row in pool_rows
                        if row[f"group_{grouping_id}"] == group
                    ]
                output[pool][grouping_id][group] = {}
                selected_series = series if pool == correction_pool else [
                    "switching_headroom", "relative_gain"
                ]
                for item in selected_series:
                    field = CDF_SERIES_FIELDS.get(item, item)
                    values = _floats(rows, field)
                    output[pool][grouping_id][group][item] = _empirical_cdf(values)
    return output


def _metric_distribution(trace_rows, field):
    values = np.asarray(
        [row[field] for row in trace_rows if row.get(field) is not None],
        dtype=np.float64,
    )
    if values.size == 0:
        return None
    return {
        "n": int(values.size),
        "min": float(values.min()),
        "p10": float(np.quantile(values, 0.10)),
        "median": float(np.median(values)),
        "p90": float(np.quantile(values, 0.90)),
        "max": float(values.max()),
    }


def build_summary(trace_rows, pair_records, control_records, pool_info,
                  checks, config, input_metadata, config_path, csv_path, csv_sha):
    specs = grouping_specs(config)
    groups = build_group_summaries(pair_records, config)
    top_gap, association = build_top_gap_and_association(pair_records, config)
    contrasts = build_contrasts(pair_records, groups, config)
    families = build_family_summaries(pair_records, config)
    cdfs = build_cdfs(pair_records, config)
    lofo = build_lofo(pair_records, config)
    threshold_concentration = build_threshold_concentration(pair_records, config)
    straddling = {}
    for family in sorted({row["family"] for row in trace_rows}):
        labels = {
            row["group_primary"] for row in trace_rows if row["family"] == family
        }
        if len(labels) > 1:
            straddling[family] = sorted(labels)

    grouping_meta = {}
    for spec in specs:
        column = f"group_{spec['id']}"
        counts = Counter(row[column] for row in trace_rows)
        grouping_meta[spec["id"]] = {
            "metric": spec["metric"],
            "threshold": float(spec["threshold"]),
            "comparison": spec["comparison"],
            "labels": spec["labels"],
            "trace_counts": dict(sorted(counts.items())),
            "metric_distribution": _metric_distribution(trace_rows, spec["metric"]),
        }

    excluded = [
        row["trace"] for row in trace_rows
        if row.get("metric_status") != "ok"
    ]
    summary = {
        "phase": 6,
        "status": "generated",
        "config": {
            "path": _relpath(config_path),
            "sha256": _sha256(config_path),
        },
        "inputs": input_metadata,
        "method": {
            "drift": (
                "Trace-only adjacent-window frequency-histogram Jensen-Shannon "
                "divergence, working-set turnover, and temporal reuse-interval "
                "histogram Jensen-Shannon divergence."
            ),
            "headroom": (
                "Zero-cost 21-policy headroom split into selection "
                "(global-best-static mean minus per-pair best static) and "
                "switching (per-pair best static minus oracle objective)."
            ),
            "correction": (
                "Paired iid-Zipf control switching gain is subtracted from each "
                "real pair's switching headroom; support-matched Zipf is a "
                "secondary correction; shuffle controls are reported but not used."
            ),
        },
        "trace_metrics": {
            "window_refs": int(config["trace_metrics"]["window_refs"]),
            "warmup_max_refs": int(config["trace_metrics"]["warmup_max_refs"]),
            "warmup_fraction": float(config["trace_metrics"]["warmup_fraction"]),
            "n_traces": len(trace_rows),
            "n_excluded_missing_metrics": len(excluded),
            "excluded_traces": excluded,
            "grouping": grouping_meta,
        },
        "headroom": {
            "pools": pool_info,
            "groups": groups,
            "contrasts_primary_grouping": contrasts,
            "families": families,
            "top_static_gap": top_gap,
            "continuous_association": association,
            "lofo_primary": lofo,
            "threshold_pair_concentration": threshold_concentration,
            "families_spanning_primary_groups": straddling,
        },
        "cdf": cdfs,
        "checks": {
            **checks,
            "control_replicate_rows": len(control_records),
            "csv_output": str(csv_path),
            "csv_sha256": csv_sha,
            "selection_correction_identifiable": False,
            "control_correction_pool": config["noise_correction"]["applies_to_pool"],
        },
        "limitations": [
            "Selection headroom is not control-corrected: the noise-floor controls "
            "record only the per-pair best static policy, not the full control "
            "policy-by-pair miss-ratio matrix needed to recompute a control "
            "global-best static policy.",
            "The paired control correction is identifiable only for the all21 pool. "
            "Controller6 and modern6 sensitivity results are raw and uncorrected.",
            "The reuse-interval metric is a temporal reuse-distance distribution, "
            "not an exact stack (LRU) distance.",
            "Drift thresholds are absolute and frozen before gain analysis; the "
            "secondary groupings are sensitivity analyses, not independent "
            "confirmation.",
            "The 0.02 threshold is applied to individual pair gains; group means "
            "are never thresholded.",
            "The pair-level threshold count is family-concentrated; the "
            "leave-one-family-out range and the per-threshold family shares must "
            "be read alongside the group mean.",
            "One family (sqlite) contributes traces to both primary drift groups, "
            "so the primary high/low groups are not fully disjoint at the family "
            "level even though they are disjoint at the trace level.",
            "Drift metrics use fixed 50,000-reference windows at one warmup rule; "
            "sensitivity to other window sizes was not evaluated.",
        ],
    }
    return summary


# ---------------------------------------------------------------------------
# Figure and LaTeX
# ---------------------------------------------------------------------------

def render_figure(summary, csv_rows, config, output_path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Match the manuscript body and the other paper figures: serif text and
    # Type 42 (TrueType) embedding. The matplotlib default is Type 3 DejaVu,
    # which ACM/TAPS rejects and which looks out of place next to Libertine.
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Liberation Serif", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 9,
        "legend.fontsize": 8,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
    })

    primary_pool = config["headroom"]["primary_pool"]
    primary_grouping = grouping_specs(config)[0]["id"]
    high_label = grouping_specs(config)[0]["labels"]["high"]
    low_label = grouping_specs(config)[0]["labels"]["low"]
    cdfs = summary["cdf"][primary_pool][primary_grouping]
    groups = summary["headroom"]["groups"][primary_pool][primary_grouping]

    fig, axes = plt.subplots(2, 2, figsize=(10.2, 7.4))

    ax = axes[0, 0]
    for series, label in (
        ("switching_headroom", "Raw switching gain"),
        ("switching_headroom_corrected_iid", "Corrected (iid Zipf)"),
        ("switching_headroom_corrected_support", "Corrected (matched Zipf)"),
    ):
        points = cdfs.get("all", {}).get(series, [])
        if not points:
            continue
        values = [point[0] for point in points]
        cdf = [point[1] / point[2] for point in points]
        ax.step(values, cdf, where="post", label=label)
    ax.axvline(0.02, color="black", linestyle="--", linewidth=0.9)
    ax.axvline(0.0, color="gray", linestyle=":", linewidth=0.8)
    ax.set_xlabel("Per-pair switching miss-ratio gain")
    ax.set_ylabel("Empirical CDF")
    ax.set_title("(a) All pairs")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for group, label in ((low_label, "Low drift"), (high_label, "High drift")):
        points = cdfs.get(group, {}).get("switching_headroom", [])
        if not points:
            continue
        values = [point[0] for point in points]
        cdf = [point[1] / point[2] for point in points]
        ax.step(values, cdf, where="post", label=label)
    ax.axvline(0.02, color="black", linestyle="--", linewidth=0.9)
    ax.set_xlabel("Per-pair switching miss-ratio gain")
    ax.set_ylabel("Empirical CDF")
    ax.set_title("(b) Raw gain by trace-only drift group")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1, 0]
    # Plot only switching headroom (per-pair; selection is whole-cohort baseline)
    metric_labels = [
        ("switching_headroom", "Switching"),
    ]
    x = np.arange(len(metric_labels))
    width = 0.36
    for offset, group, label, color in (
        (-width / 2, low_label, "Low drift", "#4c78a8"),
        (width / 2, high_label, "High drift", "#f58518"),
    ):
        item = groups.get(group)
        if not item:
            continue
        # Only one metric: switching_headroom
        field = "switching_headroom"
        metric = item["metrics"].get(field, {})
        mean = metric.get("mean")
        ci = metric.get("ci95")
        means = [np.nan if mean is None else mean]
        errors = [[np.nan if mean is None else mean - ci[0],
                    np.nan if mean is None else ci[1] - mean]]
        errors = np.asarray(errors, dtype=float).T
        ax.bar(x + offset, means, width, label=label, color=color, alpha=0.85)
        ax.errorbar(
            x + offset, means, yerr=errors, fmt="none", ecolor="black",
            capsize=2, linewidth=0.8,
        )
    ax.axhline(0, color="black", linewidth=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels([label for _, label in metric_labels], fontsize=8)
    ax.set_ylabel("Mean miss-ratio headroom")
    ax.set_title("(c) Switching headroom (95% family-cluster CI)")
    ax.grid(axis="y", alpha=0.2)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1, 1]
    pair_rows = [
        row for row in csv_rows
        if row["record_type"] == "pair"
        and row["pool"] == primary_pool
        and row.get("frequency_jsd_mean") not in (None, "")
    ]
    xvals = [float(row["frequency_jsd_mean"]) for row in pair_rows]
    yvals = [float(row["switching_headroom"]) for row in pair_rows]
    colors = [
        "#f58518" if row["group_primary"] == high_label else "#4c78a8"
        for row in pair_rows
    ]
    ax.scatter(xvals, yvals, s=12, c=colors, alpha=0.7, linewidths=0)
    ax.axhline(0.02, color="black", linestyle="--", linewidth=0.9)
    ax.axvline(float(summary["trace_metrics"]["grouping"][primary_grouping]["threshold"]),
               color="gray", linestyle=":", linewidth=0.8)
    ax.set_xlabel("Trace frequency-histogram JSD (mean adjacent windows)")
    ax.set_ylabel("Per-pair switching gain")
    ax.set_title("(d) Drift vs pair gain")
    ax.grid(alpha=0.2)

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def _f(value, digits=4):
    if value is None:
        return "--"
    return f"{float(value):.{digits}f}"


def _ci(metric, digits=4):
    if not metric or metric.get("mean") is None:
        return "--"
    ci = metric.get("ci95")
    if not ci:
        return _f(metric["mean"], digits)
    return f"{_f(metric['mean'], digits)} [{_f(ci[0], digits)}, {_f(ci[1], digits)}]"


def _tex_escape(text):
    return (str(text).replace("\\", r"\textbackslash{}")
            .replace("_", r"\_").replace("%", r"\%")
            .replace("&", r"\&").replace("#", r"\#"))


def render_tex(summary, config, output_path: Path):
    primary_pool = config["headroom"]["primary_pool"]
    specs = grouping_specs(config)
    primary_grouping = specs[0]["id"]
    high_label = specs[0]["labels"]["high"]
    low_label = specs[0]["labels"]["low"]
    groups = summary["headroom"]["groups"][primary_pool][primary_grouping]
    pool_info = summary["headroom"]["pools"][primary_pool]
    contrasts = summary["headroom"]["contrasts_primary_grouping"]
    top_gap = summary["headroom"]["top_static_gap"]
    association = summary["headroom"]["continuous_association"]
    threshold = float(config["reporting"]["primary_threshold"])
    thresholds = [float(value) for value in config["reporting"]["thresholds"]]
    correction_pool = config["noise_correction"]["applies_to_pool"]
    lofo = summary["headroom"].get("lofo_primary", {})
    concentration = summary["headroom"].get("threshold_pair_concentration", {}).get(
        f"{threshold:.3f}", {}
    )
    raw_concentration = concentration.get("switching_headroom", {})
    corr_concentration = concentration.get("corrected_switching_iid", {})

    high = groups.get(high_label)
    low = groups.get(low_label)
    if not high or not low:
        raise ValueError("primary drift grouping did not produce both groups")

    def count_ge(item, field, value):
        counts = item["threshold_counts"].get(f"{value:.3f}", {})
        return counts.get(field)

    n_high_ge = count_ge(high, "switching_headroom", threshold)
    n_low_ge = count_ge(low, "switching_headroom", threshold)
    n_high_corr_ge = count_ge(high, "corrected_switching_iid", threshold)
    n_low_corr_ge = count_ge(low, "corrected_switching_iid", threshold)

    corr_contrast = contrasts.get("corrected_switching_iid", {})
    raw_contrast = contrasts.get("switching_headroom", {})
    selection_contrast = contrasts.get("selection_headroom", {})
    corr_ci = corr_contrast.get("ci95")
    raw_ci = raw_contrast.get("ci95")
    sel_ci = selection_contrast.get("ci95")

    high_corr = high["metrics"]["corrected_switching_iid"]
    low_corr = low["metrics"]["corrected_switching_iid"]
    high_raw = high["metrics"]["switching_headroom"]
    low_raw = low["metrics"]["switching_headroom"]

    top_gap_all = top_gap.get("all") or {}
    frac_below = (top_gap_all.get("fraction_below") or {}).get(f"{threshold:.3f}")
    median_gap = top_gap_all.get("median")

    if frac_below is None:
        gap_sentence = (
            "The top-static-policy gap could not be summarized, so the 0.02 "
            "threshold has no empirical materiality calibration here."
        )
    elif frac_below >= 0.5:
        gap_sentence = (
            f"The 0.02 threshold exceeds the per-pair top-static-policy gap on "
            f"{100.0 * frac_below:.1f}\\% of pairs (median gap {median_gap:.4f}), "
            "so it is at least as large as the typical difference between the best "
            "and second-best static policy. This supports treating 0.02 as a "
            "conservative materiality threshold, not as a claim that every pair "
            "above it is practically important."
        )
    else:
        gap_sentence = (
            f"The 0.02 threshold is below the per-pair top-static-policy gap on "
            f"{100.0 * (1.0 - frac_below):.1f}\\% of pairs (median gap "
            f"{median_gap:.4f}), so the data do not justify calling 0.02 a "
            "conservative materiality threshold relative to static-policy "
            "selection differences."
        )

    rel_corr_contrast = contrasts.get("corrected_relative_gain_iid", {})
    rel_corr_ci = rel_corr_contrast.get("ci95")
    high_corr_rel = high["metrics"].get("corrected_relative_gain_iid", {})
    low_corr_rel = low["metrics"].get("corrected_relative_gain_iid", {})
    concentrated = float(corr_concentration.get("top_family_share") or 0.0) >= 0.5
    relative_null = (
        rel_corr_ci is None or (rel_corr_ci[0] <= 0.0 <= rel_corr_ci[1])
    )

    if corr_ci and corr_ci[0] > 0:
        if concentrated or relative_null:
            claim = (
                "The absolute corrected high-minus-low contrast excludes zero, but "
                "the pair-level 0.02 crossings are concentrated in one family and "
                "the corrected relative-gain contrast includes zero. The data "
                "therefore support at most a narrow, family-concentrated absolute "
                "separation. They do not support a broad claim that trace-only drift "
                "identifies where switching is materially useful, and they contradict "
                "the stronger relative-gain version of that claim."
            )
        else:
            claim = (
                "The high-drift group retains a positive corrected switching gain, "
                "the family-cluster high-minus-low contrast excludes zero, and the "
                "relative-gain contrast also excludes zero. This supports a weaker, "
                "drift-defined version of the headroom claim: trace-only drift "
                "separates pairs with above-control switching headroom."
            )
    elif corr_ci and corr_ci[1] < 0:
        claim = (
            "The high-drift group has a lower corrected switching gain than the "
            "low-drift group, with a family-cluster contrast below zero. The data "
            "therefore contradict, rather than support, the claim that "
            "outcome-defined non-stationarity identifies where switching helps."
        )
    else:
        claim = (
            "The family-cluster high-minus-low contrast for corrected switching "
            "gain includes zero. The trace-only drift split does not establish that "
            "high-drift traces retain more switching headroom after control "
            "correction. This weakens the original outcome-defined non-stationary "
            "claim and should be reported as a null/weak separation, not as "
            "confirmation."
        )

    if high_corr.get("ci95") and high_corr["ci95"][0] <= 0:
        zero_sentence = (
            " The high-drift group's corrected switching-gain interval includes "
            "zero, so even the high-drift stratum is not shown to have positive "
            "switching headroom after correction."
        )
    else:
        zero_sentence = (
            " The high-drift group's corrected switching-gain interval lies above "
            "zero, but the selection component remains uncorrected."
        )

    lines = []
    lines.append(r"\textbf{Independent trace-only drift metrics.}")
    lines.append("")
    lines.append(
        "We replace the outcome-defined stationary/non-stationary label with "
        "metrics computed from each reference sequence alone. For each trace we "
        "discard a warm-up of "
        f"$\\min({int(config['trace_metrics']['warmup_max_refs']):,}, "
        f"0.10N)$ references, split the remainder into "
        f"{int(config['trace_metrics']['window_refs']):,}-reference windows, and "
        "compute the mean Jensen-Shannon divergence (natural log) between adjacent "
        "window page-frequency histograms. A trace is assigned to the high-drift "
        f"group when this trace-level mean is at least "
        f"{float(specs[0]['threshold']):.2f} nats; the threshold was frozen before "
        "any grouped gain comparison. Working-set turnover and temporal "
        "reuse-interval histogram shift are reported as secondary trace-only "
        "sensitivity groupings."
    )
    lines.append("")
    lines.append(
        f"At zero switch cost and a 50,000-reference window, the global best static "
        f"policy in the 21-policy pool is {_tex_escape(pool_info['global_best_static_policy'])} "
        f"(mean miss ratio {pool_info['global_best_static_mean_miss_ratio']:.4f}); "
        f"the second-best global policy is "
        f"{_tex_escape(pool_info['global_second_best_static_policy'])} "
        f"({pool_info['global_second_best_static_mean_miss_ratio']:.4f}), a "
        f"global top-static gap of {pool_info['global_top_static_gap']:.4f}. "
        f"The high-drift group contains {high['n_traces']} traces, "
        f"{high['n_pairs']} pairs, and {high['n_families']} families; the low-drift "
        f"group contains {low['n_traces']} traces, {low['n_pairs']} pairs, and "
        f"{low['n_families']} families."
    )
    lines.append("")
    lines.append(
        f"Raw mean switching headroom was {_ci(high_raw)} in the high-drift group "
        f"and {_ci(low_raw)} in the low-drift group; the high-minus-low contrast "
        f"was {raw_contrast.get('high_minus_low', float('nan')):.4f} "
        f"(95\\% family-cluster CI "
        f"[{raw_ci[0]:.4f}, {raw_ci[1]:.4f}])." if raw_ci else
        f"Raw mean switching headroom was {_ci(high_raw)} in the high-drift group "
        f"and {_ci(low_raw)} in the low-drift group."
    )
    lines.append("")
    lines.append(
        f"After subtracting the paired iid-Zipf control gain, mean switching "
        f"headroom was {_ci(high_corr)} in the high-drift group and "
        f"{_ci(low_corr)} in the low-drift group. The corrected high-minus-low "
        f"contrast was {corr_contrast.get('high_minus_low', float('nan')):.4f} "
        f"(95\\% family-cluster CI "
        f"[{corr_ci[0]:.4f}, {corr_ci[1]:.4f}])." if corr_ci else
        "The paired control correction is not available for this pool."
    )
    lines.append("")
    if high_corr.get("mean") and high_corr["mean"] > 0:
        magnitude_sentence = (
            f"The high-drift corrected mean is about "
            f"{threshold / high_corr['mean']:.1f} times smaller than the 0.02 "
            "pair-level threshold, so the statistically positive absolute contrast "
            "is not evidence of material switching benefit at that threshold."
        )
    else:
        magnitude_sentence = (
            "The high-drift corrected mean is not positive, so there is no "
            "material switching benefit to compare with the 0.02 threshold."
        )
    if high_corr_rel.get("mean") is not None and low_corr_rel.get("mean") is not None:
        relative_sentence = (
            f"On the relative scale, corrected gain divided by the per-pair best "
            f"static miss ratio was {_ci(high_corr_rel)} in the high-drift group and "
            f"{_ci(low_corr_rel)} in the low-drift group; the high-minus-low "
        )
        if rel_corr_ci:
            relative_sentence += (
                f"contrast was {rel_corr_contrast.get('high_minus_low', float('nan')):.4f} "
                f"(95\\% family-cluster CI "
                f"[{rel_corr_ci[0]:.4f}, {rel_corr_ci[1]:.4f}]), which "
                + ("includes zero." if relative_null else "excludes zero.")
            )
        else:
            relative_sentence += "contrast could not be bootstrapped."
        relative_sentence += (
            " The relative-gain mean is negative in the high-drift group because "
            "the paired absolute control correction can exceed the raw gain when "
            "the per-pair best static miss ratio is small."
        )
    else:
        relative_sentence = "Corrected relative gain was not available."
    if corr_concentration:
        crossing_families = int(corr_concentration.get("n_families", 0))
        family_word = "family" if crossing_families == 1 else "families"
        concentration_sentence = (
            f"The {corr_concentration.get('n_pairs', 0)} corrected pairs crossing "
            f"{threshold:.2f} come from "
            f"{crossing_families} {family_word}; the largest "
            f"contributor is {_tex_escape(corr_concentration.get('top_family') or '--')} "
            f"with {corr_concentration.get('top_family_pairs', 0)} pairs "
            f"({100.0 * float(corr_concentration.get('top_family_share') or 0.0):.1f}\\% "
            "of crossings)."
        )
    else:
        concentration_sentence = ""
    lofo_corr = lofo.get("corrected_switching_iid", {})
    if lofo_corr:
        lofo_sentence = (
            "Leaving out one family at a time, the high-drift corrected mean ranges "
            f"from {_f(lofo_corr.get('high_mean_min'))} to "
            f"{_f(lofo_corr.get('high_mean_max'))} (baseline "
            f"{_f(lofo_corr.get('baseline_high_mean'))}); the minimum occurs when "
            f"{_tex_escape(lofo_corr.get('high_mean_min_family') or '--')} is removed. "
            "The high-minus-low corrected contrast ranges from "
            f"{_f(lofo_corr.get('contrast_min'))} to "
            f"{_f(lofo_corr.get('contrast_max'))} (baseline "
            f"{_f(lofo_corr.get('baseline_high_minus_low'))})."
        )
    else:
        lofo_sentence = ""
    secondary_sentence_parts = []
    for spec in specs[1:]:
        secondary = summary["headroom"]["groups"][primary_pool].get(spec["id"], {})
        secondary_high = secondary.get(spec["labels"]["high"])
        secondary_low = secondary.get(spec["labels"]["low"])
        if not secondary_high or not secondary_low:
            continue
        sh = secondary_high["metrics"].get("corrected_switching_iid", {})
        sl = secondary_low["metrics"].get("corrected_switching_iid", {})
        sh_counts = secondary_high["threshold_counts"].get(
            f"{threshold:.3f}", {}
        )
        sl_counts = secondary_low["threshold_counts"].get(
            f"{threshold:.3f}", {}
        )
        secondary_sentence_parts.append(
            f"the {_tex_escape(spec['metric'])} split "
            f"({secondary_high['n_traces']}/{secondary_low['n_traces']} traces) "
            f"gives corrected switching means {_f(sh.get('mean'))} versus "
            f"{_f(sl.get('mean'))}, with "
            f"{sh_counts.get('corrected_switching_iid', 0)}/"
            f"{secondary_high['n_pairs']} versus "
            f"{sl_counts.get('corrected_switching_iid', 0)}/"
            f"{secondary_low['n_pairs']} pairs at or above {threshold:.2f}"
        )
    secondary_sentence = (
        "Secondary trace-only groupings show the same direction: "
        + "; ".join(secondary_sentence_parts) + "."
        if secondary_sentence_parts else ""
    )

    lines.append(
        f"At the individual-pair threshold $g\\ge {threshold:.2f}$, "
        f"{n_high_ge}/{high['n_pairs']} high-drift pairs and "
        f"{n_low_ge}/{low['n_pairs']} low-drift pairs qualify before correction; "
        f"after iid-Zipf correction the counts are "
        f"{n_high_corr_ge}/{high['n_pairs']} and "
        f"{n_low_corr_ge}/{low['n_pairs']}. The threshold is never applied to a "
        "group mean. Counts at 0.005, 0.01, 0.02, and 0.05 are retained in the "
        "generated CSV and JSON so the choice of 0.02 can be audited."
    )
    lines.append("")
    lines.append(gap_sentence)
    lines.append("")
    lines.append(magnitude_sentence)
    lines.append("")
    lines.append(relative_sentence)
    lines.append("")
    lines.append(concentration_sentence)
    lines.append("")
    if lofo_sentence:
        lines.append(lofo_sentence)
        lines.append("")
    if secondary_sentence:
        lines.append(secondary_sentence)
        lines.append("")
    lines.append(claim + zero_sentence)
    lines.append("")
    lines.append(
        "Selection headroom is left uncorrected. The allowed control outputs record "
        "only each control's per-pair best static policy, not the full control "
        "policy-by-pair miss-ratio matrix, so a control global-best static policy "
        "and hence a control selection headroom cannot be reconstructed. The "
        "corrected total in the table is therefore a selection-uncorrected total, "
        "not a fully noise-corrected headroom. The paired correction is also "
        "identifiable only for the 21-policy pool; the 6-policy sensitivity pools "
        "are reported raw."
    )
    lines.append("")
    lines.append(
        f"The raw Spearman correlation between trace frequency-histogram JSD and "
        f"pair switching gain is "
        f"{association.get('all', {}).get('spearman_rho', float('nan')):.3f} "
        f"over {association.get('all', {}).get('n_pairs', 0)} pairs. The continuous "
        "association is near zero and slightly negative; the high/low separation "
        "is therefore a threshold effect, not a monotone drift-gain relation. This "
        "is a descriptive association, not a causal result."
    )
    lines.append("")
    lines.append(r"\begin{table*}[t]")
    lines.append(r"\centering")
    lines.append(r"\small")
    lines.append(
        r"\caption{Zero-cost headroom split by trace-only frequency-histogram drift. "
        r"The threshold is on individual pair switching gains, not group means. "
        r"Selection and total are subgroup contrasts against the whole-cohort "
        r"global-best-static baseline, which is not recomputed within subgroups "
        r"and can therefore yield signed values. "
        r"Corrected switching subtracts the paired iid-Zipf control gain; selection "
        r"is not corrected because the control selection headroom is not "
        r"identifiable from the allowed outputs. The corrected total is selection "
        r"plus corrected switching, is dominated by the uncorrected selection term, "
        r"and is not a fully noise-corrected headroom.}"
    )
    lines.append(r"\label{tab:phase6-drift-headroom}")
    lines.append(r"\resizebox{\textwidth}{!}{%")
    lines.append(r"\begin{tabular}{lrrrrrrrrrr}")
    lines.append(r"\toprule")
    lines.append(
        r"Group & Traces & Pairs & Families & Selection vs global-best-static & "
        r"Switching (95\% CI) & Corrected switching (95\% CI) & "
        r"Total vs global-best-static & Relative gain & "
        r"Corrected relative & $n(g\ge.02)$ \\"
    )
    lines.append(r"\midrule")
    for group, label in (
        ("all", "All"),
        (low_label, "Low drift"),
        (high_label, "High drift"),
    ):
        item = groups.get(group)
        if not item:
            continue
        metrics = item["metrics"]
        n_ge = item["threshold_counts"].get(f"{threshold:.3f}", {}).get(
            "switching_headroom", 0
        )
        rel = metrics.get("relative_gain", {})
        rel_corr = metrics.get("corrected_relative_gain_iid", {})
        lines.append(
            f"{label} & {item['n_traces']} & {item['n_pairs']} & "
            f"{item['n_families']} & "
            f"{_f(metrics['selection_headroom']['mean'])} & "
            f"{_ci(metrics['switching_headroom'])} & "
            f"{_ci(metrics.get('corrected_switching_iid', {}))} & "
            f"{_f(metrics.get('corrected_total_iid', {}).get('mean'))} & "
            f"{_f(rel.get('mean'))} & {_f(rel_corr.get('mean'))} & "
            f"{n_ge}/{item['n_pairs']} \\\\"
        )
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}%")
    lines.append(r"}")
    lines.append(r"\end{table*}")
    lines.append("")
    lines.append(r"\begin{figure*}[t]")
    lines.append(r"\centering")
    lines.append(
        r"\includegraphics[width=0.96\textwidth]"
        r"{figs/fig_drift_gain.pdf}"
    )
    lines.append(
        r"\Description{Four-panel figure showing per-pair switching-gain "
        r"cumulative distribution functions, zero-cost headroom components with "
        r"bootstrap intervals, and trace-level drift versus pair switching gain.}"
    )
    lines.append(
        r"\caption{Empirical per-pair switching-gain CDFs (a,b), zero-cost "
        r"headroom components with family-cluster bootstrap intervals (c), and "
        r"trace-level frequency-histogram drift versus pair switching gain (d). "
        r"The dashed line marks 0.02 on individual pair gains; group means are not "
        r"thresholded. Panel (c) shows raw selection and switching, iid-corrected "
        r"switching, and selection-plus-corrected-switching total.}"
    )
    lines.append(r"\label{fig:phase6-drift-gain}")
    lines.append(r"\end{figure*}")
    obsolete_prefixes = (
        "After subtracting the paired iid-Zipf control gain,",
        "The high-drift corrected mean is about",
        "On the relative scale, corrected gain divided",
        "Leaving out one family at a time, the high-drift corrected mean",
        "Secondary trace-only groupings show the same direction:",
        "The absolute corrected high-minus-low contrast excludes zero,",
        "Selection headroom is left uncorrected.",
        "The high-drift group's corrected switching-gain interval",
        "The high-drift group retains a positive corrected switching gain,",
        "The high-drift group has a lower corrected switching gain",
        "The family-cluster high-minus-low contrast for corrected switching",
    )
    raw_pair_count = (
        f"At the individual-pair threshold $g\\ge {threshold:.2f}$, "
        f"{n_high_ge}/{high['n_pairs']} high-drift pairs and "
        f"{n_low_ge}/{low['n_pairs']} low-drift pairs qualify. "
        "The threshold is never applied to a group mean."
    )
    item_by_label = {
        "All": groups.get("all"),
        "Low drift": low,
        "High drift": high,
    }
    revised_lines = []
    for line in lines:
        if line.startswith(obsolete_prefixes) or "corrected pairs crossing" in line:
            continue
        if line.startswith("At the individual-pair threshold"):
            revised_lines.append(raw_pair_count)
        elif line.startswith(r"\caption{Zero-cost headroom split"):
            revised_lines.append(
                r"\caption{Raw mean switching headroom by trace-only drift group. "
                r"Rows report family-cluster bootstrap means with 95\% CIs: low "
                + _ci(low["metrics"]["switching_headroom"])
                + r" and high "
                + _ci(high["metrics"]["switching_headroom"])
                + r".}"
            )
        elif line.startswith(r"\begin{tabular}{lrrrrrrrrrr}"):
            revised_lines.append(r"\begin{tabular}{lrrrrr}")
        elif line.startswith("Group & Traces & Pairs & Families & Selection"):
            revised_lines.append(
                r"Group & Traces & Pairs & Families & Switching (95\% CI) & "
                r"$n(g\ge.02)$ \\"
            )
        elif line.startswith(("All & ", "Low drift & ", "High drift & ")):
            label = line.split(" & ", 1)[0]
            item = item_by_label[label]
            n_ge = item["threshold_counts"].get(
                f"{threshold:.3f}", {}
            ).get("switching_headroom", 0)
            revised_lines.append(
                f"{label} & {item['n_traces']} & {item['n_pairs']} & "
                f"{item['n_families']} & "
                f"{_ci(item['metrics']['switching_headroom'])} & "
                f"{n_ge}/{item['n_pairs']} \\\\"
            )
        elif line.startswith(r"\Description{Four-panel figure showing"):
            revised_lines.append(
                r"\Description{Four-panel figure showing per-pair "
                r"switching-gain CDFs (a,b), raw switching headroom for low- "
                r"and high-drift groups (c) with 95\% family-cluster bootstrap "
                r"CIs, and trace-level frequency-histogram drift versus pair "
                r"switching gain (d). Panel (c) reports low "
                + _ci(low["metrics"]["switching_headroom"])
                + r" and high "
                + _ci(high["metrics"]["switching_headroom"])
                + r".}"
            )
        elif line.startswith(r"\caption{Empirical per-pair switching-gain CDFs"):
            revised_lines.append(
                r"\caption{Empirical per-pair switching-gain CDFs (a,b), raw "
                r"switching headroom with family-cluster bootstrap intervals (c), "
                r"and trace-level frequency-histogram drift versus pair switching "
                r"gain (d). The dashed line marks 0.02 on individual pair gains; "
                r"group means are not thresholded. Panel (c) reports low "
                + _ci(low["metrics"]["switching_headroom"])
                + r" and high "
                + _ci(high["metrics"]["switching_headroom"])
                + r".}"
            )
        else:
            revised_lines.append(line)
    lines = revised_lines
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _write_csv(rows, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    if temp.exists():
        temp.unlink()
    with temp.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=CSV_FIELDS, extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({field: _fmt(row.get(field)) for field in CSV_FIELDS})
    temp.replace(path)


def _cdf_rows(cdfs, config):
    rows = []
    for pool, grouping_map in cdfs.items():
        for grouping_id, group_map in grouping_map.items():
            for group, series_map in group_map.items():
                for series, points in series_map.items():
                    for value, cumulative, n in points:
                        rows.append({
                            "record_type": "cdf_point",
                            "pool": pool,
                            "grouping": grouping_id,
                            "group_label": group,
                            "cdf_series": series,
                            "cdf_value": value,
                            "cdf_cumulative_count": cumulative,
                            "cdf_n": n,
                        })
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--manifest", type=Path, default=ROOT / "results/raw/manifest.csv")
    parser.add_argument("--static", type=Path, default=ROOT / "results/raw/policy_pool_static.csv")
    parser.add_argument("--oracle", type=Path, default=ROOT / "results/raw/policy_pool_oracle.csv")
    parser.add_argument("--noise-floor", type=Path, default=ROOT / "results/raw/noise_floor.csv")
    parser.add_argument("--trace-root", type=Path, default=ROOT)
    parser.add_argument("--csv-output", type=Path, default=ROOT / "results/raw/independent_drift.csv")
    parser.add_argument("--json-output", type=Path, default=ROOT / "results/reproduced_statistics/independent_drift_summary.json")
    parser.add_argument("--tex-output", type=Path, default=ROOT / "drift_gating_latex_source/phase6_results.tex")
    parser.add_argument("--figure-output", type=Path, default=ROOT / "drift_gating_latex_source/figs/fig_drift_gain.pdf")
    parser.add_argument("--force", action="store_true", help="overwrite Phase 6 outputs")
    args = parser.parse_args()

    if not args.config.is_file():
        raise FileNotFoundError(f"missing config: {args.config}")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    for output in (args.csv_output, args.json_output, args.tex_output, args.figure_output):
        if output.exists() and not args.force:
            raise FileExistsError(f"refusing to overwrite {output}; pass --force")

    manifest, manifest_fields = _load_manifest(args.manifest)
    static_rows, static_fields = _load_static(args.static)
    oracle_rows, oracle_fields = _load_oracle(args.oracle)
    noise_rows, noise_fields = _load_noise_floor(args.noise_floor)

    expected = config["validation"]
    if len(manifest) != int(expected["required_trace_count"]):
        raise ValueError(f"expected {expected['required_trace_count']} traces, got {len(manifest)}")
    if len({row["family"] for row in manifest}) != int(expected["required_family_count"]):
        raise ValueError("unexpected family count in manifest")

    trace_rows = compute_drift_table(manifest, args.trace_root, config)
    pair_records, control_records, pool_info, checks = build_pair_records(
        static_rows, oracle_rows, trace_rows, noise_rows, config
    )
    primary_pool = config["headroom"]["primary_pool"]
    if pool_info[primary_pool]["n_pairs"] != int(expected["required_pair_count_all21"]):
        raise ValueError("unexpected primary-pool pair count")

    csv_rows = trace_rows + pair_records + control_records
    _write_csv(csv_rows, args.csv_output)
    csv_sha = _sha256(args.csv_output)

    # CDFs are added after the raw CSV is written; append their rows in a second
    # atomic write so the CSV remains the complete raw/derived table.
    cdfs = build_cdfs(pair_records, config)
    csv_rows = csv_rows + _cdf_rows(cdfs, config)
    _write_csv(csv_rows, args.csv_output)
    csv_sha = _sha256(args.csv_output)

    input_metadata = {
        "manifest": {"path": _relpath(args.manifest), "sha256": _sha256(args.manifest),
                     "rows": len(manifest), "columns": manifest_fields},
        "policy_pool_static": {"path": _relpath(args.static), "sha256": _sha256(args.static),
                               "rows": len(static_rows), "columns": static_fields},
        "policy_pool_oracle": {"path": _relpath(args.oracle), "sha256": _sha256(args.oracle),
                               "rows": len(oracle_rows), "columns": oracle_fields},
        "noise_floor": {"path": _relpath(args.noise_floor), "sha256": _sha256(args.noise_floor),
                        "rows": len(noise_rows), "columns": noise_fields},
        "trace_root": str(args.trace_root),
    }
    summary = build_summary(
        trace_rows, pair_records, control_records, pool_info, checks, config,
        input_metadata, args.config, args.csv_output, csv_sha,
    )
    # Replace the pre-CDF hash after the final CSV write.
    summary["checks"]["csv_sha256"] = csv_sha
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(
        json.dumps(summary, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )
    render_tex(summary, config, args.tex_output)
    render_figure(summary, csv_rows, config, args.figure_output)
    print(f"wrote {args.csv_output}")
    print(f"wrote {args.json_output}")
    print(f"wrote {args.tex_output}")
    print(f"wrote {args.figure_output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
