#!/usr/bin/env python3
"""libCacheSim runs WITH object sizes for the size5 policies not covered by run_published_claims2_sized.py at the
parameters of src/bytesim.cpp: s3fifo (move-to-main-threshold=1), clock, twoq. Matched evaluation span, as in that
script. Compares with the static per-policy byte and object miss ratios in results/bytesim_lcs/rows.csv.
Writes results/bytesim_lcs/{lcs_sized_static.csv, conformance.json}. Args: optional trace-name filter (substring)."""
import csv, json, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/holdout"))
os.environ.setdefault("LCS_TMP_SIZED", str(Path.home() / ".cache/hap_lcs_sized"))
import run_published_claims2_sized as P  # noqa: E402
OUT = ROOT / "results/bytesim_lcs"
ALGOS = {"s3fifo": ("S3-FIFO", "move-to-main-threshold=1"), "clock": ("CLOCK", None), "twoq": ("2Q", None)}

def run(t, algo, cap, n):
    cmd = [P.S3.CACHESIM, str(t), "oracleGeneralBin", algo, str(cap), "-n", str(n)]
    if ALGOS[algo][1]: cmd += ["-e", ALGOS[algo][1]]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200, cwd=P.TMP)
    m = re.search(r"(\d+) req, miss ratio\s+([0-9.]+), byte miss ratio\s+([0-9.]+)", r.stdout + r.stderr)
    if r.returncode or not m or int(m.group(1)) != n: raise RuntimeError((r.stderr or r.stdout)[-200:])
    return float(m.group(2)), float(m.group(3))

def trace_job(row):
    t, bwss, cum = P.convert(row["trace"], ROOT / row["path"])
    n = int(row["refs"]); w = min(100000, n // 10); ev = ((n - w) // P.S3.W) * P.S3.W
    out = []
    for cap in P.S3.CAPS:
        c = int(round(cap * bwss))
        for a in ALGOS:
            x, y = run(t, a, c, w), run(t, a, c, w + ev)
            b0, b1 = int(cum[w]), int(cum[w + ev])
            out.append(dict(trace=row["trace"], cap_frac=f"{cap:.2f}", policy=ALGOS[a][0],
                            lcs_omr=(y[0] * (w + ev) - x[0] * w) / ev, lcs_bmr=(y[1] * b1 - x[1] * b0) / (b1 - b0)))
    t.unlink()
    return out

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = [r for r in csv.DictReader(open(ROOT / "results/holdout/manifest.csv")) if len(sys.argv) < 2 or sys.argv[1] in r["trace"]]
    rows = []
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "6"))) as ex:
        for f in as_completed([ex.submit(trace_job, r) for r in man]): rows += f.result()
    d = pd.DataFrame(rows); d.cap_frac = d.cap_frac.astype(float)
    ours = pd.read_csv(OUT / "rows.csv"); ours = ours[ours.objective == "byte"]
    res = {}
    for pol, x in d.groupby("policy"):
        m = x.merge(ours, on=["trace", "cap_frac"]); e = (m.lcs_bmr - m[f"bmr_{pol}"]).abs(); o = (m.lcs_omr - m[f"omr_{pol}"]).abs()
        res[pol] = dict(n=len(m), max_abs_bmr=float(e.max()), max_abs_omr=float(o.max()), within_0_001=int(((e <= .001) & (o <= .001)).sum()))
    if len(sys.argv) < 2:
        d.to_csv(OUT / "lcs_sized_static.csv", index=False); (OUT / "conformance.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1)); print("CONFORMANCE DONE")

if __name__ == "__main__": main()
