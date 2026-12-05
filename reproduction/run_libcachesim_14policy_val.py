#!/usr/bin/env python3
"""Validate the 14 unvalidated policies against libCacheSim (cachesim)."""

import csv
import os
import re
import struct
import subprocess

CACHESIM = "/home/kashie/Tmp/libCacheSim/_build/bin/cachesim"
TMP_DIR = "/home/kashie/Tmp/lcs_traces"
ORACLE_POLICY = "results/raw/oracle_policy.csv"
OUT_CSV = "results/raw/libcachesim_14policy_validation.csv"

TRACES = {
    "prog_bfs_s101": "traces_real/bfs_s101.bin",
    "prog_btree_s101": "traces_real/btree_s101.bin",
    "prog_hashjoin_s101": "traces_real/hashjoin_s101.bin",
}

# Map our 14 unvalidated policies to libCacheSim eviction_algo names (None if no direct match)
POLICY_MAP = {
    "CLOCK": "Clock",
    "CLOCK-Pro": "ClockPro",
    "LFU-A": "LFUDA",
    "MRU": "MRU",
    "LIRS": "LIRS",
    "LeCaR": "LeCaR",
    "CACHEUS": "Cacheus",
    "W-TinyLFU": "WTinyLFU",
    "LHD": "LHD",
    "DIP-set-duel": None,
    "LPR-style": None,
    "3L-style": None,
    "MGLRU-style": None,
    "LRB-style": "LRB",
}


def convert_bin_to_txt(name, bin_path):
    os.makedirs(TMP_DIR, exist_ok=True)
    txt_path = os.path.join(TMP_DIR, f"{name}.txt")
    if os.path.exists(txt_path):
        return txt_path
    with open(bin_path, "rb") as fin, open(txt_path, "w") as fout:
        data = fin.read()
        for (oid,) in struct.iter_unpack("<I", data):
            fout.write(f"{oid}\n")
    return txt_path


def load_ours():
    ours = {}
    with open(ORACLE_POLICY, newline="") as f:
        for row in csv.DictReader(f):
            if row["window"] == "50000" and row["trace"] in TRACES and row["cap_frac"] == "0.05":
                ours[(row["trace"], row["policy"])] = (int(row["C"]), float(row["miss_ratio"]))
    return ours


def run_cachesim(txt_path, algo, C):
    cmd = [CACHESIM, txt_path, "txt", algo, str(C), "--ignore-obj-size=true"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None, "timeout_30s"
    if res.returncode != 0:
        return None, res.stderr.strip().splitlines()[-1] if res.stderr else "error"
    # Parse miss ratio from cachesim output, e.g. "miss ratio 0.1234"
    m = re.search(r"miss ratio\s+([0-9.]+)", res.stdout)
    if not m:
        return None, "parse_error"
    return float(m.group(1)), "ok"


def main():
    ours = load_ours()
    txt_paths = {name: convert_bin_to_txt(name, path) for name, path in TRACES.items()}
    rows = []
    for pol, lcs_algo in POLICY_MAP.items():
        for tname in TRACES:
            C, our_mr = ours[(tname, pol)]
            if lcs_algo is None:
                rows.append({
                    "trace": tname, "cap_frac": "0.05", "C": C,
                    "our_policy": pol, "lcs_algo": "NONE",
                    "our_mr": f"{our_mr:.6f}", "lcs_mr": "", "abs_diff": "",
                    "status": "NO_LCS_EQUIVALENT",
                })
                continue
            lcs_mr, status = run_cachesim(txt_paths[tname], lcs_algo, C)
            if lcs_mr is None:
                rows.append({
                    "trace": tname, "cap_frac": "0.05", "C": C,
                    "our_policy": pol, "lcs_algo": lcs_algo,
                    "our_mr": f"{our_mr:.6f}", "lcs_mr": "", "abs_diff": "",
                    "status": f"LCS_ERR:{status}",
                })
            else:
                diff = abs(our_mr - lcs_mr)
                verdict = "PASS" if diff <= 0.001 else "FAIL"
                rows.append({
                    "trace": tname, "cap_frac": "0.05", "C": C,
                    "our_policy": pol, "lcs_algo": lcs_algo,
                    "our_mr": f"{our_mr:.6f}", "lcs_mr": f"{lcs_mr:.6f}",
                    "abs_diff": f"{diff:.6f}", "status": verdict,
                })

            print(f"{rows[-1]['our_policy']:12s} | {rows[-1]['trace']:15s} | ours={rows[-1]['our_mr']} | lcs={rows[-1]['lcs_mr']:8s} | diff={rows[-1]['abs_diff']:8s} | {rows[-1]['status']}", flush=True)

    with open(OUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
