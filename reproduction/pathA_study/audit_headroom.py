#!/usr/bin/env python3
"""Canonical T1/T2 audit for the HAP manuscript.

Recomputes, directly from ``results/raw/*.csv``:

* controller accounting (17 prespecified + 4 post hoc: 2 bandit, 2 expert-weighted),
* H2 pair/family deltas, family-cluster CIs, Wilcoxon p-values, Holm m=17/21,
* trigger-family switch counts and effective comparison units,
* the minimum detectable effect implied by the observed family dispersion,
* the pool-matched headroom decomposition,
* corpus-skew controller intervals, and
* independent-replay oracle-gain intervals.

Every interval uses :mod:`headroom_bootstrap`: 3,000 family-cluster
percentile-bootstrap resamples, base seed 20261201, 95% interval.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.stats as stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = ROOT / "results" / "raw"

sys.path.insert(0, str(HERE))
from headroom_bootstrap import cluster_ci, holm  # noqa: E402

# Protocol commit ab5841c lists 17 controllers (PATH_A_STUDY_PROTOCOL.md).
PRIMARY = [
    "ADWIN-high", "ADWIN-low", "ADWIN-med",
    "CUSUM-high", "CUSUM-low", "CUSUM-med",
    "ContShadow", "OracleTrig",
    "PH-high", "PH-low", "PH-med",
    "Periodic-high", "Periodic-low", "Periodic-med",
    "Random-high", "Random-low", "Random-med",
]
# Added after the protocol commit: bandits (2026-12-04) and expert-weighted.
POSTHOC = ["Bandit-EpsGreedy", "Bandit-UCB", "CACHEUS-EW", "LeCaR-EW"]
# Seed-index order used by tost_controllers.py / naive_pair_inference.py and the
# bootstrap seed label used by h2(); both are frozen at the earlier 19+2 layout so
# that regrouping changes only the multiplicity families, never an interval.
SEED_ORDER = [
    "ADWIN-high", "ADWIN-low", "ADWIN-med",
    "Bandit-EpsGreedy", "Bandit-UCB",
    "CUSUM-high", "CUSUM-low", "CUSUM-med",
    "ContShadow", "OracleTrig",
    "PH-high", "PH-low", "PH-med",
    "Periodic-high", "Periodic-low", "Periodic-med",
    "Random-high", "Random-low", "Random-med",
    "CACHEUS-EW", "LeCaR-EW",
]
CI_SEED_LABEL = {n: ("all21" if n.endswith("-EW") else "primary19") for n in SEED_ORDER}
V2 = ["V2-gradual", "V2-gradual-cost", "V2-gradual-cost-persist"]

TRIGGER_FAMILY = {
    "ADWIN": "ADWIN", "Bandit": "Bandit", "CUSUM": "CUSUM",
    "Periodic": "Periodic", "PH": "Page-Hinkley", "Random": "Random",
    "ContShadow": "ContShadow (singleton)",
    "OracleTrig": "OracleTrig (singleton)",
    "LeCaR-EW": "LeCaR-EW (post hoc)",
    "CACHEUS-EW": "CACHEUS-EW (post hoc)",
}


def _controller_family(name: str) -> str:
    for prefix, family in TRIGGER_FAMILY.items():
        if name == prefix or name.startswith(prefix + "-"):
            return family
    raise KeyError(name)


def _rank_biserial(family_values) -> float:
    values = np.asarray(family_values, dtype=float)
    ranks = stats.rankdata(np.abs(values))
    positive = ranks[values > 0].sum()
    negative = ranks[values < 0].sum()
    return float((positive - negative) / max(1e-12, positive + negative))


def h2(ctrl: pd.DataFrame, s3: pd.DataFrame, names, label: str):
    merged = ctrl[ctrl["controller"].isin(names)].merge(
        s3, on=["trace", "cap_frac"], how="inner"
    )
    merged["delta"] = merged["miss_ratio"] - merged["s3_mr"]
    rows = []
    raw_p = []
    for name in names:
        sub = merged[merged["controller"] == name]
        if sub.empty:
            raise SystemExit(f"missing controller {name}")
        clusters = defaultdict(list)
        for _, row in sub.iterrows():
            clusters[row["family"]].append(row["delta"])
        seed_label = CI_SEED_LABEL[name] if label in ("primary17", "posthoc4") else label
        point, low, high = cluster_ci(clusters, ("h2", seed_label, name))
        fam = {
            family: float(np.mean(values)) for family, values in clusters.items()
        }
        fam_values = np.array([fam[f] for f in sorted(fam)])
        try:
            _, pvalue = stats.wilcoxon(
                fam_values, alternative="two-sided", zero_method="wilcox"
            )
            if not np.isfinite(pvalue):
                pvalue = 1.0
        except ValueError:
            pvalue = 1.0
        raw_p.append(float(pvalue))
        rows.append({
            "controller": name,
            "pair_mean": point,
            "ci_low": low,
            "ci_high": high,
            "family_mean": float(fam_values.mean()),
            "p_family": float(pvalue),
            "rank_biserial": _rank_biserial(fam_values),
            "n_zero_families": int((fam_values == 0).sum()),
            "n_families": len(fam_values),
            "switches_mean": float(sub["switches"].mean()),
            "evals_mean": float(sub["shadow_evals"].mean()),
            "ns_per_ref_mean": float(sub["ns_per_ref"].mean()),
            "family": _controller_family(name),
        })
    corrected = holm(raw_p)
    for row, value in zip(rows, corrected):
        row["p_holm"] = float(value)
    return rows


def headroom_split(static: pd.DataFrame, oracle: pd.DataFrame):
    output = {}
    for pool in ("controller6", "modern6", "all21"):
        st = static[static["pool"] == pool]
        orc = oracle[(oracle["pool"] == pool) & (oracle["cost_frac"] == 0)]
        means = st.groupby("policy")["miss_ratio"].mean().sort_values()
        global_policy = str(means.index[0])
        trace_mean = st.groupby(["trace", "policy"])["miss_ratio"].mean().reset_index()
        trace_policy = trace_mean.loc[
            trace_mean.groupby("trace")["miss_ratio"].idxmin()
        ].set_index("trace")["policy"]
        lookup = st.set_index(["trace", "cap_frac", "policy"])["miss_ratio"]
        oracle_map = orc.set_index(["trace", "cap_frac"])[
            "oracle_objective_ratio"
        ]
        pairs = st[["trace", "cap_frac", "family"]].drop_duplicates()
        components = {
            "total": defaultdict(list),
            "global_to_trace": defaultdict(list),
            "trace_to_pair": defaultdict(list),
            "pair_to_oracle": defaultdict(list),
        }
        pair_values = []
        for _, pair in pairs.iterrows():
            trace, cap = pair["trace"], pair["cap_frac"]
            values = {
                policy: lookup.loc[(trace, cap, policy)] for policy in means.index
            }
            global_mr = values[global_policy]
            trace_policy_name = trace_policy[trace]
            trace_mr = values[trace_policy_name]
            pair_policy = min(values, key=values.get)
            pair_mr = values[pair_policy]
            oracle_mr = float(oracle_map.loc[(trace, cap)])
            components["total"][pair["family"]].append(global_mr - oracle_mr)
            components["global_to_trace"][pair["family"]].append(
                global_mr - trace_mr
            )
            components["trace_to_pair"][pair["family"]].append(trace_mr - pair_mr)
            components["pair_to_oracle"][pair["family"]].append(pair_mr - oracle_mr)
            pair_values.append((pair_mr, oracle_mr))
        stats_out = {}
        for name, clusters in components.items():
            point, low, high = cluster_ci(clusters, ("headroom", pool, name))
            stats_out[name] = {"mean": point, "ci_low": low, "ci_high": high}
        total = stats_out["total"]["mean"]
        for name in ("global_to_trace", "trace_to_pair", "pair_to_oracle"):
            stats_out[name]["share_pct"] = 100.0 * stats_out[name]["mean"] / total
        stats_out["global_policy"] = global_policy
        stats_out["global_policy_mean"] = float(means.iloc[0])
        stats_out["n_pairs"] = int(len(pairs))
        stats_out["n_pair_gain_ge_0_02"] = int(
            sum(1 for pair_mr, oracle_mr in pair_values if pair_mr - oracle_mr >= 0.02)
        )
        at_025 = oracle[(oracle["pool"] == pool) & (oracle["cost_frac"] == 0.25)]
        stats_out["switch_headroom_beta_0_25"] = float(
            at_025["gain_vs_per_pair_best"].mean()
        )
        output[pool] = stats_out
    return output


def corpus_skew(ctrl, s3):
    subset_frames = {}
    for label, sources in {
        "all": None,
        "non_kernel": {"real_app_pageref", "fiu_public", "pdl_public"},
        "kernel": {"instrumented_program"},
    }.items():
        frame = ctrl if sources is None else ctrl[ctrl["source"].isin(sources)]
        subset_frames[label] = frame
    output = {}
    for label, frame in subset_frames.items():
        merged = frame.merge(s3, on=["trace", "cap_frac"], how="inner")
        merged["delta"] = merged["s3_mr"] - merged["miss_ratio"]
        rows = {}
        for name in PRIMARY + POSTHOC:
            sub = merged[merged["controller"] == name]
            clusters = defaultdict(list)
            for _, row in sub.iterrows():
                clusters[row["family"]].append(row["delta"])
            point, low, high = cluster_ci(
                clusters, ("corpus_skew", label, name)
            )
            rows[name] = {
                "mean": point,
                "ci_low": low,
                "ci_high": high,
                "n_pairs": int(len(sub)),
                "n_families": int(sub["family"].nunique()),
            }
        output[label] = rows
    return output


def oracle_gain(finesweep):
    frame = finesweep[
        (finesweep["window"] == 50000)
        & (finesweep["cap_frac"].isin([0.01, 0.05, 0.10]))
    ]
    output = {}
    for cost in (0.0, 0.10, 0.50, 1.00):
        sub = frame[np.isclose(frame["cost_frac"], cost)]
        clusters = defaultdict(list)
        for _, row in sub.iterrows():
            clusters[row["family"]].append(row["net_gain_vs_best"])
        point, low, high = cluster_ci(clusters, ("oracle_gain", cost))
        output[f"{cost:.2f}"] = {
            "mean": point,
            "ci_low": low,
            "ci_high": high,
            "n_pairs": int(len(sub)),
        }
    return output


def mde(ctrl, s3, names):
    merged = ctrl[ctrl["controller"].isin(names)].merge(
        s3, on=["trace", "cap_frac"], how="inner"
    )
    merged["delta"] = merged["miss_ratio"] - merged["s3_mr"]
    within_sds = []
    deviations = []
    for name in names:
        sub = merged[merged["controller"] == name]
        family = sub.groupby("family")["delta"].mean()
        within_sds.append(float(family.std(ddof=1)))
        deviations.extend((family - family.mean()).tolist())
    pooled_within = float(np.sqrt(np.mean(np.square(within_sds))))
    pooled_centered = float(np.std(deviations, ddof=1))
    z_alpha = float(stats.norm.ppf(0.975))
    z_power = float(stats.norm.ppf(0.80))
    n = 30
    formula = lambda sd: (z_alpha + z_power) * sd / math.sqrt(n)
    return {
        "within_controller_sd_rms": pooled_within,
        "pooled_centered_sd": pooled_centered,
        "mde_from_within_sd": formula(pooled_within),
        "mde_from_pooled_centered_sd": formula(pooled_centered),
        "z_alpha": z_alpha,
        "z_power": z_power,
        "n_families": n,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, default=None)
    args = parser.parse_args()

    ctrl = pd.read_csv(RAW / "controllers.csv")
    pol = pd.read_csv(RAW / "oracle_policy.csv")
    static = pd.read_csv(RAW / "policy_pool_static.csv")
    oracle = pd.read_csv(RAW / "policy_pool_oracle.csv")
    finesweep = pd.read_csv(RAW / "finesweep.csv")

    controllers = set(ctrl["controller"].unique())
    v2_present = sorted(controllers & set(V2))
    missing = sorted((set(PRIMARY) | set(POSTHOC)) - controllers)
    if missing:
        raise SystemExit(f"missing controllers: {missing}")

    s3 = pol[pol["policy"] == "S3-FIFO"][
        ["trace", "cap_frac", "miss_ratio"]
    ].rename(columns={"miss_ratio": "s3_mr"})

    report = {
        "controller_accounting": {
            "primary_count": len(PRIMARY),
            "posthoc_count": len(POSTHOC),
            "primary": PRIMARY,
            "posthoc": POSTHOC,
            "v2_supplement_only": v2_present,
            "trigger_families": {
                name: _controller_family(name) for name in PRIMARY + POSTHOC
            },
            "n_trigger_families": len({_controller_family(n) for n in PRIMARY}),
            "n_effective_units": len(
                {_controller_family(n) for n in PRIMARY}
            ),
        },
        "h2_primary_17": h2(ctrl, s3, PRIMARY, "primary17"),
        "h2_posthoc_4": h2(ctrl, s3, POSTHOC, "posthoc4"),
        "h2_all_21": h2(ctrl, s3, PRIMARY + POSTHOC, "all21"),
        "headroom_split": headroom_split(static, oracle),
        "corpus_skew": corpus_skew(ctrl, s3),
        "oracle_gain_ci": oracle_gain(finesweep),
        "mde": mde(ctrl, s3, PRIMARY),
    }

    # Family-level switch summary.
    switch_summary = {}
    for family in sorted({_controller_family(n) for n in PRIMARY}):
        members = [n for n in PRIMARY if _controller_family(n) == family]
        values = {
            name: float(ctrl[ctrl["controller"] == name]["switches"].mean())
            for name in members
        }
        switch_summary[family] = {
            "members": members,
            "min": min(values.values()),
            "max": max(values.values()),
            "values": values,
        }
    report["trigger_family_switches"] = switch_summary

    text = json.dumps(report, indent=2, sort_keys=True)
    if args.json:
        args.json.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
