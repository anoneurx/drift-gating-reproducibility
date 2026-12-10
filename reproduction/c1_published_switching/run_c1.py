#!/usr/bin/env python3
"""Run the C1 WAKMan audit (PREREG_C1_PUBLISHED_SWITCHING.md) on the 159 held-out pairs.
Primary (W=50k, P1+P6) and E2 interval sensitivity (W=10k, 250k, --light). Resumable."""
import csv, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "reproduction/c1_published_switching/wak_audit"
OUT = ROOT / "results/c1_published_switching"
COLS = ["trace", "C", "window", "nwin", "mr_lru", "mr_s3fifo", "mr_wak_live", "mr_wak_replay",
        "wak_switches", "wak_windows_s3fifo", "mr_wakwarm_live", "mr_wakwarm_replay",
        "wakwarm_switches", "p1_gain", "p6_gain", "p6_gain_raw", "p6_switches"]
CAPS = (0.01, 0.05, 0.10)


def job(row, f, W, light):
    C = max(1, round(f * int(row["wss"])))
    cmd = [str(BIN), "--trace", str(ROOT / row["path"]), "--label", row["trace"], "--C", str(C),
           "--window", str(W)] + (["--light"] if light else [])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{row['trace']} f={f} W={W}: {p.stderr[-300:]}")
    vals = p.stdout.strip().split(",")
    assert len(vals) == len(COLS), p.stdout
    return dict(zip(COLS, vals), cap_frac=f"{f:.2f}", stratum=row["stratum"])


def run(name, W, light, workers):
    path = OUT / name
    done = set()
    if path.exists():
        with open(path) as fh:
            done = {(r["trace"], r["cap_frac"]) for r in csv.DictReader(fh)}
    rows = list(csv.DictReader(open(ROOT / "results/holdout/manifest.csv")))
    todo = [(r, f) for r in rows for f in CAPS if (r["trace"], f"{f:.2f}") not in done]
    new = not path.exists()
    with open(path, "a", newline="") as fh, ProcessPoolExecutor(workers) as ex:
        w = csv.DictWriter(fh, fieldnames=COLS + ["cap_frac", "stratum"])
        if new:
            w.writeheader()
        futs = [ex.submit(job, r, f, W, light) for r, f in todo]
        for k, fu in enumerate(as_completed(futs), 1):
            w.writerow(fu.result()); fh.flush()
            print(f"{name}: {k}/{len(todo)}", flush=True)


if __name__ == "__main__":
    workers = int(os.environ.get("C1_WORKERS", "5"))
    run("pairs.csv", 50000, False, workers)
    run("pairs_w10000.csv", 10000, True, workers)
    run("pairs_w250000.csv", 250000, True, workers)
