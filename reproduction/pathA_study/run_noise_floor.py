#!/usr/bin/env python3
"""Run iid, support-matched Zipf, and block-shuffled controls for the switching oracle."""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CONFIG_PATH = ROOT / "configs" / "noise_floor.json"
DEFAULT_OUTPUT = ROOT / "results" / "raw" / "noise_floor.csv"
SIMULATOR = ROOT / "src" / "pathA_sim"
OBSERVATION_FIELDS = [
    "record_type", "control_type", "control_id", "trace", "family", "source",
    "cap_frac", "C", "wss", "control_wss", "window", "nwin", "cost_frac", "switch_cost",
    "best_static", "best_static_miss_ratio", "s3fifo_miss_ratio",
    "oracle_objective_ratio", "net_gain_vs_best",
    "alpha", "control_gain_mean", "noise_corrected_gain",
    "bootstrap_ci_low", "bootstrap_ci_high", "family_count",
    "mean_gain", "p90_gain", "max_gain", "n_pairs",
    "threshold_1", "threshold_2", "threshold_3",
    "count_ge_0_005", "count_ge_0_01", "count_ge_0_02",
    "real_family_macro_mean", "control_family_macro_mean",
    "noise_corrected_family_macro_mean",
    "correction_panel", "control_gain_mean_support_matched",
    "noise_corrected_gain_support_matched",
    "bootstrap_ci_low_support_matched", "bootstrap_ci_high_support_matched",
    "mean_control_wss", "median_control_wss", "p10_control_wss",
    "p90_control_wss", "n_controls",
]


def _stable_seed(seed, *parts):
    digest = hashlib.sha256("|".join(map(str, (seed, *parts))).encode()).digest()
    return int.from_bytes(digest[:8], "little")


def generate_stationary_control(length, wss, exponent, seed):
    """Draw an exact-length iid Zipf trace over the real trace's support domain."""
    if length < wss or wss < 1:
        raise ValueError(f"cannot make length={length}, wss={wss} Zipf control")
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, wss + 1, dtype=np.float64)
    probabilities = np.power(ranks, -float(exponent))
    probabilities /= probabilities.sum()
    return rng.choice(wss, size=length, p=probabilities).astype(np.uint32)


def generate_support_matched_control(length, wss, exponent, seed):
    """Make an exact-support Zipf surrogate by forcing one occurrence per rank."""
    if length < wss or wss < 1:
        raise ValueError(f"cannot make length={length}, wss={wss} support-matched control")
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, wss + 1, dtype=np.float64)
    probabilities = np.power(ranks, -float(exponent))
    probabilities /= probabilities.sum()
    refs = np.empty(length, dtype=np.uint32)
    refs[:wss] = np.arange(wss, dtype=np.uint32)
    if length > wss:
        refs[wss:] = rng.choice(wss, size=length - wss, p=probabilities).astype(np.uint32)
    rng.shuffle(refs)
    return refs


