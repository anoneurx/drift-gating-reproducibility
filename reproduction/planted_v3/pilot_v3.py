#!/usr/bin/env python3
"""PILOT for planted control v3 (design exploration only; seeds 900+ are never reused in v3).

Explores generator families for which independent replay (P1) should overstate achievable gain:
the per-window advantage of one policy in phase X is paid for by that policy in phase Y.
For each candidate: P1 / P2 / P6 (stateaware, modern5, beam 4, beta 0) and the exact optimum
(--mode exhaustive), S3-FIFO = libCacheSim-conformant (--s3fifo lcs). W = 50,000, 8 windows.
Writes results/planted_control_v3/pilot.csv. Disclosed in PLANTED_CONTROL_V3_SPEC.md.
"""
import itertools
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "src/pathA_sim"
OUT = ROOT / "results/planted_control_v3"
W, NWIN = 50_000, 8
N = 444_444  # warm-up = N // 10 = 44,444; 8 full windows


def gen(family, a, b, C, wins_per_phase, seed):
    rng = np.random.default_rng([20261299, seed])
    H = np.arange(int(a * C))
    L = np.arange(10_000_000, 10_000_000 + int(b * C))
    warm = N // 10
    out, pos, nxt = [], 0, 20_000_000
    bounds = [0, warm] + [warm + (k + 1) * W * wins_per_phase for k in range(NWIN // wins_per_phase)]
    for k in range(len(bounds) - 1):
        n = bounds[k + 1] - bounds[k]
        typ = "H" if k % 2 == 0 else "L"
        if typ == "H":
            out.append(H[rng.integers(0, len(H), n)])
        elif family == "hot_loop":
            out.append(L[(np.arange(n) + pos) % len(L)])
            pos += n
        elif family == "hot_hot":  # second persistent hot set
            out.append(L[rng.integers(0, len(L), n)])
        elif family == "hot_loopscan":  # loop with 20% one-time pages
            m = rng.random(n) < 0.8
            x = np.empty(n, dtype=np.int64)
            x[m] = L[(np.arange(m.sum()) + pos) % len(L)]
            pos += int(m.sum())
            x[~m] = np.arange(nxt, nxt + (~m).sum())
            nxt += int((~m).sum())
            out.append(x)
    t = np.concatenate(out)
    assert len(t) == N, len(t)
    _, t = np.unique(t, return_inverse=True)
    return t.astype("<u4")


def sim(args):
    p = subprocess.run([str(SIM), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-300:])


def one(cfg):
    family, a, b, C, wpp, seed = cfg
    t = gen(family, a, b, C, wpp, seed)
    with tempfile.TemporaryDirectory(dir=os.environ.get("PV3_TMP")) as td:
        td = Path(td)
        t.tofile(td / "t.bin")
        common = ["--trace", td / "t.bin", "--C", C, "--np", int(t.max()) + 1, "--window", W, "--s3fifo", "lcs",
                  "--label", f"{family}_{a}_{b}_{C}_{wpp}_{seed}"]
        sim(["--mode", "stateaware", "--state-pools", "modern5", "--beam", 4, "--cost-fracs", 0, *common,
             "--out-prefix", td / "h"])
        sim(["--mode", "exhaustive", "--state-pools", "modern5", *common, "--out-prefix", td / "x"])
        sa = pd.read_csv(td / "h_stateaware.csv").iloc[0]
        ex = pd.read_csv(td / "x_exhaustive.csv").iloc[0]
    r = dict(family=family, a=a, b=b, C=C, wins_per_phase=wpp, seed=seed,
             best_static=sa.best_static_policy, p1=sa.best_static_miss_ratio - sa.independent_miss_ratio,
             p2=sa.best_static_miss_ratio - sa.independent_live_miss_ratio, p6=sa.stateaware_gain_vs_best_static,
             exact=ex.exact_gain_vs_best_static, exact_sched=ex.schedule, nodes=ex.nodes, p1_sched=sa.schedule)
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("exact_sched", "p1_sched")},
          flush=True)
    return r


def main():
    grid = list(itertools.product(["hot_loop", "hot_hot", "hot_loopscan"], [0.5, 0.7, 0.9], [0.5, 0.8, 1.2],
                                  [1000, 2000], [1], [900]))
    name = "pilot.csv"
    if len(sys.argv) > 1 and sys.argv[1] == "round2":  # larger caches, new pilot seed 901
        grid = [(f, a, b, C, 1, 901) for (f, a, b) in [("hot_loop", 0.9, 0.5), ("hot_loop", 0.9, 0.8),
                ("hot_loopscan", 0.9, 0.5), ("hot_loop", 0.7, 1.2)] for C in (4000, 6000)]
        name = "pilot_round2.csv"
    elif len(sys.argv) > 1:
        grid = grid[: int(sys.argv[1])]
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "2"))) as ex:
        rows = list(ex.map(one, grid))
    pd.DataFrame(rows).to_csv(OUT / name, index=False)


if __name__ == "__main__":
    main()
