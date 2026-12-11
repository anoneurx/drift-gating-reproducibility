#!/usr/bin/env python3
"""Run the pre-specified independent-source analyses (PREREG_INDEPENDENT_SOURCE2.md, Sec. 3-4).

Per (trace, capacity), with the unchanged simulator and the held-out runner's helpers:
  1. --mode all --modern6           -> static policy MRs + 17 pre-specified controllers (IC3)
  2. --mode stateaware --state-pools modern5,modern6 --beam 4 --cost-fracs 0,1  (IC1, IC2, IC4)
  3. support-matched Zipf control (alpha 1.1, seed _stable_seed(20261201, trace)),
     --state-pools modern5,modern6 --beam 1 --cost-fracs 0                     (IC5)
  4. WAKMan rule (reproduction/c1_published_switching/wak_audit, W=50,000)      (IW)
Per-pair results are cached in results/independent/raw/pairs/ (resumable, atomic writes).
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/holdout"))
sys.path.insert(0, str(ROOT / "reproduction/pathA_study"))
import run_holdout as H  # noqa: E402  (sim, read, W, CAPS)
from run_noise_floor import _stable_seed, generate_support_matched_control  # noqa: E402

RES = ROOT / "results/independent2"
RAW = RES / "raw"
PAIRS = RAW / "pairs"
WAK = ROOT / "reproduction/c1_published_switching/wak_audit"
WAK_COLS = ["trace", "C", "window", "nwin", "mr_lru", "mr_s3fifo", "mr_wak_live", "mr_wak_replay",
            "wak_switches", "wak_windows_s3fifo", "mr_wakwarm_live", "mr_wakwarm_replay",
            "wakwarm_switches", "p1_gain", "p6_gain", "p6_gain_raw", "p6_switches"]


def job(row, cap_frac):
    name, path, wss, n = row["trace"], ROOT / row["path"], int(row["wss"]), int(row["refs"])
    C = max(1, round(cap_frac * wss))
    H.TMP.mkdir(parents=True, exist_ok=True)
    out = {}
    with tempfile.TemporaryDirectory(dir=H.TMP) as td:
        td = Path(td)
        H.sim("all", path, name, row["family"], cap_frac, C, wss, td / "m6", ["--modern6"])
        out["policy"] = H.read(td / "m6_policy.csv")
        out["controllers_modern6"] = H.read(td / "m6_controllers.csv")
        H.sim("stateaware", path, name, row["family"], cap_frac, C, wss, td / "sa",
              ["--state-pools", "modern5,modern6", "--beam", "4", "--cost-fracs", "0,1"])
        out["state_aware"] = H.read(td / "sa_stateaware.csv")
        seed = _stable_seed(20261201, name)
        ctrl = generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
        cp = td / "zipf.bin"
        ctrl.tofile(cp)
        H.sim("stateaware", cp, name, row["family"], cap_frac, C, int(ctrl.max()) + 1, td / "p3",
              ["--state-pools", "modern5,modern6", "--beam", "1", "--cost-fracs", "0"])
        rows = H.read(td / "p3_stateaware.csv")
        for r in rows:
            r["control"] = "support_matched_zipf_a1.1"
            r["control_seed"] = seed
        out["p3_control"] = rows
    p = subprocess.run([str(WAK), "--trace", str(path), "--label", name, "--C", str(C),
                        "--window", str(H.W)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"wak {name} C={C}: {p.stderr[-300:]}")
    vals = p.stdout.strip().split(",")
    assert len(vals) == len(WAK_COLS), p.stdout
    out["wakman"] = [dict(zip(WAK_COLS, vals), cap_frac=f"{cap_frac:.2f}")]
    for v in out.values():
        for r in v:
            r["stratum"] = row["stratum"]
            r["family_group"] = row["family"]
    return out


def main():
    PAIRS.mkdir(parents=True, exist_ok=True)
    manifest = H.read(RES / "manifest.csv")
    jobs = [(r, c) for r in manifest for c in H.CAPS
            if not (PAIRS / f"{r['trace']}__{c:.2f}.json").exists()]
    print(f"independent: {len(jobs)} jobs", flush=True)
    done = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        futs = {ex.submit(job, r, c): (r["trace"], c) for r, c in jobs}
        for f in as_completed(futs):
            try:
                res = f.result()
            except Exception as exc:  # logged as a deviation, not dropped silently
                print(f"FAILED {futs[f]}: {exc}", flush=True)
                with open(RES / "DEVIATIONS.md", "a") as fh:
                    fh.write(f"- run failure {futs[f]}: {str(exc)[:300]}\n")
                continue
            tr, c = futs[f]
            target = PAIRS / f"{tr}__{c:.2f}.json"
            tmp = target.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(res))
            os.replace(tmp, target)
            done += 1
            print(f"independent: {done}/{len(jobs)}", flush=True)
    acc: dict[str, list] = {}
    for r in manifest:
        for c in H.CAPS:
            fp = PAIRS / f"{r['trace']}__{c:.2f}.json"
            if fp.exists():
                for k, v in json.loads(fp.read_text()).items():
                    acc.setdefault(k, []).extend(v)
    for k, rows in acc.items():
        fields = []
        for r in rows:
            for key in r:
                if key not in fields:
                    fields.append(key)
        with open(RAW / f"{k}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {RAW / (k + '.csv')} ({len(rows)} rows)", flush=True)


if __name__ == "__main__":
    main()