def shuffle_control(refs, block_size, kind, seed):
    """Shuffle complete evaluation blocks or their references, preserving warmup."""
    if kind not in {"window_order_shuffle", "within_block_shuffle"}:
        raise ValueError(f"unsupported shuffle control: {kind}")
    if block_size < 1:
        raise ValueError("block size must be positive")
    out = refs.copy()
    warm = min(100000, len(refs) // 10)
    n_blocks = (len(refs) - warm) // block_size
    if n_blocks < 1:
        raise ValueError(f"trace too short for {block_size}-reference shuffle blocks")
    block_end = warm + n_blocks * block_size
    blocks = out[warm:block_end].reshape(n_blocks, block_size)
    rng = np.random.default_rng(seed)
    if kind == "window_order_shuffle":
        blocks[:] = blocks[rng.permutation(n_blocks)]
    else:
        for block in blocks:
            rng.shuffle(block)
    return out


def _run_job(job):
    control, trace_path, output_dir, tmp_root, windows = job
    label, family, source, cap_frac, cap, np_size, control_type, control_id, exponent, seed = control
    rng_seed = int(seed)
    original = np.fromfile(trace_path, dtype="<u4")
    if original.size == 0:
        raise ValueError(f"empty source trace: {trace_path}")
    if control_type == "real":
        refs = original
    elif control_type == "iid_zipf":
        refs = generate_stationary_control(len(original), len(np.unique(original)), exponent, rng_seed)
    elif control_type == "support_matched_zipf":
        refs = generate_support_matched_control(
            len(original), len(np.unique(original)), exponent, rng_seed
        )
    else:
        refs = shuffle_control(
            original,
            int(json.loads(CONFIG_PATH.read_text())["shuffle_block_size"]),
            control_type,
            rng_seed,
        )
    expected_wss = len(np.unique(original))
    control_wss = len(np.unique(refs))
    if len(refs) != len(original):
        raise AssertionError(f"control changed trace length: {control_id}")
    if control_type in {"window_order_shuffle", "within_block_shuffle"} and control_wss != expected_wss:
        raise AssertionError(f"shuffle changed WSS: {control_id}")

    safe_id = hashlib.sha256(
        f"{control_type}|{control_id}|{cap_frac}|{cap}".encode()
    ).hexdigest()[:16]
    trace_out = Path(tmp_root) / f"{safe_id}.bin"
    refs.tofile(trace_out)
    with tempfile.TemporaryDirectory(prefix="noise_floor_", dir=tmp_root) as td:
        prefix = Path(td) / "oracle"
        command = [
            str(SIMULATOR), "--mode", "multifinesweep",
            "--windows", ",".join(map(str, windows)),
            "--trace", str(trace_out),
            "--label", f"nf_{safe_id}", "--family", family, "--source", source,
            "--cap-frac", cap_frac, "--C", str(cap), "--np", str(np_size),
            "--out-prefix", str(prefix),
        ]
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode:
            raise RuntimeError(
                f"oracle failed for {control_id}, C={cap}: {completed.stderr.strip()}"
            )
        with open(str(prefix) + "_finesweep.csv", newline="") as stream:
            rows = list(csv.DictReader(stream))
    trace_out.unlink()
    for row in rows:
        row["record_type"] = "observation"
        row["control_type"] = control_type
        row["control_id"] = control_id
        row["trace"] = label
        row["wss"] = expected_wss
        row["control_wss"] = control_wss
        row["alpha"] = "" if exponent is None else str(exponent)
    return rows


def _load_config():
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _observation_from_real(row):
    out = {key: "" for key in OBSERVATION_FIELDS}
    out.update({
        "record_type": "observation",
        "control_type": "real",
        "control_id": f"real:{row['trace']}",
        "trace": row["trace"],
        "family": row["family"],
        "source": row["source"],
        "cap_frac": row["cap_frac"],
        "C": row["C"],
        "wss": row["wss"],
        "control_wss": row.get("control_wss", row["wss"]),
        "window": row["window"],
        "nwin": row["nwin"],
        "cost_frac": row["cost_frac"],
        "switch_cost": row["switch_cost"],
        "best_static": row["best_static"],
        "best_static_miss_ratio": row["best_static_miss_ratio"],
        "s3fifo_miss_ratio": row["s3fifo_miss_ratio"],
        "oracle_objective_ratio": row["oracle_objective_ratio"],
        "net_gain_vs_best": row["net_gain_vs_best"],
    })
    return out


def _family_bootstrap_ci(values_by_family, resamples, seed):
    families = sorted(values_by_family)
    if not families:
        raise ValueError("no family clusters available for bootstrap")
    means = np.array([np.mean(values_by_family[f]) for f in families], dtype=float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(families), size=(resamples, len(families)))
    boot = means[draws].mean(axis=1)
    return float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975)), float(means.mean())


def _stats(values):
    arr = np.asarray(values, dtype=float)
    thresholds = (arr >= 0.005, arr >= 0.01, arr >= 0.02)
    return {
        "mean": float(arr.mean()),
        "p90": float(np.quantile(arr, 0.90)),
        "max": float(arr.max()),
        "n_pairs": int(arr.size),
        "count_ge_0_005": int(thresholds[0].sum()),
        "count_ge_0_01": int(thresholds[1].sum()),
        "count_ge_0_02": int(thresholds[2].sum()),
    }


