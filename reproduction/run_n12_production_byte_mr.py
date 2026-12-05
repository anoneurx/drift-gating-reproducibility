#!/usr/bin/env python3
"""Run N12/P1 production-scale & byte miss ratio evaluation using libCacheSim."""

import csv
import os
import re
import subprocess

CACHESIM = "/home/kashie/Tmp/libCacheSim/_build/bin/cachesim"
DATA_DIR = "/home/kashie/Tmp/libCacheSim/data"
OUT_CSV = "results/raw/n12_production_byte_mr.csv"

RUNS = [
    ("cloudPhysicsIO", os.path.join(DATA_DIR, "cloudPhysicsIO.oracleGeneral.bin"), "oracleGeneralBin", []),
]
ALGOS = "LRU,FIFO,ARC,S3FIFO,Sieve"
SIZES = "100MB,500MB,1GB"


def main():
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    rows = []
    for name, path, ttype, extra in RUNS:
        cmd = [CACHESIM, path, ttype, ALGOS, SIZES] + extra
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        for line in res.stdout.splitlines():
            m = re.search(r"(\S+)\s+cache size\s+(\S+),\s+(\d+)\s+req,\s+miss ratio\s+([0-9.]+),\s+byte miss ratio\s+([0-9.]+)", line)
            if m:
                algo, size, reqs, omr, bmr = m.groups()
                rows.append({
                    "trace": name,
                    "algo": algo,
                    "cache_size": size,
                    "reqs": reqs,
                    "obj_miss_ratio": omr,
                    "byte_miss_ratio": bmr,
                })
                print(f"{name:18s} | {algo:8s} | {size:8s} | obj_mr={omr} | byte_mr={bmr}")

    with open(OUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["trace", "algo", "cache_size", "reqs", "obj_miss_ratio", "byte_miss_ratio"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
