#!/usr/bin/env python3
"""
tests/external_validation/run_cross_validation.py
Compare pathA_sim.cpp policies (LRU, FIFO, ARC, S3-FIFO, SIEVE) against
independent reference implementations in ref_policies.py.
"""
import os
import struct
import subprocess
import tempfile
from pathlib import Path
import numpy as np

from ref_policies import RefLRU, RefFIFO, RefARC, RefS3FIFO, RefSIEVE, Ref2Q, RefCAR

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
# Allow an override because /tmp can be a small tmpfs; defaults to the system temp dir.
TMP = Path(os.environ.get("PATH_A_TMP", tempfile.gettempdir()))
BIN = TMP / "dump_policies"

REFS_MAP = {
    "LRU": RefLRU,
    "FIFO": RefFIFO,
    "ARC": RefARC,
    "S3-FIFO": RefS3FIFO,
    "SIEVE": RefSIEVE,
    "2Q": Ref2Q,
    "CAR": RefCAR,
}


def compile_driver():
    subprocess.run(
        ["g++", "-O2", "-std=c++17", "-o", str(BIN), str(HERE / "dump_policies.cpp")],
        check=True,
    )


def load_trace(path: Path):
    data = path.read_bytes()
    n = len(data) // 4
    return list(struct.unpack(f"<{n}I", data[: n * 4]))


def run_cpp(trace_path: Path, C: int, policies):
    out = subprocess.check_output(
        [str(BIN), str(trace_path), str(C), ",".join(policies)], text=True
    )
    res = {}
    for line in out.strip().splitlines():
        p, c, n, warm, tot_m, eval_m, eval_mr = line.split(",")
        res[p] = (int(tot_m), int(eval_m), float(eval_mr))
    return res


def run_py(refs, C: int, policies, s3_mode: str = "round"):
    warm = min(100000, len(refs) // 10)
    n_eval = len(refs) - warm
    res = {}
    for pname in policies:
        if pname == "S3-FIFO":
            pol = RefS3FIFO(C, small_cap_mode=s3_mode)
        else:
            pol = REFS_MAP[pname](C)
        tot_m = 0
        eval_m = 0
        for i, x in enumerate(refs):
            if not pol.access(x):
                tot_m += 1
                if i >= warm:
                    eval_m += 1
        res[pname] = (tot_m, eval_m, eval_m / n_eval)
    return res


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", type=Path, default=None, help="write raw comparison rows here")
    ap.add_argument("--check", action="store_true",
                    help="exit nonzero on any unexpected difference (S3-FIFO uses lround)")
    args = ap.parse_args()

    compile_driver()
    policies = ["LRU", "FIFO", "ARC", "S3-FIFO", "SIEVE", "2Q", "CAR"]

    # Deterministic synthetic Zipfian trace (seed 123, alpha 1.8, 20k refs).
    rng = np.random.default_rng(123)
    zipf_refs = (rng.zipf(1.8, size=20000) % 500).astype(np.uint32).tolist()
    zipf_path = TMP / "synth_zipf.bin"
    zipf_path.write_bytes(struct.pack(f"<{len(zipf_refs)}I", *zipf_refs))

    traces = [
        ("synth_zipf", zipf_path, [10, 50]),
        ("btree_s101", ROOT / "traces_real" / "btree_s101.bin", None),
        ("hashjoin_s101", ROOT / "traces_real" / "hashjoin_s101.bin", None),
        ("bfs_s101", ROOT / "traces_real" / "bfs_s101.bin", None),
    ]

    rows = []
    failures = []
    print(f"{'Trace':14s} {'C':>5s} {'Policy':8s} {'C++ evalM':>10s} {'Ref evalM':>10s} {'Diff':>7s} {'C++ MR':>9s} {'Ref MR':>9s}")
    print("-" * 80)
    for tname, tpath, caps in traces:
        refs = load_trace(tpath)
        if caps is None:
            wss = len(set(refs))
            caps = [max(1, round(f * wss)) for f in (0.01, 0.05, 0.10)]
        for C in caps:
            cpp_res = run_cpp(tpath, C, policies)
            py_res = run_py(refs, C, policies)
            check_res = run_py(refs, C, policies, s3_mode="lround") if args.check else None
            for p in policies:
                cm, cem, cmr = cpp_res[p]
                if args.check:
                    # Print and record the reference values that are actually
                    # asserted, so the table shows the checked comparison.
                    pm, pem, pmr = check_res[p]
                else:
                    pm, pem, pmr = py_res[p]
                diff = cem - pem
                rows.append((tname, C, p, cem, pem, diff, cmr, pmr))
                print(f"{tname:14s} {C:5d} {p:8s} {cem:10d} {pem:10d} {diff:+7d} {cmr:9.6f} {pmr:9.6f}")
                if args.check:
                    expected = check_res[p][1]
                    if cem != expected:
                        failures.append((tname, C, p, cem, expected))

    if args.csv:
        with open(args.csv, "w", newline="") as fh:
            import csv
            w = csv.writer(fh)
            w.writerow(["trace", "C", "policy", "cpp_eval_miss", "ref_eval_miss",
                        "diff", "cpp_miss_ratio", "ref_miss_ratio"])
            w.writerows(rows)

    if args.check:
        if failures:
            print("\nCHECK FAILED:")
            for t, C, p, got, exp in failures:
                print(f"  {t} C={C} {p}: cpp={got} expected(lround ref)={exp}")
            raise SystemExit(1)
        print("\nCHECK PASSED: all 77 policy/config comparisons match the independent reference.")


if __name__ == "__main__":
    main()
