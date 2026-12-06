#!/usr/bin/env python3
"""Run N13 ('Select, don't switch') experiment across all 264 trace-capacity pairs.

Pre-registered design (PLANS_B_EXPERIMENTS.md):
- Observe the first 10% prefix of each trace using shadow/sample evaluation over
  the cross-checked `modern6` pool (S3-FIFO, CAR, ARC, SIEVE, 2Q, LRU).
- Select the single policy with the lowest 10%-prefix miss ratio (ties broken by
  fixed pool order: S3-FIFO, CAR, ARC, SIEVE, 2Q, LRU) and keep it fixed for the
  trace with zero mid-trace switching.
- Compare against static S3-FIFO and static CAR using family-cluster bootstrap
  95% CIs (10,000 resamples over 30 workload families, seed 4242).
"""

import concurrent.futures
import csv
import json
import os
import subprocess
from collections import defaultdict
import numpy as np

MODERN6 = ["S3-FIFO", "CAR", "ARC", "SIEVE", "2Q", "LRU"]
MANIFEST = "results/raw/manifest.csv"
ORACLE_POLICY = "results/raw/oracle_policy.csv"
SIM_BIN = "./src/pathA_sim"
PREFIX_DIR = "/tmp/n13_prefixes"
SUFFIX_DIR = "/tmp/n13_suffixes"
OUT_DIR = "/tmp/n13_out"
RESULTS_CSV = "results/raw/n13_select_dont_switch.csv"
SUMMARY_JSON = "results/reproduced_statistics/n13_summary.json"


def make_split_traces(trace_name, src_path, refs):
    os.makedirs(PREFIX_DIR, exist_ok=True)
    os.makedirs(SUFFIX_DIR, exist_ok=True)
    prefix_path = os.path.join(PREFIX_DIR, f"{trace_name}.bin")
    suffix_path = os.path.join(SUFFIX_DIR, f"{trace_name}.bin")
    total_refs = int(refs)
    prefix_refs = max(1000, int(round(0.10 * total_refs)))
    suffix_refs = total_refs - prefix_refs
    nbytes_prefix = prefix_refs * 4
    with open(src_path, "rb") as fin:
        prefix_data = fin.read(nbytes_prefix)
        suffix_data = fin.read()
    with open(prefix_path, "wb") as fout:
        fout.write(prefix_data)
    with open(suffix_path, "wb") as fout:
        fout.write(suffix_data)
    return prefix_path, prefix_refs, suffix_path, suffix_refs


def run_sim_oracle(trace_path, trace, family, source, cap_frac, C, np_val, window, out_prefix):
    cmd = [
        SIM_BIN,
        "--mode", "oracle",
        "--trace", trace_path,
        "--label", trace,
        "--family", family,
        "--source", source,
        "--cap-frac", cap_frac,
        "--C", str(C),
        "--np", str(np_val),
        "--window", str(window),
        "--out-prefix", out_prefix,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pol_csv = f"{out_prefix}_policy.csv"
    mrs = {}
    with open(pol_csv, newline="") as f:
        for row in csv.DictReader(f):
            if row["policy"] in MODERN6:
                mrs[row["policy"]] = float(row["miss_ratio"])
    return mrs


def run_one_pair(task):
    trace, family, source, cap_frac, C, np_val, prefix_path, prefix_refs, suffix_path, suffix_refs = task
    out_prefix_pre = os.path.join(OUT_DIR, f"{trace}_{cap_frac}_pre")
    win_pre = max(500, min(10000, prefix_refs // 2))
    prefix_mrs = run_sim_oracle(prefix_path, trace, family, source, cap_frac, C, np_val, win_pre, out_prefix_pre)
    best_pol = min(MODERN6, key=lambda p: (prefix_mrs[p], MODERN6.index(p)))

    out_prefix_suf = os.path.join(OUT_DIR, f"{trace}_{cap_frac}_suf")
    win_suf = max(500, min(50000, suffix_refs // 2))
    suffix_mrs = run_sim_oracle(suffix_path, trace, family, source, cap_frac, C, np_val, win_suf, out_prefix_suf)

    return (
        trace, family, source, cap_frac, C, best_pol,
        prefix_mrs[best_pol],
        suffix_mrs[best_pol],
        suffix_mrs["S3-FIFO"],
        suffix_mrs["CAR"],
    )


def family_cluster_bootstrap(rows, col_delta, n_boot=10000, seed=4242):
    by_fam = defaultdict(list)
    for r in rows:
        by_fam[r["family"]].append(r[col_delta])
    fams = sorted(by_fam.keys())
    fam_means = [np.array(by_fam[f]) for f in fams]
    rng = np.random.default_rng(seed)
    n_fams = len(fams)
    boot_means = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n_fams, size=n_fams)
        vals = np.concatenate([fam_means[i] for i in idx])
        boot_means[b] = vals.mean()
    obs = float(np.mean([r[col_delta] for r in rows]))
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return obs, float(lo), float(hi)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(RESULTS_CSV), exist_ok=True)
    os.makedirs(os.path.dirname(SUMMARY_JSON), exist_ok=True)

    tasks = []
    with open(MANIFEST, newline="") as f:
        for row in csv.DictReader(f):
            prefix_path, prefix_refs, suffix_path, suffix_refs = make_split_traces(
                row["trace"], row["path"], row["refs"]
            )
            for cap_item in row["capacities"].split(";"):
                cap_frac, C = cap_item.split(":")
                tasks.append((
                    row["trace"], row["family"], row["source"],
                    cap_frac, int(C), int(row["np"]),
                    prefix_path, prefix_refs, suffix_path, suffix_refs
                ))

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(run_one_pair, tasks):
            trace, family, source, cap_frac, C, best_pol, prefix_mr, sel_mr, s3_mr, car_mr = res
            results.append({
                "trace": trace,
                "family": family,
                "source": source,
                "cap_frac": cap_frac,
                "C": C,
                "selected_policy": best_pol,
                "prefix_10pct_mr": prefix_mr,
                "selected_90pct_mr": sel_mr,
                "s3fifo_90pct_mr": s3_mr,
                "car_90pct_mr": car_mr,
                "gain_vs_s3fifo": s3_mr - sel_mr,
                "gain_vs_car": car_mr - sel_mr,
            })

    with open(RESULTS_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    mean_s3, lo_s3, hi_s3 = family_cluster_bootstrap(results, "gain_vs_s3fifo")
    mean_car, lo_car, hi_car = family_cluster_bootstrap(results, "gain_vs_car")

    summary = {
        "n_pairs": len(results),
        "n_families": len(set(r["family"] for r in results)),
        "eval_split": "remaining_90pct_after_10pct_prefix",
        "mean_selected_mr": float(np.mean([r["selected_90pct_mr"] for r in results])),
        "mean_s3fifo_mr": float(np.mean([r["s3fifo_90pct_mr"] for r in results])),
        "mean_car_mr": float(np.mean([r["car_90pct_mr"] for r in results])),
        "gain_vs_s3fifo": {"mean": mean_s3, "ci95_lo": lo_s3, "ci95_hi": hi_s3},
        "gain_vs_car": {"mean": mean_car, "ci95_lo": lo_car, "ci95_hi": hi_car},
        "pairs_ge_002_vs_s3fifo": sum(1 for r in results if r["gain_vs_s3fifo"] >= 0.02),
        "pairs_ge_002_vs_car": sum(1 for r in results if r["gain_vs_car"] >= 0.02),
    }
    with open(SUMMARY_JSON, "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
