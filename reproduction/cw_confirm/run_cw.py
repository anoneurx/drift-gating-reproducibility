#!/usr/bin/env python3
"""R12: confirmatory test of the C/W rule (real_systems/docs/PLAN_R10_R13.md) on traces that no simulation had used.
Usage: run_cw.py [--smoke]. Output: results/cw_confirm/{rows.jsonl,meta.json}. Resumable."""
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

SIM = Path(__file__).resolve().parents[2]
REPO = SIM / "real_systems"
OUT = SIM / "results/cw_confirm"
BIN = SIM / ".work/pathA_sim"
CAPS, WINDOWS = (0.01, 0.05, 0.10), (10000, 50000)
ENV = dict(os.environ, HAP_S3FIFO="lcs")
T = REPO / "experiments/redis/traces"


def traces():
    with open(SIM / "results/holdout/manifest.csv", newline="") as f:
        used = {r["trace"].split("__")[1].replace("tencentBlock_", "tencent_").replace("alibabaBlock_", "alibaba_")
                if "Block" in r["trace"] else r["trace"].replace("__", "_") for r in csv.DictReader(f)}
    used |= {"cloudphysics_w13", "cloudphysics_w17"}   # seen in the smoke test, before the plan was tagged
    used |= {"cloudphysics_w08", "cloudphysics_w09", "cloudphysics_w10"}   # exploratory corpus of the simulation study
    out = []
    for d in ("r7", "r8"):
        for c in json.loads((T / d / "selection.json").read_text())["candidates"]:
            if c["selected"] and c["trace"] not in used:
                out.append((c["trace"], T / d / f"{c['trace']}.npy", c["npy_sha256"]))
    return out


def job(a):
    name, path, digest, cap, w = a
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest, name
    ids = np.unique(np.load(path), return_inverse=True)[1].astype("<u4")
    wss = int(ids.max()) + 1
    C = max(1, round(cap * wss))
    with tempfile.TemporaryDirectory() as td:
        ids.tofile(f"{td}/t.bin")
        cmd = [str(BIN), "--mode", "stateaware", "--s3fifo", "lcs", "--mig-count-init", "0", "--trace", f"{td}/t.bin",
               "--label", name, "--family", name, "--source", "cw_confirm", "--cap-frac", f"{cap:.2f}", "--C", str(C),
               "--np", str(wss), "--window", str(w), "--out-prefix", f"{td}/o", "--state-pools", "modern5", "--beam", "1",
               "--cost-fracs", "0"]
        p = subprocess.run(cmd, capture_output=True, text=True, env=ENV)
        assert p.returncode == 0, (name, cap, w, p.stderr[-300:])
        with open(f"{td}/o_stateaware.csv", newline="") as f:
            r, = csv.DictReader(f)
    return {"trace": name, "cap": cap, "W": w, "C": C, "wss": wss, "nwin": int(r["nwin"]),
            "switches": int(r["independent_switches"]), "replay": float(r["independent_miss_ratio"]),
            "live": float(r["independent_live_miss_ratio"]), "best_static": float(r["best_static_miss_ratio"])}


def main():
    BIN.parent.mkdir(exist_ok=True)
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(BIN), str(SIM / "src/pathA_sim.cpp")], check=True)
    out = OUT if "--smoke" not in sys.argv else SIM / ".work/cw_smoke"
    out.mkdir(parents=True, exist_ok=True)
    ts = traces()[:1] if "--smoke" in sys.argv else traces()
    (out / "meta.json").write_text(json.dumps({"traces": [t[0] for t in ts], "caps": CAPS, "windows": WINDOWS,
        "sim_sha256": hashlib.sha256((SIM / "src/pathA_sim.cpp").read_bytes()).hexdigest()}, indent=1) + "\n")
    f = out / "rows.jsonl"
    have = {(r["trace"], r["cap"], r["W"]) for r in map(json.loads, f.read_text().splitlines())} if f.exists() else set()
    jobs = [(*t, c, w) for t in ts for c in CAPS for w in WINDOWS if (t[0], c, w) not in have]
    print(len(ts), "traces", len(jobs), "jobs", flush=True)
    with f.open("a") as fh, ProcessPoolExecutor(6) as ex:
        for i, fu in enumerate(as_completed([ex.submit(job, j) for j in jobs])):
            fh.write(json.dumps(fu.result()) + "\n")
            fh.flush()
            if i % 60 == 0:
                print(i, flush=True)
    (out / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