def _write_output(rows, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_output = output.with_name(output.name + ".tmp")
    try:
        with open(temp_output, "x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=OBSERVATION_FIELDS,
                extrasaction="ignore", lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_output, output)
    finally:
        if temp_output.exists():
            temp_output.unlink()


def analyze(real_rows, control_rows, config):
    real_by_key = {}
    for row in real_rows:
        key = (row["trace"], row["cap_frac"], row["window"], row["cost_frac"])
        if key in real_by_key:
            raise ValueError(f"duplicate real row for {key}")
        real_by_key[key] = row

    control_by_key = defaultdict(lambda: defaultdict(list))
    for row in control_rows:
        key = (row["trace"], row["cap_frac"], row["window"], row["cost_frac"])
        control_by_key[key][row["control_type"]].append(float(row["net_gain_vs_best"]))

    panels = {
        "iid_zipf": ("iid_zipf",),
        "support_matched_zipf": ("support_matched_zipf",),
        "iid_zipf_plus_shuffle": (
            "iid_zipf", "window_order_shuffle", "within_block_shuffle",
        ),
        "support_matched_zipf_plus_shuffle": (
            "support_matched_zipf", "window_order_shuffle", "within_block_shuffle",
        ),
    }
    corrected = defaultdict(lambda: defaultdict(list))
    family_real = defaultdict(lambda: defaultdict(list))
    family_control = defaultdict(lambda: defaultdict(list))
    correction_rows = {}
    for key, real in real_by_key.items():
        controls_by_type = control_by_key.get(key, {})
        gain = float(real["net_gain_vs_best"])
        window_size = int(real["window"])
        applicable_panels = {
            panel: kinds for panel, kinds in panels.items()
            if not panel.endswith("_plus_shuffle")
            or window_size >= int(config["shuffle_block_size"])
        }
        for panel, kinds in applicable_panels.items():
            controls = [
                value for kind in kinds for value in controls_by_type.get(kind, [])
            ]
            expected_controls = sum(
                3 if kind in {"iid_zipf", "support_matched_zipf"} else 1
                for kind in kinds
            )
            if len(controls) != expected_controls or not controls:
                raise ValueError(
                    f"invalid {panel} controls paired to {key}: {len(controls)}"
                )
            control_mean = float(np.mean(controls))
            group_key = (panel, real["window"], real["cost_frac"])
            value = gain - control_mean
            corrected[group_key][real["family"]].append(value)
            family_real[group_key][real["family"]].append(gain)
            family_control[group_key][real["family"]].append(control_mean)
            correction_rows[(panel, key)] = {
                "trace": real["trace"], "family": real["family"],
                "cap_frac": real["cap_frac"], "window": real["window"],
                "cost_frac": real["cost_frac"], "real_gain": gain,
                "control_gain_mean": control_mean, "noise_corrected_gain": value,
            }

    rows = []
    thresholds = config["thresholds"]
    control_types = [
        "iid_zipf", "support_matched_zipf",
        "window_order_shuffle", "within_block_shuffle",
    ]
    unique_zipf_controls = {}
    for row in control_rows:
        if row["control_type"] in {"iid_zipf", "support_matched_zipf"}:
            control_key = (row["control_type"], row["control_id"])
            prior = unique_zipf_controls.setdefault(control_key, row)
            if int(prior["control_wss"]) != int(row["control_wss"]):
                raise ValueError(f"inconsistent realized WSS for control {row['control_id']}")
    zipf_by_alpha = defaultdict(list)
    for row in unique_zipf_controls.values():
        zipf_by_alpha[(row["control_type"], row["alpha"])].append(
            int(row["control_wss"])
        )
    for (control_type, alpha), values in sorted(
        zipf_by_alpha.items(), key=lambda item: (item[0][0], float(item[0][1]))
    ):
        support = np.asarray(values, dtype=float)
        rows.append({
            "record_type": "zipf_wss_summary",
            "control_type": control_type,
            "alpha": alpha,
            "mean_control_wss": float(support.mean()),
            "median_control_wss": float(np.median(support)),
            "p10_control_wss": float(np.quantile(support, 0.10)),
            "p90_control_wss": float(np.quantile(support, 0.90)),
            "n_controls": int(support.size),
        })
    for window in config["window_sizes"]:
        for cost_frac in config["switch_cost_fractions"]:
            w, c = str(window), f"{cost_frac:.2f}"
            group_filters = {
                kind: {kind} for kind in control_types
            }
            group_filters.update({
                "pooled_iid_controls": {
                    "iid_zipf", "window_order_shuffle", "within_block_shuffle",
                },
                "pooled_support_matched_controls": {
                    "support_matched_zipf", "window_order_shuffle",
                    "within_block_shuffle",
                },
                "pooled_controls": set(control_types),
            })
            for kind, included_types in group_filters.items():
                selected = [
                    float(row["net_gain_vs_best"]) for row in control_rows
                    if row["window"] == w and row["cost_frac"] == c
                    and row["control_type"] in included_types
                ]
                summary = _stats(selected)
                rows.append({
                    "record_type": "control_summary", "control_type": kind,
                    "window": w, "cost_frac": c, "threshold_1": thresholds[0],
                    "threshold_2": thresholds[1], "threshold_3": thresholds[2],
                    "mean_gain": summary["mean"], "p90_gain": summary["p90"],
                    "max_gain": summary["max"], "n_pairs": summary["n_pairs"],
                    "count_ge_0_005": summary["count_ge_0_005"],
                    "count_ge_0_01": summary["count_ge_0_01"],
                    "count_ge_0_02": summary["count_ge_0_02"],
                })

            for panel in panels:
                group_key = (panel, w, c)
                if group_key not in corrected:
                    continue
                families = corrected[group_key]
                low, high, macro_mean = _family_bootstrap_ci(
                    families, int(config["bootstrap_resamples"]),
                    _stable_seed(config["seed"], "family_bootstrap", panel, w, c),
                )
                corrected_values = [
                    value for family_values in families.values() for value in family_values
                ]
                summary = _stats(corrected_values)
                real_macro = float(np.mean([
                    np.mean(values) for values in family_real[group_key].values()
                ]))
                control_macro = float(np.mean([
                    np.mean(values) for values in family_control[group_key].values()
                ]))
                rows.append({
                    "record_type": "noise_corrected_summary",
                    "control_type": "pooled_controls", "correction_panel": panel,
                    "window": w, "cost_frac": c,
                    "real_family_macro_mean": real_macro,
                    "control_family_macro_mean": control_macro,
                    "noise_corrected_family_macro_mean": macro_mean,
                    "bootstrap_ci_low": low, "bootstrap_ci_high": high,
                    "family_count": len(families),
                    "mean_gain": summary["mean"], "p90_gain": summary["p90"],
                    "max_gain": summary["max"], "n_pairs": summary["n_pairs"],
                    "count_ge_0_005": summary["count_ge_0_005"],
                    "count_ge_0_01": summary["count_ge_0_01"],
                    "count_ge_0_02": summary["count_ge_0_02"],
                })

    # Pair-level real/control observations support independent re-analysis.
    for row in real_rows:
        rows.append(_observation_from_real(row))
    for row in control_rows:
        out = {key: "" for key in OBSERVATION_FIELDS}
        out.update({
            "record_type": "observation", "control_type": row["control_type"],
            "control_id": row["control_id"], "trace": row["trace"],
            "family": row["family"], "source": row["source"],
            "cap_frac": row["cap_frac"], "C": row["C"], "wss": row["wss"],
            "window": row["window"],
            "control_wss": row.get("control_wss", row["wss"]),
            "nwin": row["nwin"], "cost_frac": row["cost_frac"],
            "switch_cost": row["switch_cost"], "best_static": row["best_static"],
            "best_static_miss_ratio": row["best_static_miss_ratio"],
            "s3fifo_miss_ratio": row["s3fifo_miss_ratio"],
            "oracle_objective_ratio": row["oracle_objective_ratio"],
            "net_gain_vs_best": row["net_gain_vs_best"],
        })
        out["alpha"] = row["alpha"]
        rows.append(out)

    correction_map = correction_rows
    summary_map = {
        (row["correction_panel"], row["window"], row["cost_frac"]): row
        for row in rows if row["record_type"] == "noise_corrected_summary"
    }
    for out in rows:
        if out["record_type"] != "observation" or out["control_type"] != "real":
            continue
        key = (out["trace"], out["cap_frac"], out["window"], out["cost_frac"])
        for panel in ("iid_zipf", "support_matched_zipf"):
            pair = correction_map[(panel, key)]
            summary = summary_map[(panel, pair["window"], pair["cost_frac"])]
            if panel == "iid_zipf":
                out["control_gain_mean"] = pair["control_gain_mean"]
                out["noise_corrected_gain"] = pair["noise_corrected_gain"]
                out["bootstrap_ci_low"] = summary["bootstrap_ci_low"]
                out["bootstrap_ci_high"] = summary["bootstrap_ci_high"]
            else:
                out["control_gain_mean_support_matched"] = pair["control_gain_mean"]
                out["noise_corrected_gain_support_matched"] = pair["noise_corrected_gain"]
                out["bootstrap_ci_low_support_matched"] = summary["bootstrap_ci_low"]
                out["bootstrap_ci_high_support_matched"] = summary["bootstrap_ci_high"]
            out["family_count"] = summary["family_count"]
    return rows


def write_paper_assets(rows, config):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Match the manuscript body and the other paper figures: serif text and
    # Type 42 (TrueType) embedding instead of matplotlib's default Type 3 DejaVu.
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

    summary = [r for r in rows if r["record_type"] in {"control_summary", "noise_corrected_summary"}]
    for row in summary:
        for field in (
            "mean_gain", "p90_gain", "max_gain", "real_family_macro_mean",
            "control_family_macro_mean", "noise_corrected_family_macro_mean",
            "bootstrap_ci_low", "bootstrap_ci_high",
        ):
            if row.get(field, "") != "":
                row[field] = float(row[field])
        for field in (
            "n_pairs", "family_count", "count_ge_0_005", "count_ge_0_01",
            "count_ge_0_02",
        ):
            if row.get(field, "") != "":
                row[field] = int(float(row[field]))
    control_summary = {
        (r["control_type"], int(r["window"]), float(r["cost_frac"])): r
        for r in summary if r["record_type"] == "control_summary"
    }
    corrected_summary = {
        (r["correction_panel"], int(r["window"]), float(r["cost_frac"])): r
        for r in summary if r["record_type"] == "noise_corrected_summary"
    }
    control_family_values = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["record_type"] != "observation" or row["control_type"] == "real":
            continue
        key = (
            row["control_type"], int(row["window"]),
            round(float(row["cost_frac"]), 2),
        )
        control_family_values[key][row["family"]].append(
            float(row["net_gain_vs_best"])
        )
    windows = config["window_sizes"]
    costs = config["figure_cost_fractions"]
    control_labels = (
        ("iid_zipf", "iid Zipf"),
        ("support_matched_zipf", "support-matched Zipf"),
        ("window_order_shuffle", "window-order shuffle"),
        ("within_block_shuffle", "within-block shuffle"),
    )
    tex_lines = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\tiny",
        r"\caption{Oracle gain by control type. Each control is summarized separately; the count is observations with per-pair $g\ge .02$ out of $n$. Shuffles preserve original 50,000-reference blocks, so they are not stationary nulls for $W<50{,}000$.}",
        r"\label{tab:noise-floor-controls}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{rr|rrrr|rrrr|rrrr|rrrr}",
        r"\toprule",
        r"$W$ & $\beta$ & \multicolumn{4}{c|}{iid Zipf} & \multicolumn{4}{c|}{Support-matched Zipf} & \multicolumn{4}{c|}{Window-order shuffle} & \multicolumn{4}{c}{Within-block shuffle} \\",
        r" & & Mean & $p_{90}$ & Max & $\ge .02/n$ & Mean & $p_{90}$ & Max & $\ge .02/n$ & Mean & $p_{90}$ & Max & $\ge .02/n$ & Mean & $p_{90}$ & Max & $\ge .02/n$ \\",
        r"\midrule",
    ]
    for w in windows:
        for beta in config["switch_cost_fractions"]:
            values = []
            for kind, _label in control_labels:
                row = control_summary[(kind, int(w), round(float(beta), 2))]
                values.extend([
                    f"{float(row['mean_gain']):.4f}",
                    f"{float(row['p90_gain']):.4f}",
                    f"{float(row['max_gain']):.4f}",
                    f"{row['count_ge_0_02']}/{row['n_pairs']}",
                ])
            tex_lines.append(f"{w:,} & {beta:.2f} & " + " & ".join(values) + r" \\")
    tex_lines += [
        r"\bottomrule", r"\end{tabular}%",
        r"}", r"\end{table*}",
    ]
    (ROOT / "supplement" / "noise_floor_table.tex").write_text(
        "\n".join(tex_lines) + "\n", encoding="utf-8"
    )

    fig, axes = plt.subplots(2, 3, figsize=(11, 6.5), sharex=True, sharey=True)
    for ax, w in zip(axes.flat, windows):
        x = np.asarray(costs, dtype=float)
        real = []
        iid_corrected, matched_corrected = [], []
        control_macro_curves = {kind: [] for kind, _ in control_labels}
        iid_lo, iid_hi, matched_lo, matched_hi = [], [], [], []
        for beta in costs:
            iid = corrected_summary[("iid_zipf", int(w), round(float(beta), 2))]
            matched = corrected_summary[
                ("support_matched_zipf", int(w), round(float(beta), 2))
            ]
            real.append(float(iid["real_family_macro_mean"]))
            iid_corrected.append(float(iid["noise_corrected_family_macro_mean"]))
            matched_corrected.append(float(matched["noise_corrected_family_macro_mean"]))
            iid_lo.append(float(iid["bootstrap_ci_low"]))
            iid_hi.append(float(iid["bootstrap_ci_high"]))
            matched_lo.append(float(matched["bootstrap_ci_low"]))
            matched_hi.append(float(matched["bootstrap_ci_high"]))
            for kind, _label in control_labels:
                family_values = control_family_values[
                    (kind, int(w), round(float(beta), 2))
                ]
                control_macro_curves[kind].append(float(np.mean([
                    np.mean(values) for values in family_values.values()
                ])))
        ax.plot(x, real, marker="o", label="Real traces")
        for kind, label in control_labels:
            ax.plot(
                x, control_macro_curves[kind],
                marker="s", label=label,
            )
        ax.plot(x, iid_corrected, marker="^", label="Corrected (IID controls)")
        ax.plot(x, matched_corrected, marker="v", label="Corrected (matched controls)")
        ax.fill_between(x, iid_lo, iid_hi, alpha=0.12)
        ax.fill_between(x, matched_lo, matched_hi, alpha=0.12)
        ax.axhline(0, color="black", linewidth=0.7)
        ax.axhline(0.02, color="gray", linewidth=0.7, linestyle="--")
        ax.set_title(f"W = {w:,}")
        ax.set_xscale("symlog", linthresh=0.02)
        ax.grid(alpha=0.2)
    axes.flat[-1].set_visible(False)
    axes[1, 0].set_xlabel(r"Switch-cost fraction $\beta$")
    axes[1, 1].set_xlabel(r"Switch-cost fraction $\beta$")
    axes[0, 0].set_ylabel("Miss-ratio gain")
    axes[1, 0].set_ylabel("Miss-ratio gain")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    figure_path = ROOT / "supplement" / "fig_noise_floor.pdf"
    fig.savefig(figure_path, bbox_inches="tight")
    plt.close(fig)
    # the ACM manuscript includes the copy under drift_gating_latex_source/supplement/
    (ROOT / "drift_gating_latex_source" / "supplement").mkdir(parents=True, exist_ok=True)
    (ROOT / "drift_gating_latex_source" / "supplement" / "fig_noise_floor.pdf").write_bytes(figure_path.read_bytes())

    zipf_wss = {
        (r["control_type"], float(r["alpha"])): r
        for r in rows if r["record_type"] == "zipf_wss_summary"
    }
    wss_sentence = (
        " Median realized WSS in the iid Zipf controls was "
        + ", ".join(
            f"{float(zipf_wss[('iid_zipf', alpha)]['median_control_wss']):.0f} at "
            f"$\\alpha={alpha:.1f}$"
            for alpha in sorted(alpha for kind, alpha in zipf_wss if kind == "iid_zipf")
        )
        + "; exact-support controls preserve the real WSS. Capacities use real-trace WSS."
        if zipf_wss else ""
    )
    primary_iid = corrected_summary[("iid_zipf", 50000, 0.0)]
    primary_matched = corrected_summary[("support_matched_zipf", 50000, 0.0)]
    primary_iid_shuffled = corrected_summary[
        ("iid_zipf_plus_shuffle", 50000, 0.0)
    ]
    primary_matched_shuffled = corrected_summary[
        ("support_matched_zipf_plus_shuffle", 50000, 0.0)
    ]
    high_iid = corrected_summary[("iid_zipf", 50000, 1.0)]
    high_matched = corrected_summary[("support_matched_zipf", 50000, 1.0)]
    max_control = max(
        (r for r in rows if r["record_type"] == "observation"
         and r["control_type"] != "real"),
        key=lambda r: float(r["net_gain_vs_best"]),
    )
    max_control_label = dict(control_labels)[max_control["control_type"]]
    iid_5k = control_summary[("iid_zipf", 5000, 0.0)]
    matched_5k = control_summary[("support_matched_zipf", 5000, 0.0)]
    window_shuffle_5k = control_summary[("window_order_shuffle", 5000, 0.0)]
    within_shuffle_5k = control_summary[("within_block_shuffle", 5000, 0.0)]
    real_5k_zero = [
        r for r in rows if r["record_type"] == "observation"
        and r["control_type"] == "real" and int(r["window"]) == 5000
        and float(r["cost_frac"]) == 0.0
        and float(r["cap_frac"]) <= 0.10
    ]
    real_5k_ge_002 = sum(
        float(r["net_gain_vs_best"]) >= 0.02 for r in real_5k_zero
    )
    corrected_results = (
        r"\textbf{Noise-floor controls (primary null: stationary Zipf).} Table~\ref{tab:noise-floor-controls} reports "
        "the four control types separately. We pre-specify the \\emph{stationary Zipf} controls (iid Zipf + "
        "support-matched Zipf) as the primary null because they remove temporal structure without preserving "
        "real $50{,}000$-reference blocks; shuffled controls are reported as a sensitivity because they preserve "
        "block structure and are not stationary nulls when $W<50{,}000$. Below $W=50{,}000$, the primary "
        "correction uses only the three stationary Zipf controls. At $W=50{,}000$ and $\\beta=0$, the real-trace "
        f"family-macro gain was ${primary_iid['real_family_macro_mean']:.4f}$. "
        f"Stationary iid Zipf and support-matched Zipf controls alone leave "
        f"${primary_iid['noise_corrected_family_macro_mean']:.4f}$ and "
        f"${primary_matched['noise_corrected_family_macro_mean']:.4f}$, respectively (primary). "
        "Including the two shuffle controls (sensitivity) changes those estimates to "
        f"${primary_iid_shuffled['noise_corrected_family_macro_mean']:.4f}$ and "
        f"${primary_matched_shuffled['noise_corrected_family_macro_mean']:.4f}$; "
        "this shuffle-inclusive estimate is not summarized as a universal fraction of selection noise. "
        "At $W=5{,}000$ and $\\beta=0$, "
        f"neither stationary control type had observations at $g\\ge .02$ "
        f"({iid_5k['count_ge_0_02']}/{iid_5k['n_pairs']} iid; "
        f"{matched_5k['count_ge_0_02']}/{matched_5k['n_pairs']} support-matched), "
        f"whereas {real_5k_ge_002}/{len(real_5k_zero)} real pairs did. The two "
        f"shuffle types had {window_shuffle_5k['count_ge_0_02']}/"
        f"{window_shuffle_5k['n_pairs']} and {within_shuffle_5k['count_ge_0_02']}/"
        f"{within_shuffle_5k['n_pairs']} such observations; these retain block-level "
        "structure and are reported separately. The largest control observation was "
        f"$g={float(max_control['net_gain_vs_best']):.4f}$ for {max_control_label} "
        f"at $W={int(max_control['window']):,}$, $\\beta={float(max_control['cost_frac']):.2f}$, "
        f"$C={int(max_control['C']):,}$ ({float(max_control['cap_frac']) * 100:.0f}\\% WSS; "
        f"trace {max_control['trace'].replace('_', chr(92) + '_')}). "
        "At $\\beta=1$ and $W=50{,}000$, stationary-control-corrected gains were "
        f"${high_iid['noise_corrected_family_macro_mean']:.6f}$ (iid) and "
        f"${high_matched['noise_corrected_family_macro_mean']:.6f}$ (support-matched). "
        f"{wss_sentence} Corrected gains are shown in "
        "Fig.~\\ref{fig:noise-floor-correction}."
    )
    (ROOT / "drift_gating_latex_source" / "noise_floor_results.tex").write_text(
        "\n".join([
            corrected_results,
            r"\begin{figure*}[t]",
            r"\centering",
            r"\includegraphics[width=0.98\textwidth]{supplement/fig_noise_floor.pdf}",
            r"\Description{Line and bar plots of real-trace family-macro gain, each of the four noise-control types, and gains corrected using stationary Zipf controls; shaded bands are 95 percent bootstrap intervals.}",
            r"\caption{Real-trace family-macro gain, each control type separately, and family-macro gains corrected using stationary Zipf controls. Shading is the 95\% family-cluster bootstrap interval. The dashed line marks $0.02$, which is a threshold on individual pair gains, not on the family-macro means plotted here.}",
            r"\label{fig:noise-floor-correction}",
            r"\end{figure*}",
            r"\input{../supplement/noise_floor_table.tex}",
        ]) + "\n",
        encoding="utf-8",
    )
    method_text = (
        r"\textbf{Noise-floor controls.} For each trace, we generate three stationary "
        r"independent-reference (IRM) Zipf controls ($\alpha\in\{1.1,1.3,1.5\}$) over a rank "
        r"domain equal to the real trace's WSS. We separately generate three support-matched "
        r"Zipf surrogates by forcing one occurrence of every rank, sampling remaining references "
        r"from the Zipf distribution, and shuffling the sequence; these are not iid. Each "
        r"control has the real trace's reference count. Realized WSS for every control is recorded "
        r"as \code{control\_wss}; all capacities remain based on the real trace's WSS. We also "
        r"create two controls from each real trace: "
        r"randomly permuting complete 50,000-reference evaluation blocks, and independently "
        r"permuting references within each such block. The warm-up prefix is retained. A fixed "
        r"seed is derived reproducibly from the configured seed and trace/control identifier. "
        r"Each control and real trace is evaluated with the same 21-policy simulator, capacities "
        r"at 1\%, 5\%, and 10\% WSS, five evaluation-window sizes, and nine switch-cost fractions. "
        r"Noise-corrected gain is computed separately with each stationary Zipf control type. "
        r"At windows of at least 50,000 references, we additionally report a shuffle-inclusive "
        r"correction using the three Zipf replicates and two shared shuffles. At smaller windows, "
        r"shuffles are excluded from correction because the 50,000-reference blocks retain "
        r"within-block structure. We report family-cluster bootstrap confidence intervals over "
        r"the 30 workload families."
    )
    (ROOT / "drift_gating_latex_source" / "noise_floor_method.tex").write_text(
        method_text + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-traces", type=int)
    parser.add_argument("--no-paper-assets", action="store_true")
    parser.add_argument(
        "--combine-runs",
        nargs=2,
        type=Path,
        metavar=("IID_CSV", "SUPPORT_MATCHED_CSV"),
        help="combine archived iid and support-matched control runs without rerunning simulations",
    )
    parser.add_argument(
        "--rebuild-from-existing",
        type=Path,
        help="recompute summary rows and paper assets from an archived CSV's observations",
    )
    parser.add_argument(
        "--assets-from-existing",
        action="store_true",
        help="regenerate LaTeX table, figure, and text from an existing output CSV",
    )
    args = parser.parse_args()
    config = _load_config()
    if args.combine_runs is not None:
        if args.max_traces is not None or args.assets_from_existing or args.rebuild_from_existing:
            parser.error("--combine-runs cannot be combined with other CSV modes")
        if args.output.exists():
            raise FileExistsError(
                f"refusing to overwrite {args.output}; archive it before combining"
            )
        iid_path, matched_path = args.combine_runs
        with open(iid_path, newline="", encoding="utf-8") as stream:
            iid_observations = [
                row for row in csv.DictReader(stream)
                if row["record_type"] == "observation"
            ]
        with open(matched_path, newline="", encoding="utf-8") as stream:
            matched_observations = [
                row for row in csv.DictReader(stream)
                if row["record_type"] == "observation"
            ]
        real_rows = [
            row for row in iid_observations if row["control_type"] == "real"
        ]
        real_wss = {
            (row["trace"], row["cap_frac"]): row["wss"] for row in real_rows
        }
        control_rows = []
        for row in iid_observations:
            if row["control_type"] == "real":
                continue
            row["control_type"] = (
                "iid_zipf" if row["control_type"] == "stationary_zipf"
                else row["control_type"]
            )
            control_rows.append(row)
        for row in matched_observations:
            if row["control_type"] != "stationary_zipf":
                continue
            row["control_type"] = "support_matched_zipf"
            trace_key = (row["trace"], row["cap_frac"])
            row["wss"] = row.get("wss") or real_wss[trace_key]
            row["control_wss"] = real_wss[trace_key]
            control_rows.append(row)
        output_rows = analyze(real_rows, control_rows, config)
        _write_output(output_rows, args.output)
        if not args.no_paper_assets:
            write_paper_assets(output_rows, config)
        print(
            f"combined {args.output}: {len(real_rows)} real observations, "
            f"{len(control_rows)} control observations"
        )
        return 0
    if args.rebuild_from_existing is not None:
        if args.max_traces is not None or args.assets_from_existing:
            parser.error("--rebuild-from-existing cannot be combined with other CSV modes")
        if args.output.exists():
            raise FileExistsError(
                f"refusing to overwrite {args.output}; archive it before rebuilding"
            )
        with open(args.rebuild_from_existing, newline="", encoding="utf-8") as stream:
            observations = [
                row for row in csv.DictReader(stream)
                if row["record_type"] == "observation"
            ]
        real_rows = [row for row in observations if row["control_type"] == "real"]
        control_rows = [row for row in observations if row["control_type"] != "real"]
        output_rows = analyze(real_rows, control_rows, config)
        _write_output(output_rows, args.output)
        if not args.no_paper_assets:
            write_paper_assets(output_rows, config)
        print(
            f"rebuilt {args.output} from {args.rebuild_from_existing}: "
            f"{len(real_rows)} real observations, {len(control_rows)} control observations"
        )
        return 0
    if args.assets_from_existing:
        if args.max_traces is not None:
            parser.error("--assets-from-existing cannot be combined with --max-traces")
        if not args.output.is_file():
            raise FileNotFoundError(f"noise-floor CSV does not exist: {args.output}")
        with open(args.output, newline="", encoding="utf-8") as stream:
            write_paper_assets(list(csv.DictReader(stream)), config)
        print(f"regenerated Phase 1 paper assets from {args.output}")
        return 0
    if args.output.exists():
        raise FileExistsError(
            f"refusing to overwrite {args.output}; choose a new --output path or archive it first"
        )
    if not SIMULATOR.exists():
        raise FileNotFoundError(f"simulator binary is missing: run `make build` ({SIMULATOR})")

    with open(ROOT / "results" / "raw" / "manifest.csv", newline="") as stream:
        manifest = list(csv.DictReader(stream))
    if args.max_traces is not None:
        manifest = manifest[:args.max_traces]
    if not manifest:
        raise ValueError("trace manifest is empty")
    jobs = []
    temp_root = Path(tempfile.mkdtemp(prefix="noise_floor_controls_"))
    try:
        for entry in manifest:
            trace_path = ROOT / entry["path"]
            original = np.fromfile(trace_path, dtype="<u4")
            if original.size != int(entry["refs"]) or np.unique(original).size != int(entry["wss"]):
                raise ValueError(f"manifest length/WSS mismatch: {entry['trace']}")
            control_defs = [("real", "real", None)] + [
                (kind, f"zipf_alpha_{alpha:.1f}", alpha)
                for kind in ("support_matched_zipf", "iid_zipf")
                for alpha in config["stationary_zipf_exponents"]
            ] + [
                ("window_order_shuffle", "window_order_shuffle", None),
                ("within_block_shuffle", "within_block_shuffle", None),
            ]
            for kind, variant, exponent in control_defs:
                control_id = f"{entry['trace']}:{variant}"
                seed = _stable_seed(config["seed"], control_id)
                for capacity in entry["capacities"].split(";"):
                    cap_frac, cap = capacity.split(":")
                    if float(cap_frac) not in config["capacity_fractions"]:
                        continue
                    job_control = (
                        entry["trace"], entry["family"], entry["source"],
                        cap_frac, int(cap), int(entry["np"]), kind, control_id,
                        exponent, seed,
                    )
                    jobs.append((
                        job_control, str(trace_path), None, str(temp_root),
                        config["window_sizes"],
                    ))

        real_rows, control_rows = [], []
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(_run_job, job) for job in jobs]
            for index, future in enumerate(as_completed(futures), start=1):
                result = future.result()
                if result and result[0]["control_type"] == "real":
                    real_rows.extend(result)
                else:
                    control_rows.extend(result)
                if index % 20 == 0 or index == len(futures):
                    print(f"oracle real/control runs: {index}/{len(futures)} jobs")

        expected_real = (
            len(manifest) * len(config["capacity_fractions"])
            * len(config["window_sizes"]) * len(config["switch_cost_fractions"])
        )
        if len(real_rows) != expected_real:
            raise ValueError(f"real sweep incomplete: {len(real_rows)} != {expected_real}")
        for row in real_rows + control_rows:
            if float(row["net_gain_vs_best"]) < -1e-8:
                raise AssertionError(f"oracle gain is negative: {row}")
        output_rows = analyze(real_rows, control_rows, config)
        if not args.no_paper_assets and args.max_traces is None:
            write_paper_assets(output_rows, config)
        _write_output(output_rows, args.output)
    finally:
        import shutil
        shutil.rmtree(temp_root)
    print(
        f"wrote {args.output}: {len(real_rows)} real observations, "
        f"{len(control_rows)} control observations, {len(output_rows)} total rows"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
