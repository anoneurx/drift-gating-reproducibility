#!/usr/bin/env python3
"""Remaining S3-FIFO-dependent held-out analyses with the libCacheSim-conformant S3-FIFO (HAP_S3FIFO=lcs):
C1 WAKMan audit, its 10-configuration broadening, and the C3 ghost-transfer check. The original runners are
imported unchanged; only the output directory differs (results/lcs_primary/{c1,c1_broaden,c3}). Resumable:
rows torn by a power cut are dropped and recomputed."""
import csv
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ["HAP_S3FIFO"] = "lcs"
LCS = ROOT / "results/lcs_primary"
WORKERS = int(os.environ.get("WORKERS", "8"))


def load(path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = m  # so that worker processes can import the job function
    spec.loader.exec_module(m)
    return m


def repair(path, cols):
    if not path.exists():
        return
    with open(path, newline="", errors="replace") as fh:
        rows = [r for r in csv.DictReader(fh) if None not in r and all(v not in (None, "") for v in r.values())]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main():
    cxx = ["g++", "-O2", "-std=c++17", "-o"]
    for b in ("reproduction/c1_published_switching/wak_audit", "reproduction/c1_broaden/wak_broaden",
              "src/ghost_migration_study"):
        subprocess.run(cxx + [str(ROOT / b), str(ROOT / (b + ".cpp"))], check=True)
    c1 = load(ROOT / "reproduction/c1_published_switching/run_c1.py")
    c1.OUT = LCS / "c1"
    c1.OUT.mkdir(parents=True, exist_ok=True)
    for name, W, light in (("pairs.csv", 50000, False), ("pairs_w10000.csv", 10000, True),
                           ("pairs_w250000.csv", 250000, True)):
        repair(c1.OUT / name, c1.COLS + ["cap_frac", "stratum"])
        c1.run(name, W, light, WORKERS)
    br = load(ROOT / "reproduction/c1_broaden/run_broaden.py")
    br.OUT = LCS / "c1_broaden"
    br.OUT.mkdir(parents=True, exist_ok=True)
    for pool, W in br.CONFIGS:
        repair(br.OUT / f"pairs_{pool}_w{W}.csv", br.cols(pool) + ["cap_frac", "stratum"])
        br.run(pool, W, WORKERS)
    subprocess.run([sys.executable, str(ROOT / "reproduction/c3_ghost_migration/run_c3.py"), "modern6", str(WORKERS)],
                   check=True, env=dict(os.environ, C3_OUT="results/lcs_primary/c3"))
    print("followups: done", flush=True)


if __name__ == "__main__":
    main()
