#!/usr/bin/env python3
"""Planted control v3: replay overstatement against a certified ground truth.

Synthetic, known ground truth; NOT a real-workload result. Design and criteria: PLANTED_CONTROL_V3_SPEC.md
(SHA-256 recorded in results/planted_control_v3/spec_record.txt before the first run).
Writes results/planted_control_v3/{planted_v3.csv, summary.json}.
"""
import json
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "src/pathA_sim"
OUT = ROOT / "results/planted_control_v3"
BASE_SEED = 20261212
W, NWIN, N = 50_000, 8, 444_444
CAPS, SEEDS = (4000, 6000), 3
THRESH = 0.02
POOL = "modern5"
ARMS = [("overstatement", "H", 0.9, "L", 0.5), ("overstatement", "H", 0.9, "L", 0.8),
        ("overstatement", "H", 0.9, "LS", 0.5), ("positive", "H", 0.7, "L", 1.2),
        ("negative", "H", 0.9, None, None), ("negative", "L", 0.8, None, None)]


def gen(t1, a, t2, b, C, idx):
    """Phases alternate t1, t2, ... (one per window, warm-up = first t1 phase); single type if t2 is None."""
    rng = np.random.default_rng([BASE_SEED, idx])
    sets = {"H": np.arange(int(a * C)) if t1 == "H" else None}
    loop_size = int((b if t2 else a) * C)
    L = np.arange(10_000_000, 10_000_000 + loop_size)
    warm = N // 10
    bounds = [0, warm] + [warm + (k + 1) * W for k in range(NWIN)]
    out, pos, nxt = [], 0, 20_000_000
    for k in range(len(bounds) - 1):
        n = bounds[k + 1] - bounds[k]
        typ = t1 if (t2 is None or k % 2 == 0) else t2
        if typ == "H":
            out.append(sets["H"][rng.integers(0, len(sets["H"]), n)])
        elif typ == "L":
            out.append(L[(np.arange(n) + pos) % len(L)])
            pos += n
        else:  # LS
            m = rng.random(n) < 0.8
            x = np.empty(n, dtype=np.int64)
            x[m] = L[(np.arange(int(m.sum())) + pos) % len(L)]
            pos += int(m.sum())
            x[~m] = np.arange(nxt, nxt + int((~m).sum()))
            nxt += int((~m).sum())
            out.append(x)
    t = np.concatenate(out)
    assert len(t) == N
    _, t = np.unique(t, return_inverse=True)
    return t.astype("<u4")


def sim(args):
    p = subprocess.run([str(SIM), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-300:])


def one(task):
    arm, t1, a, t2, b, C, s, idx = task
    label = f"v3_{arm}_{t1}{a}_{t2}{b}_C{C}_s{s}"
    t = gen(t1, a, t2, b, C, idx)
    with tempfile.TemporaryDirectory(dir=os.environ.get("PV3_TMP")) as td:
        td = Path(td)
        t.tofile(td / "t.bin")
        common = ["--trace", td / "t.bin", "--C", C, "--np", int(t.max()) + 1, "--window", W,
                  "--s3fifo", "lcs", "--label", label]
        sim(["--mode", "stateaware", "--state-pools", POOL, "--beam", 4, "--cost-fracs", 0, *common,
             "--out-prefix", td / "h"])
        sim(["--mode", "exhaustive", "--state-pools", POOL, *common, "--out-prefix", td / "x"])
        sa = pd.read_csv(td / "h_stateaware.csv").iloc[0]
        ex = pd.read_csv(td / "x_exhaustive.csv").iloc[0]
        sim(["--mode", "schedlive", "--schedule", ex.schedule, *common, "--out-prefix", td / "r"])
        rep = int(pd.read_csv(td / "r_schedlive.csv").iloc[0].total_miss)
    if rep != int(ex.exact_best_miss):
        raise RuntimeError(f"{label}: exhaustive schedule replays to {rep}, not {ex.exact_best_miss}")
    ev = float(ex.eval_refs)
    if abs(sa.best_static_miss_ratio - ex.best_static_miss / ev) > 1e-9:
        raise RuntimeError(f"{label}: best static differs between modes")
    r = dict(trace=label, arm=arm, phase1=t1, a=a, phase2=t2 or "", b=b if t2 else "", C=C, seed_index=idx,
             seed=f"[{BASE_SEED},{idx}]", best_static=sa.best_static_policy,
             best_static_mr=sa.best_static_miss_ratio,
             p1_gain=sa.best_static_miss_ratio - sa.independent_miss_ratio,
             p2_live_gain=sa.best_static_miss_ratio - sa.independent_live_miss_ratio,
             p6_gain=sa.stateaware_gain_vs_best_static, g_star=ex.exact_gain_vs_best_static,
             exhaustive_nodes=int(ex.nodes), exhaustive_pruned=int(ex.pruned),
             p1_schedule=sa.schedule, exact_schedule=ex.schedule, p6_schedule=None)
    print("done", label, {k: round(r[k], 4) for k in ("p1_gain", "p2_live_gain", "p6_gain", "g_star")}, flush=True)
    return r


