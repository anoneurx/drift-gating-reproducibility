#!/usr/bin/env python3
"""Runs of the second confirmatory study (PREREG_CONFIRMATION2.md, Sec. 2). Resumable per pair.

Same simulator calls as reproduction/lcs_primary/run_corpus_lcs.py (S3-FIFO as in libCacheSim, access counts
from 0), restricted to what the pre-specification needs: static policies, 17 controllers with modern5
candidates, P1/P2/P6 in modern5 (primary) and modern6, the P3 control in modern5, and the WAKMan rule.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/lcs_primary"))
import run_corpus_lcs as R  # noqa: E402

DST = ROOT / "results/confirm2"
KEYS = {"policy", "controllers_modern5", "state_aware", "p3_control", "wakman"}


def valid(f):
    try:
        d = json.loads(f.read_text())
        return KEYS <= set(d) and all(d[k] for k in KEYS)
    except (OSError, ValueError):
        return False


def job(row, cap, pairs):
    out = pairs / f"{row['trace']}__{cap:.2f}.json"
    if valid(out):
        return
    name, path, wss, n = row["trace"], ROOT / row["path"], int(row["wss"]), int(row["refs"])
    C = max(1, round(cap * wss))
    tmpd = Path.home() / ".cache/hap_tmp"
    tmpd.mkdir(parents=True, exist_ok=True)
    res = {}
    with tempfile.TemporaryDirectory(dir=tmpd) as td:
        td = Path(td)
        a = (path, name, name, "confirm2", cap, C)
        R.sim(R.CTRL5, "all", *a, wss, td / "m5", ["--modern6"])
        res["policy"], res["controllers_modern5"] = R.read(td / "m5_policy.csv"), R.read(td / "m5_controllers.csv")
        R.sim(R.SIM, "stateaware", *a, wss, td / "sa",
              ["--state-pools", "modern5,modern6", "--beam", "4", "--cost-fracs", "0,1"])
        res["state_aware"] = R.read(td / "sa_stateaware.csv")
        seed = R._stable_seed(20261213, name)
        ctrl = R.generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
        ctrl.tofile(td / "zipf.bin")
        R.sim(R.SIM, "stateaware", td / "zipf.bin", name, name, "confirm2", cap, C, int(ctrl.max()) + 1, td / "p3",
              ["--state-pools", "modern5", "--beam", "1", "--cost-fracs", "0"])
        res["p3_control"] = R.read(td / "p3_stateaware.csv")
    p = subprocess.run([str(R.WAK), "--trace", str(path), "--label", name, "--C", str(C), "--window", str(R.W)],
                       capture_output=True, text=True, env=R.ENV)
    vals = p.stdout.strip().split(",")
    if p.returncode or len(vals) != len(R.WAK_COLS):
        raise RuntimeError(f"wak {name} C={C}: {p.stderr[-300:]}")
    res["wakman"] = [dict(zip(R.WAK_COLS, vals), cap_frac=f"{cap:.2f}")]
    for v in res.values():
        for r in v:
            r["stratum"] = row["stratum"]
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w") as fh:
        fh.write(json.dumps(res))
        fh.flush()
        os.fsync(fh.fileno())
    tmp.replace(out)


def main():
    pairs = DST / "pairs"
    pairs.mkdir(parents=True, exist_ok=True)
    R.build()
    man = list(csv.DictReader(open(DST / "manifest.csv")))
    jobs = sorted(((r, c) for r in man for c in R.CAPS), key=lambda x: -int(x[0]["wss"]) * x[1])
    failed = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "8"))) as ex:
        futs = {ex.submit(job, r, c, pairs): (r["trace"], c) for r, c in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                f.result()
            except Exception as exc:
                failed += 1
                print(f"FAILED {futs[f]}: {exc}", flush=True)
            if i % 10 == 0:
                print(f"{i}/{len(jobs)} pairs", flush=True)
    if failed or sum(valid(x) for x in pairs.glob("*.json")) != len(jobs):
        sys.exit(f"INCOMPLETE: {failed} failed")
    R.aggregate("confirm2", pairs, DST)
    print("CONFIRM2 RUNS DONE", flush=True)


if __name__ == "__main__":
    main()
