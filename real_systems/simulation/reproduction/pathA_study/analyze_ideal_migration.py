#!/usr/bin/env python3
"""Pair ideal-migration outcomes with established lossy and replay baselines."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from run_study import ROOT

RAW = ROOT / "results" / "raw"
CONFIG = ROOT / "configs" / "ideal_migration.json"
OUTPUT = ROOT / "results" / "reproduced_statistics" / "ideal_migration_summary.json"
TABLE = ROOT / "drift_gating_latex_source" / "ideal_migration_results.tex"


def load_csv(path: Path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def pair_key(row):
    return row["trace"], row["cap_frac"], row["C"], row["window"]


def bootstrap_family_ci(deltas, families, repeats, seed):
    by_family = defaultdict(list)
    for delta, family in zip(deltas, families):
        by_family[family].append(delta)
    family_names = sorted(by_family)
    rng = np.random.default_rng(seed)
    estimates = np.empty(repeats)
    for index in range(repeats):
        sampled = rng.choice(family_names, size=len(family_names), replace=True)
        values = [value for family in sampled for value in by_family[family]]
        estimates[index] = np.mean(values)
    return float(np.quantile(estimates, 0.025)), float(np.quantile(estimates, 0.975))


def latex_escape(value):
    return value.replace("_", r"\_")


def main():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    ideal_rows = load_csv(RAW / "ideal_migration.csv")
    live_rows = load_csv(RAW / "live_oracle.csv")
    controller_rows = load_csv(RAW / "controllers.csv")
    live = {(pair_key(row), row["cost_frac"]): row for row in live_rows}
    controllers = {
        (pair_key(row), row["controller"]): row
        for row in controller_rows
        if row["controller"] != "S3-FIFO"
    }
    comparisons = defaultdict(list)
    for row in ideal_rows:
        key = pair_key(row)
        model = row["model"]
        baselines = []
        if model.startswith("DP-"):
            cost_frac = "0.00" if model == "DP-beta0" else "1.00"
            baseline = live.get((key, cost_frac))
            if baseline is None:
                raise ValueError(f"missing live-oracle baseline for {key} {cost_frac}")
            baselines = [
                ("independent-replay", float(baseline["independent_miss_ratio"]),
                 int(baseline["independent_total_miss"]), None,
                 int(baseline["independent_switches"])),
                ("lossy-switchTo", float(baseline["live_miss_ratio"]),
                 int(baseline["live_total_miss"]), None,
                 int(baseline["live_switches"])),
            ]
        else:
            baseline = controllers.get((key, model))
            if baseline is None:
                raise ValueError(f"missing lossy-controller baseline for {key} {model}")
            baselines = [
                ("lossy-switchTo", float(baseline["miss_ratio"]),
                 int(baseline["total_miss"]), float(baseline["ns_per_ref"]),
                 int(baseline["switches"]))
            ]
        for baseline_name, baseline_mr, baseline_misses, baseline_cpu, baseline_switches in baselines:
            comparisons[(model, baseline_name)].append({
                "trace": row["trace"],
                "family": row["family"],
                "ideal_miss_ratio": float(row["miss_ratio"]),
                "ideal_misses": int(row["total_miss"]),
                "ideal_switches": int(row["switches"]),
                "baseline_miss_ratio": baseline_mr,
                "baseline_misses": baseline_misses,
                "baseline_switches": baseline_switches,
                "delta_miss_ratio": float(row["miss_ratio"]) - baseline_mr,
                "cpu_ns_per_ref": float(row["cpu_ns_per_ref"]),
                "baseline_cpu_ns_per_ref": baseline_cpu,
                "rss_delta_bytes": int(row["rss_delta_bytes"]),
                "rss_after_bytes": int(row["rss_after_bytes"]),
            })

    repeats = int(config.get("bootstrap_replicates", 3000))
    seed = int(config["seed"])
    summaries = []
    for (model, baseline_name), observations in sorted(comparisons.items()):
        deltas = np.array([item["delta_miss_ratio"] for item in observations])
        families = [item["family"] for item in observations]
        rss_deltas = np.array([item["rss_delta_bytes"] for item in observations])
        baseline_cpu = [
            item["baseline_cpu_ns_per_ref"]
            for item in observations
            if item["baseline_cpu_ns_per_ref"] is not None
        ]
        ideal_cpu = [item["cpu_ns_per_ref"] for item in observations]
        low, high = bootstrap_family_ci(deltas, families, repeats, seed)
        summaries.append({
            "model": model,
            "comparison": baseline_name,
            "n_pairs": len(observations),
            "n_families": len(set(families)),
            "mean_ideal_miss_ratio": float(np.mean([x["ideal_miss_ratio"] for x in observations])),
            "mean_baseline_miss_ratio": float(np.mean([x["baseline_miss_ratio"] for x in observations])),
            "mean_delta_miss_ratio_ideal_minus_baseline": float(np.mean(deltas)),
            "median_delta_miss_ratio_ideal_minus_baseline": float(np.median(deltas)),
            "pairs_ideal_better": int(np.sum(deltas < -1e-12)),
            "pairs_tied": int(np.sum(np.abs(deltas) <= 1e-12)),
            "pairs_ideal_worse": int(np.sum(deltas > 1e-12)),
            "mean_ideal_switches": float(np.mean([x["ideal_switches"] for x in observations])),
            "mean_baseline_switches": float(np.mean([x["baseline_switches"] for x in observations])),
            "family_bootstrap_95ci_delta": [low, high],
            "mean_cpu_ns_per_ref": float(np.mean(ideal_cpu)),
            "mean_lossy_cpu_ns_per_ref": float(np.mean(baseline_cpu)) if baseline_cpu else None,
            "mean_cpu_overhead_ratio_vs_lossy": (
                float(np.mean([
                    item["cpu_ns_per_ref"] / item["baseline_cpu_ns_per_ref"]
                    for item in observations
                    if item["baseline_cpu_ns_per_ref"] not in (None, 0)
                ]))
                if baseline_cpu else None
            ),
            "median_rss_delta_bytes": float(np.median(rss_deltas)),
            "p90_rss_delta_bytes": float(np.quantile(rss_deltas, 0.90)),
            "max_rss_delta_bytes": int(np.max(rss_deltas)),
            "mean_rss_after_bytes": float(np.mean([x["rss_after_bytes"] for x in observations])),
            "rss_delta_mib": {
                "median": float(np.median(rss_deltas) / (1024 ** 2)),
                "p90": float(np.quantile(rss_deltas, 0.90) / (1024 ** 2)),
                "max": float(np.max(rss_deltas) / (1024 ** 2)),
            },
        })

    summary = {
        "config": str(CONFIG.relative_to(ROOT)),
        "raw_output": "results/raw/ideal_migration.csv",
        "model_semantics": config["state_semantics"],
        "pair_weighting": "equal weight per trace-capacity pair",
        "bootstrap": {
            "method": "resample workload families with replacement, retaining all pairs in sampled families",
            "replicates": repeats,
            "seed": seed,
        },
        "comparisons": summaries,
        "limitations": [
            "Each policy maintains its own independent full-capacity cache; candidates therefore do not share one physical resident set.",
            "RSS deltas are process-level resident-set changes and include allocator/runtime effects; they are descriptive, not isolated per-cache allocations.",
            "CPU time covers candidate-cache work over the full processed prefix, including warmup.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists() or TABLE.exists():
        raise FileExistsError("refusing to overwrite ideal-migration analysis outputs")
    OUTPUT.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    lines = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Idealized parallel-state results. $\Delta$ is idealized miss ratio minus the paired baseline; negative values favor idealized migration. RSS is the process-level change in resident memory, not isolated per-cache allocation. The parallel caches do not share one physical resident set. Rows with baseline \texttt{independent-replay (sanity check)} are implementation sanity checks (zero $\Delta$ by construction), not experimental results.}",
        r"\label{tab:ideal-migration}",
        r"\small",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{llrrrrrr}",
        r"\toprule",
        r"Schedule / controller & Baseline & Ideal MR & $\Delta$ MR [95\% CI] & Better / $n$ & Switches (ideal/base) & CPU ns/ref & RSS $\Delta$ MiB (median/p90/max) \\",
        r"\midrule",
    ]
    for item in summaries:
        model = latex_escape(item["model"])
        baseline = latex_escape(item["comparison"])
        if item["comparison"] == "independent-replay":
            baseline += " (sanity check)"
        lo, hi = item["family_bootstrap_95ci_delta"]
        lines.append(
            f"{model} & {baseline} & {item['mean_ideal_miss_ratio']:.4f} & "
            f"{item['mean_delta_miss_ratio_ideal_minus_baseline']:+.5f} "
            f"[{lo:+.5f}, {hi:+.5f}] & "
            f"{item['pairs_ideal_better']}/{item['n_pairs']} & "
            f"{item['mean_ideal_switches']:.2f}/{item['mean_baseline_switches']:.2f} & "
            f"{item['mean_cpu_ns_per_ref']:.1f} & "
            f"{item['rss_delta_mib']['median']:.1f}/"
            f"{item['rss_delta_mib']['p90']:.1f}/"
            f"{item['rss_delta_mib']['max']:.1f} \\\\"
        )
    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"}",
        r"\end{table*}",
        "",
    ])
    TABLE.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(summaries)} paired comparisons to {OUTPUT} and {TABLE}")


if __name__ == "__main__":
    main()