def tasks():
    out, idx = [], 0
    for arm, t1, a, t2, b in ARMS:
        for C in CAPS:
            for s in range(SEEDS):
                out.append((arm, t1, a, t2, b, C, s, idx))
                idx += 1
    return out


def summarize(df):
    ov, pos, neg = df[df.arm == "overstatement"], df[df.arm == "positive"], df[df.arm == "negative"]
    planted = ov[(ov.p1_gain >= THRESH) & (ov.g_star < THRESH)]
    allset = df[(df.p1_gain >= THRESH) & (df.g_star < THRESH)]
    s = {"PV1_planting": {"n": int(len(ov)), "p1_ge_delta_and_gstar_lt_delta": int(len(planted)),
                          "pass": bool(len(planted) >= 0.8 * len(ov))}}
    n2 = int(len(allset))
    s["PV2_p2_catches"] = {"n": n2, "p2_lt_delta": int((allset.p2_live_gain < THRESH).sum()),
                           "pass": None if n2 == 0 else bool((allset.p2_live_gain < THRESH).sum() >= 0.8 * n2)}
    s["PV3_hap_verdict"] = {"n": n2, "p6_lt_delta": int((allset.p6_gain < THRESH).sum()),
                            "pass": None if n2 == 0 else bool((allset.p6_gain < THRESH).sum() >= 0.8 * n2)}
    q = pos[pos.g_star >= 0.04]
    s["PV4_sensitivity"] = {"n": int(len(q)), "p6_ge_delta": int((q.p6_gain >= THRESH).sum()),
                            "pass": None if len(q) == 0 else bool((q.p6_gain >= THRESH).sum() >= 0.8 * len(q))}
    s["PV5_specificity"] = {"n": int(len(neg)),
                            "all_below": bool(((neg.p1_gain < THRESH) & (neg.p6_gain < THRESH)
                                               & (neg.g_star < THRESH)).all()),
                            "max_p1": float(neg.p1_gain.max()), "max_p6": float(neg.p6_gain.max()),
                            "max_g_star": float(neg.g_star.max())}
    s["PV5_specificity"]["pass"] = s["PV5_specificity"]["all_below"]
    s["descriptive"] = {
        "overstatement_arm": {k: {"min": float(ov[k].min()), "mean": float(ov[k].mean()), "max": float(ov[k].max())}
                              for k in ("p1_gain", "p2_live_gain", "p6_gain", "g_star")},
        "overstatement_p1_minus_gstar_mean": float((ov.p1_gain - ov.g_star).mean()),
        "positive_arm": {k: {"min": float(pos[k].min()), "mean": float(pos[k].mean()), "max": float(pos[k].max())}
                         for k in ("p1_gain", "p2_live_gain", "p6_gain", "g_star")},
        "p6_equals_gstar": int((np.isclose(df.p6_gain, df.g_star, atol=1e-12)).sum()), "n_traces": int(len(df)),
        "max_p6_shortfall": float((df.g_star - df.p6_gain).max()),
        "exhaustive_nodes_max": int(df.exhaustive_nodes.max())}
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "2"))) as ex:
        rows = list(ex.map(one, tasks()))
    df = pd.DataFrame(rows).drop(columns=["p6_schedule"])
    df.to_csv(OUT / "planted_v3.csv", index=False)
    s = summarize(df)
    (OUT / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
