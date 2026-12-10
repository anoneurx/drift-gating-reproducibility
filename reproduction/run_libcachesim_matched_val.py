#!/usr/bin/env python3
"""Matched libCacheSim cross-check of the 21 policies (pre-stated in WORKLOG.md, T2).

Our simulator reports misses on the evaluation span only:
  N_warm = min(100000, floor(0.1 N)),  T = floor((N - N_warm) / W),  eval span = [N_warm, N_warm + T*W).
libCacheSim reports whole-prefix miss ratios.  We therefore run cachesim twice per
configuration, on the first N_warm requests and on the first N_warm + T*W requests,
and take the difference of the miss counts.  For deterministic policies this equals the
misses on the evaluation span exactly, because the cache state at N_warm is identical
in both runs.

Output: results/raw/libcachesim_matched_validation.csv
"""
from __future__ import annotations

import csv
import os
import re
import struct
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHESIM = os.environ.get("CACHESIM", str(Path.home() / "libCacheSim/_build/bin/cachesim"))
TMP = Path(os.environ.get("LCS_TMP", "/tmp/claude-lcs-traces"))
OUT = ROOT / "results/raw/libcachesim_matched_validation.csv"
W = 50000

TRACES = ["prog_bfs_s101", "prog_btree_s101", "prog_hashjoin_s101",
          "sqlite_oltp_scan_s101", "pdl_msr", "fiu_homes_test"]
CAPS = ["0.01", "0.05", "0.10"]

S3_PAPER = "small-size-ratio=0.10,ghost-size-ratio=0.90,move-to-main-threshold=1"
# (our policy name, libCacheSim algo, eviction params or None, variant label)
POLICIES = [
    ("LRU", "lru", None, "primary"),
    ("FIFO", "fifo", None, "primary"),
    ("ARC", "arc", None, "primary"),
    ("SIEVE", "sieve", None, "primary"),
    ("2Q", "twoq", None, "primary"),
    ("CAR", "CAR", None, "primary"),
    ("S3-FIFO", "s3fifo", S3_PAPER, "primary"),
    ("S3-FIFO", "s3fifo", None, "lcs_default_threshold2"),
    ("CLOCK", "clock", None, "primary"),
    ("CLOCK-Pro", "clockpro", None, "primary"),
    ("LFU-A", "lfuda", None, "primary"),
    ("MRU", "mru", None, "primary"),
    ("LIRS", "lirs", None, "primary"),
    ("LeCaR", "lecar", None, "primary"),
    ("CACHEUS", "cacheus", None, "primary"),
    ("W-TinyLFU", "wtinyLFU", None, "primary"),
    ("LHD", "lhd", None, "primary"),
]
RANDOMISED = {"LeCaR", "CACHEUS", "LHD", "W-TinyLFU"}


def manifest():
    with open(ROOT / "results/raw/manifest.csv", newline="") as fh:
        return {r["trace"]: r for r in csv.DictReader(fh)}


def txt_trace(name: str, path: Path) -> Path:
    TMP.mkdir(parents=True, exist_ok=True)
    out = TMP / f"{name}.txt"
    if not out.exists():
        data = path.read_bytes()
        with open(out, "w") as fh:
            fh.writelines(f"{oid}\n" for (oid,) in struct.iter_unpack("<I", data))
    return out


def run(txt: Path, algo: str, params, C: int, n: int):
    # LFUDA: 300 s cap (deviation logged in WORKLOG: libCacheSim lfuda did not finish 30k requests in 1800 s)
    limit = 300 if algo == "lfuda" else 1800
    cmd = [CACHESIM, str(txt), "txt", algo, str(C), "--ignore-obj-size=true", "-n", str(n)]
    if params:
        cmd += ["-e", params]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired:
        return None, f"timeout_{limit}s"
    m = re.search(r"(\d+) req, miss ratio\s+([0-9.]+)", res.stdout + res.stderr)
    if res.returncode != 0 or not m:
        tail = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["error"]
        return None, "err:" + tail[0][-80:]
    nreq = int(m.group(1))
    if nreq != n:
        return None, f"short_trace:{nreq}"
    return float(m.group(2)), "ok"


def job(args):
    trace, cap, C, our_name, our_eval_miss, eval_refs, n_warm, txt, algo, params, variant = args
    mr_w, s1 = run(Path(txt), algo, params, C, n_warm)
    mr_f, s2 = run(Path(txt), algo, params, C, n_warm + eval_refs)
    row = dict(trace=trace, cap_frac=cap, C=C, policy=our_name, lcs_algo=algo,
               lcs_params=params or "default", variant=variant, n_warm=n_warm, eval_refs=eval_refs,
               our_eval_mr=f"{our_eval_miss / eval_refs:.6f}")
    if mr_w is None or mr_f is None:
        row.update(lcs_eval_mr="", abs_diff="", status=f"LCS_ERR:{s1 if mr_w is None else s2}")
        return row
    lcs_eval_miss = mr_f * (n_warm + eval_refs) - mr_w * n_warm
    lcs_mr = lcs_eval_miss / eval_refs
    diff = abs(our_eval_miss / eval_refs - lcs_mr)
    row.update(lcs_eval_mr=f"{lcs_mr:.6f}", abs_diff=f"{diff:.6f}",
               status="PASS" if diff <= 0.001 else "FAIL")
    return row


def main():
    man = manifest()
    ours = {}
    with open(ROOT / "results/raw/oracle_policy.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["window"] == str(W) and r["trace"] in TRACES and r["cap_frac"] in CAPS:
                ours[(r["trace"], r["cap_frac"], r["policy"])] = (int(r["C"]), int(r["total_miss"]))
    jobs = []
    for t in TRACES:
        info = man[t]
        n = int(info["refs"])
        n_warm = min(100000, n // 10)
        eval_refs = ((n - n_warm) // W) * W
        txt = txt_trace(t, ROOT / info["path"])
        for cap in CAPS:
            for our_name, algo, params, variant in POLICIES:
                C, miss = ours[(t, cap, our_name)]
                jobs.append((t, cap, C, our_name, miss, eval_refs, n_warm, str(txt), algo, params, variant))
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "7"))) as ex:
        rows = list(ex.map(job, jobs))
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(rows)} rows); libCacheSim {CACHESIM}")
    summary = {}
    for r in rows:
        key = (r["policy"], r["variant"])
        s = summary.setdefault(key, {"PASS": 0, "FAIL": 0, "ERR": 0, "max": 0.0})
        if r["status"] in ("PASS", "FAIL"):
            s[r["status"]] += 1
            s["max"] = max(s["max"], float(r["abs_diff"]))
        else:
            s["ERR"] += 1
    for (p, v), s in summary.items():
        tag = " (randomised)" if p in RANDOMISED else ""
        print(f"{p:10s} {v:24s} PASS {s['PASS']:2d} FAIL {s['FAIL']:2d} ERR {s['ERR']} max|diff| {s['max']:.4f}{tag}")


if __name__ == "__main__":
    main()
