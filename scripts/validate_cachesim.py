#!/usr/bin/env python3
"""Validate src/pathA_sim against libCacheSim (cachesim) on 11 configs."""

import csv
import os
import re
import struct
import subprocess

CACHESIM = "/home/kashie/libCacheSim/_build/bin/cachesim"
SIM_BIN = "./src/pathA_sim"
TMP_DIR = "results/cachesim_val"

# 11 representative configs
CONFIGS = [
    ("fiu_homes_test", "0.01"),
    ("fiu_homes_test", "0.05"),
    ("fiu_homes_test", "0.10"),
    ("fiu_madmax_test", "0.01"),
    ("fiu_madmax_test", "0.05"),
    ("fiu_madmax_test", "0.10"),
    ("fiu_webresearch_test", "0.01"),
    ("fiu_webresearch_test", "0.05"),
    ("fiu_webresearch_test", "0.10"),
    ("fiu_online.cs.fiu.edu_test", "0.01"),
    ("fiu_online.cs.fiu.edu_test", "0.05"),
]

# Map pathA_sim policy name -> libCacheSim cachesim name
POLICY_MAP = [
    ("LRU", "LRU"),
    ("FIFO", "FIFO"),
    ("ARC", "ARC"),
    ("SIEVE", "Sieve"),
    ("2Q", "TwoQ"),
    ("CAR", "CAR"),
    ("S3-FIFO", "S3FIFO"),
    ("LFU-A", "LFU"),
    ("MRU", "MRU"),
]


def load_manifest():
    m = {}
    with open("results/raw/manifest.csv") as f:
        for r in csv.DictReader(f):
            caps = dict(item.split(":") for item in r["capacities"].split(";"))
            m[r["trace"]] = {
                "path": r["path"],
                "family": r["family"],
                "source": r["source"],
                "np": int(r["np"]),
                "caps": {k: int(v) for k, v in caps.items()},
            }
    return m


def bin_to_txt(bin_path, txt_path):
    if os.path.exists(txt_path):
        return
    with open(bin_path, "rb") as fin, open(txt_path, "w") as fout:
        data = fin.read()
        for (x,) in struct.iter_unpack("<I", data):
            fout.write(f"{x}\n")


def run_patha(trace, info, cap_frac, C):
    out_prefix = os.path.join(TMP_DIR, f"{trace}_{cap_frac}")
    cmd = [
        SIM_BIN, "--mode", "oracle",
        "--trace", info["path"],
        "--label", trace,
        "--family", info["family"],
        "--source", info["source"],
        "--cap-frac", cap_frac,
        "--C", str(C),
        "--np", str(info["np"]),
        "--window", "500",
        "--out-prefix", out_prefix,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    mrs = {}
    with open(f"{out_prefix}_policy.csv") as f:
        for r in csv.DictReader(f):
            mrs[r["policy"]] = float(r["miss_ratio"])
    return mrs


def run_cachesim(txt_path, C):
    algos = ",".join(cs for _, cs in POLICY_MAP)
    cmd = [CACHESIM, txt_path, "txt", algos, str(C), "--ignore-obj-size", "1"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # fallback without --ignore-obj-size if unsupported
        cmd = [CACHESIM, txt_path, "txt", algos, str(C)]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    mrs = {}
    for line in res.stdout.splitlines():
        # Example: path/to/trace.txt S3FIFO-0.1000-2 cache size     2455, 500000 req, miss ratio 0.6444
        m = re.search(r"^\S+\s+(\S+)\s+cache size\s+\d+,\s+\d+\s+req,\s+miss ratio\s+([0-9.]+)", line.strip())
        if m:
            algo_name = m.group(1).split("-")[0]
            mrs[algo_name] = float(m.group(2))
    return mrs


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    manifest = load_manifest()
    rows = []
    for trace, cap_frac in CONFIGS:
        info = manifest[trace]
        C = info["caps"][cap_frac]
        txt_path = os.path.join(TMP_DIR, f"{trace}.txt")
        bin_to_txt(info["path"], txt_path)
        pa = run_patha(trace, info, cap_frac, C)
        cs = run_cachesim(txt_path, C)
        for pa_name, cs_name in POLICY_MAP:
            pa_mr = pa.get(pa_name, float("nan"))
            cs_mr = cs.get(cs_name, float("nan"))
            diff = pa_mr - cs_mr
            rows.append({
                "trace": trace,
                "cap_frac": cap_frac,
                "C": C,
                "policy": pa_name,
                "cachesim_policy": cs_name,
                "pathA_mr": pa_mr,
                "cachesim_mr": cs_mr,
                "diff_pathA_minus_cs": diff,
            })

    out_csv = os.path.join(TMP_DIR, "validation_comparison.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"Wrote {len(rows)} rows to {out_csv}")
    for pa_name, _ in POLICY_MAP:
        sub = [r for r in rows if r["policy"] == pa_name]
        diffs = [r["diff_pathA_minus_cs"] for r in sub]
        mean_d = sum(diffs) / len(diffs)
        max_abs = max(abs(d) for d in diffs)
        gt0 = sum(1 for d in diffs if d > 1e-6)
        print(f"{pa_name:10s}: mean_diff={mean_d:+.6f} max_abs={max_abs:.6f} pathA>cs={gt0}/{len(sub)}")


if __name__ == "__main__":
    main()
