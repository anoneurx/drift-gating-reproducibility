"""C3 (exploratory): execute each held-out pair's beta=0 modern6 replay schedule
under lossy, native-ghost and history-ghost migration (src/ghost_migration_study).
Per-pair output is cached in results/c3_ghost_migration/pairs/ so runs resume."""
import csv, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "src/ghost_migration_study"
OUT = ROOT / os.environ.get("C3_OUT", "results/c3_ghost_migration") / "pairs"
OUT.mkdir(parents=True, exist_ok=True)
CAPS = (0.01, 0.05, 0.10)
POOL = sys.argv[1] if len(sys.argv) > 1 else "modern6"
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 6


def job(row, f):
    wss = int(row["wss"])
    C = max(1, round(f * wss))  # same rule as reproduction/holdout/run_holdout.py
    out = OUT / f"{POOL}__{row['trace']}__{f:.2f}.csv"
    if out.exists() and out.stat().st_size > 0:
        return out
    p = subprocess.run([str(BIN), "--trace", str(ROOT / row["path"]), "--label", row["trace"],
                        "--C", str(C), "--np", str(wss), "--window", "50000", "--pool", POOL],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{row['trace']} {f}: rc={p.returncode} {p.stderr[-300:]}")
    lines = p.stdout.strip().splitlines()
    header, vals = lines[0].split(","), lines[1].split(",")
    rec = dict(zip(header, vals))
    rec.update(stratum=row["stratum"], cap_frac=f"{f:.2f}")
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rec))
        w.writeheader(); w.writerow(rec)
    tmp.rename(out)
    return out


rows = list(csv.DictReader(open(ROOT / "results/holdout/manifest.csv")))
jobs = [(r, f) for r in rows for f in CAPS]
done = 0
with ThreadPoolExecutor(WORKERS) as ex:
    for fut in [ex.submit(job, r, f) for r, f in jobs]:
        fut.result(); done += 1
        if done % 20 == 0: print(f"{done}/{len(jobs)}", flush=True)
print("done", len(jobs))
