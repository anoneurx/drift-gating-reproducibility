#!/usr/bin/env python3
"""Realistic drift-detection study on composite real-trace segments.

A single real trace usually has no sustained internal regime change, so it is a
poor detection benchmark. Here we build **composite traces** by splicing
segments from two different real applications at a known boundary ``L`` chosen
so that ``L % window != 0`` (the change is *not* aligned to a decision epoch).
Two scenarios:

  abrupt   : A[0:L] followed by B
  gradual  : A[0:L], a 20k-reference transition that mixes A and B with rising
             B-probability, then B

The simulator emits the per-window S3-FIFO miss-ratio series under the composite.
Detectors (CUSUM, Page-Hinkley, two-window mean shift, periodic, random) are
calibrated on a train half and evaluated on a held-out half with
precision / recall / detection-delay / false-alarms, at equal-ish alarm budgets.

Writes ``part2/results/detection.csv`` and ``detection_composite.json``.

Usage: python3 part2/scripts/detection_study.py
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
ROOT = PART2.parent
BIN = ROOT / "src" / "pathA_sim"
MANIFEST = PART2 / "traces" / "manifest.csv"
RES = PART2 / "results"
TMP = RES / "_det_tmp"

sys.path.insert(0, str(HERE))
import detection_metrics as dm  # noqa: E402
from analyze_real_study import _cusum, _ph, _twowindow, _periodic, _random  # noqa: E402

W = 1000
CAP_FRAC = 0.05
TRANSITION = 20000


def load_manifest():
    with open(MANIFEST, newline="") as fh:
        return list(csv.DictReader(fh))


def pick_one_per_family(rows):
    seen, out = set(), []
    for r in rows:
        if r["family"] in seen:
            continue
        seen.add(r["family"])
        p = Path(r["path"])
        out.append((r["family"], p if p.is_absolute() else ROOT / p))
    return out


def build_composite(a_ids, b_ids, seed, gradual):
    rng = np.random.default_rng(seed)
    la = len(a_ids)
    lo = max(30000, int(0.25 * la))
    hi = min(la, 160000)
    if hi <= lo:
        lo, hi = 10000, max(20000, la)
    L = int(rng.integers(lo, hi))
    if L % W == 0:            # force a non-epoch-aligned onset
        L += 1234
    L = min(L, la - 1)
    A = a_ids[:L]
    off = int(A.max()) + 1 if A.size else 1
    B = (b_ids[:120000].astype(np.int64) + off).astype(np.uint32)
    if not gradual:
        comp = np.concatenate([A, B])
        return comp, L
    # gradual: rising-B mixture over a transition region, then pure B
    comp = list(A)
    pos_b = 0
    t = 0
    while t < TRANSITION and pos_b < len(B):
        take = int(rng.integers(500, 3000))
        frac = t / TRANSITION
        if rng.random() < frac and pos_b < len(B):
            chunk = B[pos_b:pos_b + take]
            pos_b += len(chunk)
        else:
            s = int(rng.integers(0, max(1, len(A) - take)))
            chunk = A[s:s + take]
        comp.extend(chunk.tolist())
        t += take
    comp.extend(B[pos_b:].tolist())
    # For the gradual scenario the regime is only balanced at the transition
    # midpoint, so that is the ground-truth onset (not the transition start).
    return np.asarray(comp, dtype=np.uint32), L + TRANSITION // 2


def run_windows(bin_path, label):
    ids = np.fromfile(bin_path, dtype="<u4")
    wss = int(np.unique(ids).size)
    cap = max(1, round(wss * CAP_FRAC))
    npages = int(ids.max()) + 1
    TMP.mkdir(parents=True, exist_ok=True)
    pref = TMP / label
    cmd = [str(BIN), "--mode", "windows", "--trace", str(bin_path), "--label", label,
           "--family", "composite", "--source", "controlled_composite",
           "--cap-frac", str(CAP_FRAC), "--C", str(cap), "--np", str(npages),
           "--window", str(W), "--out-prefix", str(pref)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())
    fp = Path(str(pref) + "_windows.csv")
    with open(fp, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for p in TMP.glob(label + "_*.csv"):
        p.unlink(missing_ok=True)
    rows.sort(key=lambda r: int(r["window_idx"]))
    x = np.array([float(r["s3fifo_mr"]) for r in rows])
    return x


def eval_detector(fn, cases, tol=2):
    rows = []
    for c in cases:
        rows.append({"trace": c["name"], "family": c["scenario"],
                     "total_refs": str(len(c["series"])),
                     "drift_refs": str(int(c["drift_ref"]) // W),
                     "alarm_refs": ";".join(map(str, fn(c["series"])))})
    return dm.summarize(rows, tol=tol)[0]


def main():
    rows = load_manifest()
    fams = pick_one_per_family(rows)
    if len(fams) < 4:
        print("need >=4 families", file=sys.stderr)
        return 2
    cases = []
    k = 0
    for i in range(len(fams) - 1):
        fa, pa = fams[i]
        fb, pb = fams[i + 1]
        a_ids = np.fromfile(pa, dtype="<u4")
        b_ids = np.fromfile(pb, dtype="<u4")
        for scenario, gradual in (("abrupt", False), ("gradual", True)):
            for seed in (11, 29, 47):
                comp, L = build_composite(a_ids, b_ids, seed + k, gradual)
                name = f"comp_{fa}_{fb}_{scenario}_s{seed}"
                binp = TMP / f"{name}.bin"
                TMP.mkdir(parents=True, exist_ok=True)
                comp.tofile(binp)
                x = run_windows(binp, name)
                binp.unlink(missing_ok=True)
                cases.append({"name": name, "scenario": scenario,
                              "series": x, "drift_ref": L})
                k += 1
    # train/test split by case index (deterministic)
    order = sorted(range(len(cases)), key=lambda i: cases[i]["name"])
    train = [cases[i] for j, i in enumerate(order) if j % 2 == 0]
    test = [cases[i] for j, i in enumerate(order) if j % 2 == 1]

    # How much does the splice actually move the observed signal? If the
    # pre/post means barely differ, no detector can succeed and the honest
    # conclusion is "the regime change is not observable at this granularity".
    def effect_size(c):
        x = c["series"]
        d = max(1, min(len(x) - 1, int(c["drift_ref"]) // W))
        pre = x[max(0, d - 10):d]
        post = x[d + 1:min(len(x), d + 11)]
        if pre.size < 3 or post.size < 3:
            return None
        sd = float(np.std(np.concatenate([pre, post]))) or 1e-9
        return {"raw": float(post.mean() - pre.mean()),
                "cohens_d": float((post.mean() - pre.mean()) / sd)}
    eff = {}
    for sc in ("abrupt", "gradual"):
        vals = [effect_size(c) for c in cases if c["scenario"] == sc]
        vals = [v for v in vals if v]
        if vals:
            eff[sc] = {"n": len(vals),
                       "mean_abs_raw_shift": float(np.mean([abs(v["raw"]) for v in vals])),
                       "mean_abs_cohens_d": float(np.mean([abs(v["cohens_d"]) for v in vals])),
                       "frac_abs_d_ge_0.8": float(np.mean([abs(v["cohens_d"]) >= 0.8 for v in vals]))}

    grid = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40]
    # A controller cannot re-evaluate more often than its minimum dwell, so
    # detection alarms are debounced to 20 windows (20k refs at W=1000).
    GAP = 20

    def cusum_std(x, h):
        sd = float(np.std(x)) or 1e-9
        z = (x - float(np.median(x))) / sd
        return _cusum(z, 0.5, h, min_gap=GAP)

    def ph_std(x, lam):
        sd = float(np.std(x)) or 1e-9
        z = (x - float(np.median(x))) / sd
        return _ph(z, 0.5, lam, min_gap=GAP)

    def tw_std(x, thresh):
        sd = float(np.std(x)) or 1e-9
        z = (x - float(np.median(x))) / sd
        return _twowindow(z, thresh, min_gap=GAP)

    def calibrate(factory, values, target=10.0):
        best, err = values[0], 1e9
        for g in values:
            o = eval_detector(lambda x, g=g: factory(x, g), train)
            far = o["far_per_1k"] if np.isfinite(o["far_per_1k"]) else 1e9
            if abs(far - target) < err:
                err, best = abs(far - target), g
        return best

    best_h = calibrate(cusum_std, grid)
    best_lam = calibrate(ph_std, [1, 1.5, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30])
    best_tw = calibrate(tw_std, [0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4])

    dets = [
        ("CUSUM", lambda x: cusum_std(x, best_h)),
        ("PageHinkley", lambda x: ph_std(x, best_lam)),
        ("TwoWindow", lambda x: tw_std(x, best_tw)),
        ("Periodic50", lambda x: _periodic(len(x), 50)),
        ("Random5pct", lambda x: _random(len(x), 0.05, 7)),
    ]
    results = {}
    rows_out = []
    for name, fn in dets:
        o = eval_detector(fn, test)
        results[name] = {k: (float(v) if isinstance(v, (int, float)) and np.isfinite(v)
                             else None) for k, v in o.items() if k != "delay_samples"}
        rows_out.append([name, o["precision"], o["recall"], o["delay_median"],
                         o["delay_mean"], o["far_per_1k"], o["n_drift"], o["n_fp"]])
    # oracle upper bound
    o = eval_detector(lambda x: [], test)  # placeholder to keep structure
    ob = []
    for c in test:
        ob.append({"trace": c["name"], "family": c["scenario"],
                   "total_refs": str(len(c["series"])),
                   "drift_refs": str(int(c["drift_ref"]) // W),
                   "alarm_refs": str(int(c["drift_ref"]) // W)})
    oo = dm.summarize(ob, tol=2)[0]
    results["OracleBoundary"] = {k: (float(v) if isinstance(v, (int, float)) and np.isfinite(v)
                                     else None) for k, v in oo.items() if k != "delay_samples"}
    rows_out.append(["OracleBoundary", oo["precision"], oo["recall"], oo["delay_median"],
                     oo["delay_mean"], oo["far_per_1k"], oo["n_drift"], oo["n_fp"]])

    RES.mkdir(parents=True, exist_ok=True)
    with open(RES / "detection.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["detector", "precision", "recall", "delay_median", "delay_mean",
                    "far_per_1k_windows", "n_drift", "n_fp"])
        w.writerows(rows_out)
    info = {"cusum_h": best_h, "ph_lambda": best_lam, "twowindow_thresh": best_tw,
            "window": W, "cap_frac": CAP_FRAC, "n_train": len(train),
            "n_test": len(test), "n_cases": len(cases), "scenarios": ["abrupt", "gradual"],
            "signal_effect": eff}
    (RES / "detection_composite.json").write_text(json.dumps(info, indent=2))
    print(json.dumps({"info": info, "detection": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
