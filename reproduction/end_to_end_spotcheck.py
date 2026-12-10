#!/usr/bin/env python3
"""End-to-end spot check: rerun src/pathA_sim from scratch (same arguments as run_study.py) for a few
(trace, capacity) pairs and compare every policy, oracle and controller count with the archived
results/raw CSVs. Timing columns (ns_per_ref, cpu, us_per_eval) are excluded; everything else must match
exactly, except randomised controllers' rows are reported separately.
Usage: python3 reproduction/end_to_end_spotcheck.py [trace:cap ...]"""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

R = Path(__file__).resolve().parents[1]
BIN = R / "src/pathA_sim"
DEFAULT = ["sqlite_oltp_scan_s101:0.05", "pdl_msr:0.01", "prog_bfs_s101:0.10"]
TIMING = {"ns_per_ref", "shadow_cpu_ns", "us_per_eval", "cpu_ns", "cpu_ns_per_ref"}


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def key(r, cols):
    return tuple(r[c] for c in cols)


def main():
    man = {r["trace"]: r for r in rows(R / "results/raw/manifest.csv")}
    pairs = sys.argv[1:] or DEFAULT
    tot = mism = 0
    for spec in pairs:
        t, cap = spec.split(":")
        m = man[t]
        C = dict(x.split(":") for x in m["capacities"].split(";"))[cap]
        with tempfile.TemporaryDirectory() as td:
            pref = Path(td) / "out"
            subprocess.run([str(BIN), "--mode", "all", "--trace", str(R / m["path"]), "--label", t,
                            "--family", m["family"], "--source", m["source"], "--cap-frac", cap, "--C", C,
                            "--np", m["np"], "--window", "50000", "--out-prefix", str(pref)],
                           check=True, capture_output=True)
            for tag, archive, kcols in (("policy", "oracle_policy.csv", ["policy"]),
                                        ("oracle_summary", "oracle_summary.csv", ["switch_cost"]),
                                        ("controllers", "controllers.csv", ["controller"])):
                new = rows(Path(f"{pref}_{tag}.csv"))
                old = {key(r, kcols): r for r in rows(R / "results/raw" / archive)
                       if r["trace"] == t and r["cap_frac"] == cap and r.get("window", "50000") == "50000"}
                for r in new:
                    o = old.get(key(r, kcols))
                    tot += 1
                    if o is None:
                        mism += 1
                        print(f"MISSING {t} {cap} {tag} {key(r, kcols)}")
                        continue
                    diff = [c for c in r if c not in TIMING and c in o and r[c] != o[c]]
                    if diff:
                        mism += 1
                        print(f"DIFF {t} {cap} {tag} {key(r, kcols)}: " +
                              ", ".join(f"{c} {o[c]}->{r[c]}" for c in diff[:4]))
    print(f"spotcheck: {tot} rows compared, {mism} differ")


if __name__ == "__main__":
    main()
