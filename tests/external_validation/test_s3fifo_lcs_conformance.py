#!/usr/bin/env python3
"""Conformance of pathA_sim --s3fifo lcs with libCacheSim's S3-FIFO (supervisor review round 5).

On the 18 matched cross-check configurations (results/raw/libcachesim_matched_validation.csv,
S3-FIFO, S3-FIFO-paper parameters) the evaluation-span miss ratio of `pathA_sim --s3fifo lcs`
must equal libCacheSim's within 0.001 (the cross-check rule) and the line-by-line Python model
of libCacheSim (s3fifo_diff_diagnosis.LCS) exactly. Writes s3fifo_lcs_conformance.csv.
"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import s3fifo_diff_diagnosis as D  # noqa: E402

SIM = ROOT / "src/pathA_sim"


def ours_lcs(path, C, np_sz, warm, ev):
    with tempfile.TemporaryDirectory() as td:
        pref = Path(td) / "w"
        subprocess.run([str(SIM), "--mode", "winmatrix", "--s3fifo", "lcs", "--trace", str(path), "--C", str(C),
                        "--np", str(np_sz), "--window", "50000", "--out-prefix", str(pref)], check=True,
                       capture_output=True)
        miss = 0
        for r in csv.DictReader(open(f"{pref}_winmatrix.csv")):
            if r["policy"] == "S3-FIFO":
                miss += int(r["misses"])
    return miss / ev


def main():
    man = {r["trace"]: r for r in csv.DictReader(open(ROOT / "results/raw/manifest.csv"))}
    rows = [r for r in csv.DictReader(open(ROOT / "results/raw/libcachesim_matched_validation.csv"))
            if r["policy"] == "S3-FIFO" and r["variant"] == "primary"]
    out, ok = [], True
    for r in rows:
        m = man[r["trace"]]
        C, warm, ev = int(r["C"]), int(r["n_warm"]), int(r["eval_refs"])
        mr = ours_lcs(ROOT / m["path"], C, m["np"], warm, ev)
        refs = np.fromfile(ROOT / m["path"], dtype="<u4")
        model = D.eval_mr(refs, C, warm, ev, D.LCS)
        d_lcs, d_model = abs(mr - float(r["lcs_eval_mr"])), abs(mr - model)
        status = "PASS" if d_lcs <= 0.001 and d_model < 1e-12 else "FAIL"
        ok &= status == "PASS"
        out.append(dict(trace=r["trace"], cap_frac=r["cap_frac"], C=C, pathA_lcs_mr=f"{mr:.6f}",
                        libcachesim_mr=r["lcs_eval_mr"], model_lcs_mr=f"{model:.6f}",
                        pathA_v1_mr=r["our_eval_mr"], abs_diff_libcachesim=f"{d_lcs:.6f}",
                        abs_diff_model=f"{d_model:.2e}", status=status))
        print(out[-1], flush=True)
    with open(HERE / "s3fifo_lcs_conformance.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    n = sum(o["status"] == "PASS" for o in out)
    print(f"S3-FIFO (--s3fifo lcs) vs libCacheSim: {n}/{len(out)} PASS")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
