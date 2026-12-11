#!/usr/bin/env python3
"""PA1-PA4 runs for PREREG_INDEPENDENT_SOURCE2.md: libCacheSim (commit 9fb64ef) policies on every
trace-capacity pair, evaluation-span miss ratio matched to pathA_sim (misses on the first
N_warm + T*W requests minus misses on the first N_warm), exactly as
reproduction/holdout/run_published_claims.py. The expert policies sr_lru and cr_lfu come from the
build copy that only exposes CACHEUS's existing experts ($HOME/.cache/lcs_experts; descriptive).
Writes results/independent2/raw/libcachesim_pa.csv (resumable per row).
"""
import csv
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results/independent2"
OUT = RES / "raw/libcachesim_pa.csv"
LCS = os.environ.get("CACHESIM", str(Path.home() / "libCacheSim/_build/bin/cachesim"))
LCS_EXP = str(Path.home() / ".cache/lcs_experts/_build/bin/cachesim")
ALGOS = ["lru", "lfu", "arc", "lecar", "cacheus", "s3fifo", "sieve", "wtinyLFU"]
EXPERTS = ["sr_lru", "cr_lfu"]
CAPS = (0.01, 0.05, 0.10)
W = 50000
MISS = re.compile(r"(\d+) req, miss ratio\s+([0-9.]+)")


def run(binary, trace, algo, C, n):
    cmd = [binary, str(trace), "oracleGeneralBin", algo, str(C), "--ignore-obj-size=true", "-n", str(n)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    m = MISS.search(r.stdout + r.stderr)
    if r.returncode != 0 or not m or int(m.group(1)) != n:
        raise RuntimeError(f"{algo} C={C} n={n}: rc={r.returncode} {(r.stdout + r.stderr)[-300:]}")
    return float(m.group(2))


def job(row, cap, algo):
    n, wss = int(row["refs"]), int(row["wss"])
    C = max(1, round(cap * wss))
    n_warm = min(100000, n // 10)
    ev = ((n - n_warm) // W) * W
    tr = ROOT / row["path"].replace(".bin", ".oracleGeneral.bin")
    b = LCS_EXP if algo in EXPERTS else LCS
    mw, mf = run(b, tr, algo, C, n_warm), run(b, tr, algo, C, n_warm + ev)
    mr = (mf * (n_warm + ev) - mw * n_warm) / ev
    return dict(trace=row["trace"], family=row["family"], domain=row["domain"], cap_frac=f"{cap:.2f}",
                C=C, algo=algo, eval_refs=ev, eval_mr=f"{mr:.6f}")


def main():
    rows = list(csv.DictReader(open(RES / "manifest.csv")))
    done = set()
    if OUT.exists():
        done = {(r["trace"], r["cap_frac"], r["algo"]) for r in csv.DictReader(open(OUT))}
    algos = ALGOS + (EXPERTS if Path(LCS_EXP).exists() else [])
    jobs = [(r, c, a) for r in rows for c in CAPS for a in algos if (r["trace"], f"{c:.2f}", a) not in done]
    print(f"pa2: {len(jobs)} jobs", flush=True)
    new = not OUT.exists()
    with open(OUT, "a", newline="") as fh, ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        w = csv.DictWriter(fh, fieldnames=["trace", "family", "domain", "cap_frac", "C", "algo", "eval_refs", "eval_mr"])
        if new:
            w.writeheader()
        futs = {ex.submit(job, *j): j for j in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                w.writerow(f.result())
                fh.flush()
            except Exception as exc:
                r, c, a = futs[f]
                with open(RES / "DEVIATIONS.md", "a") as d:
                    d.write(f"- libCacheSim failure {r['trace']} {c} {a}: {str(exc)[:200]}\n")
            if i % 100 == 0:
                print(f"pa2: {i}/{len(jobs)}", flush=True)


if __name__ == "__main__":
    main()
