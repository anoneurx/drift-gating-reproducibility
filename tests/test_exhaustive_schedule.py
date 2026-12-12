#!/usr/bin/env python3
"""--mode exhaustive must return the true minimum over all window-boundary schedules.

Brute force: every one of the 5^4 = 625 schedules of the modern5 pool on small phase-structured
traces is executed with --mode schedlive (same migration); the minimum must equal the exhaustive
optimum, and executing the exhaustive schedule must reproduce its miss count.
"""
import csv
import itertools
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "src/pathA_sim"
POOL = ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]


def run(args, td, tag):
    subprocess.run([str(SIM), *map(str, args), "--out-prefix", str(td / tag)], check=True, capture_output=True)
    return list(csv.DictReader(open(td / f"{tag}_{args[1]}.csv")))[0]


def trace(seed, C):
    rng = np.random.default_rng([20261212, seed])
    hot = np.arange(C // 2)
    loop = np.arange(10_000, 10_000 + int(1.4 * C))
    parts = []
    for k in range(5):  # warm-up part + 4 phases, alternating
        n = 444 if k == 0 else 1000
        if k % 2 == 0:
            parts.append(hot[rng.integers(0, len(hot), n)])
        else:
            parts.append(loop[np.arange(n) % len(loop)])
    return np.concatenate(parts).astype("<u4")


def main():
    ok = True
    for impl in ("pathA", "lcs"):
        for seed, C in ((1, 60), (2, 120)):
            with tempfile.TemporaryDirectory() as td:
                td = Path(td)
                t = trace(seed, C)
                t.tofile(td / "t.bin")
                common = ["--trace", td / "t.bin", "--C", C, "--np", int(t.max()) + 1, "--window", 1000,
                          "--s3fifo", impl]
                ex = run(["--mode", "exhaustive", "--state-pools", "modern5", *common], td, "ex")
                best = min(int(run(["--mode", "schedlive", "--schedule", "|".join(s), *common], td, "s")["total_miss"])
                           for s in itertools.product(POOL, repeat=4))
                rep = int(run(["--mode", "schedlive", "--schedule", ex["schedule"], *common], td, "r")["total_miss"])
                good = int(ex["exact_best_miss"]) == best == rep
                ok &= good
                print(f"{impl} seed={seed} C={C}: exhaustive={ex['exact_best_miss']} brute={best} "
                      f"replayed={rep} nodes={ex['nodes']} pruned={ex['pruned']} {'PASS' if good else 'FAIL'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
