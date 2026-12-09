#!/usr/bin/env python3
"""Run HAP P1-P6 + controllers on the held-out corpus (PREREGISTRATION_HOLDOUT.md, Section 2).

Per (trace, capacity):
  1. --mode all --modern6        -> static policy MRs, modern6 controllers (17 + 4 post hoc)
  2. --mode controllers          -> controller6 controllers (sensitivity S1)
  3. --mode stateaware --state-pools modern6,controller6 --beam 4 --cost-fracs 0,1
                                 -> P1 replay DP, P2 live, P6 beam (both pools)
  4. P3: support-matched Zipf control (alpha 1.1, same length/WSS), --mode stateaware
     --state-pools modern6 --beam 1 --cost-fracs 0 -> P1 gain on the control
Outputs in results/holdout/raw/.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/pathA_study"))
from run_noise_floor import _stable_seed, generate_support_matched_control  # noqa: E402

BIN = ROOT / "src/pathA_sim"
RAW = ROOT / "results/holdout/raw"
TMP = Path(os.environ.get("HOLDOUT_TMP", "/tmp/claude-holdout"))
W = 50000
CAPS = (0.01, 0.05, 0.10)


def sim(mode, trace, label, family, cap_frac, C, np_sz, pref, extra=()):
    cmd = [str(BIN), "--mode", mode, "--trace", str(trace), "--label", label, "--family", family,
           "--source", "holdout", "--cap-frac", f"{cap_frac:.2f}", "--C", str(C), "--np", str(np_sz),
           "--window", str(W), "--out-prefix", str(pref), *extra]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{label} {mode} C={C}: {p.stderr.strip()[-300:]}")


def read(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    # Guard: a full disk made the simulator write empty/truncated CSVs while exiting 0.
    if not rows or any(k is None or v is None for r in rows for k, v in r.items()):
        raise RuntimeError(f"incomplete simulator output: {path}")
    return rows


def job(row, cap_frac, phase="primary"):
    """phase 'primary': everything HC1-HC5 need (modern6); 'secondary': S1 controller6 runs.
    Same simulator calls as a single pass, only ordered so the confirmatory results come first."""
    name, path, wss, n = row["trace"], ROOT / row["path"], int(row["wss"]), int(row["refs"])
    C = max(1, round(cap_frac * wss))
    np_sz = wss  # dense first-touch IDs 0..wss-1
    TMP.mkdir(parents=True, exist_ok=True)
    out = {}
    with tempfile.TemporaryDirectory(dir=TMP) as td:
        td = Path(td)
        if phase == "primary":
            sim("all", path, name, name, cap_frac, C, np_sz, td / "m6", ["--modern6"])
            out["policy"] = read(td / "m6_policy.csv")
            out["controllers_modern6"] = read(td / "m6_controllers.csv")
            sim("stateaware", path, name, name, cap_frac, C, np_sz, td / "sa",
                ["--state-pools", "modern6", "--beam", "4", "--cost-fracs", "0,1"])
            out["state_aware"] = read(td / "sa_stateaware.csv")
            seed = _stable_seed(20261201, name)
            ctrl = generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
            ctrl_path = td / "zipf.bin"
            ctrl.tofile(ctrl_path)
            sim("stateaware", ctrl_path, name, name, cap_frac, C, int(ctrl.max()) + 1, td / "p3",
                ["--state-pools", "modern6", "--beam", "1", "--cost-fracs", "0"])
            rows = read(td / "p3_stateaware.csv")
            for r in rows:
                r["control"] = "support_matched_zipf_a1.1"
                r["control_seed"] = seed
            out["p3_control"] = rows
        else:
            sim("controllers", path, name, name, cap_frac, C, np_sz, td / "c6")
            out["controllers_controller6"] = read(td / "c6_controllers.csv")
            sim("stateaware", path, name, name, cap_frac, C, np_sz, td / "sa",
                ["--state-pools", "controller6", "--beam", "4", "--cost-fracs", "0,1"])
            out["state_aware"] = read(td / "sa_stateaware.csv")
    for v in out.values():
        for r in v:
            r["stratum"] = row["stratum"]
    return out


PAIRS = RAW / "pairs"  # per-pair cache: lets an interrupted run resume without recomputation


PAIRS2 = RAW / "pairs_secondary"


def pair_file(trace, cap, phase="primary"):
    return (PAIRS if phase == "primary" else PAIRS2) / f"{trace}__{cap:.2f}.json"


def is_done(trace, cap, phase):
    if pair_file(trace, cap, phase).exists():
        return True
    # pairs written by the earlier single-pass runner contain both phases
    full = pair_file(trace, cap, "primary")
    return phase == "secondary" and full.exists() and "controllers_controller6" in json.loads(full.read_text())


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    PAIRS.mkdir(parents=True, exist_ok=True)
    PAIRS2.mkdir(parents=True, exist_ok=True)
    phase = os.environ.get("PHASE", "primary")
    manifest = read(ROOT / "results/holdout/manifest.csv")
    jobs = [(r, c) for r in manifest for c in CAPS if not is_done(r["trace"], c, phase)]
    # Optional scheduling filter: skip traces already listed in another runner's manifest snapshot
    # (lets a second runner work on newly fetched traces in parallel; results are identical).
    if os.environ.get("SKIP_TRACES_IN"):
        skip = {r["trace"] for r in read(Path(os.environ["SKIP_TRACES_IN"]))}
        jobs = [(r, c) for r, c in jobs if r["trace"] not in skip]
    if os.environ.get("NO_AGGREGATE"):
        print(f"holdout: {len(jobs)} jobs (no aggregation)", flush=True)
    done = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        futs = {ex.submit(job, r, c, phase): (r["trace"], c) for r, c in jobs}
        for f in as_completed(futs):
            try:
                res = f.result()
            except Exception as exc:  # logged as a deviation, not silently dropped
                print(f"FAILED {futs[f]}: {exc}", flush=True)
                with open(ROOT / "results/holdout/DEVIATIONS.md", "a") as fh:
                    fh.write(f"- run failure {futs[f]}: {str(exc)[:300]}\n")
                continue
            target = pair_file(*futs[f], phase)
            tmp = target.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(res))
            os.replace(tmp, target)  # atomic: a power cut cannot leave a half-written result
            done += 1
            print(f"holdout: {done}/{len(jobs)} new pairs", flush=True)
    if os.environ.get("NO_AGGREGATE"):
        return
    acc: dict[str, list] = {}
    for r in manifest:
        for c in CAPS:
            for ph in ("primary", "secondary"):
                fp = pair_file(r["trace"], c, ph)
                if fp.exists():
                    for k, v in json.loads(fp.read_text()).items():
                        acc.setdefault(k, []).extend(v)
    for k, rows in acc.items():
        fields = list(rows[0].keys())
        for r in rows:
            for key in r:
                if key not in fields:
                    fields.append(key)
        rows.sort(key=lambda r: (r.get("trace", ""), float(r.get("cap_frac", 0))))
        with open(RAW / f"{k}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {RAW / (k + '.csv')} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
