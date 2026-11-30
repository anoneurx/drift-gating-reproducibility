#!/usr/bin/env python3
"""Real system-impact study with the userspace mmap prototype.

For one representative trace per application family this runs
``src/mem_policy_bench`` three times at 5% of the trace working-set size:

  lru                 LRU eviction (userspace-managed resident set)
  clock               CLOCK / second-chance eviction
  switch              alternates LRU <-> CLOCK every 50k references

It records real minor/major faults, measured miss ratio (faults per ref),
throughput, CPU ns/ref, fault-latency percentiles and peak RSS. It then:

  * cross-validates the measured fault rate against the simulator's LRU miss
    ratio for the same trace/capacity (does the model match reality?), and
  * quantifies the *system* cost of switching: extra faults and tail-latency
    inflation relative to the better static policy.

Two backing modes are exercised: ``anon`` (MAP_NORESERVE + MADV_DONTNEED, the
page-table/fault path) for all families, and ``file`` (real file + page-cache
eviction, i.e. major faults) for a small representative subset.

Writes ``part2/results/system_impact.csv`` and ``system_impact.json``.

Usage:
    python3 part2/scripts/run_system_impact.py
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
ROOT = PART2.parent
BIN = ROOT / "src" / "mem_policy_bench"
MANIFEST = PART2 / "traces" / "manifest.csv"
RES = PART2 / "results"
IOTMP = RES / "_sysio"

CAP_FRAC = 0.05
SWITCH_EVERY = 50000
FILE_SUBSET = ("sqlite", "git", "tar", "vm_kv")


def one_per_family(rows):
    seen, out = set(), []
    for r in rows:
        if r["family"] in seen:
            continue
        seen.add(r["family"])
        out.append(r)
    return out


def run(trace_path, cap, policy, mode, switch_every=0, backing=None):
    cmd = [str(BIN), "--trace", str(trace_path), "--cap", str(cap),
           "--policy", policy, "--mode", mode]
    if switch_every:
        cmd += ["--switch-every", str(switch_every)]
    if backing:
        cmd += ["--file", str(backing)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"bench failed ({proc.returncode}): {proc.stderr.strip()}")
    return list(csv.DictReader(io.StringIO(proc.stdout)))[0]


def main():
    if not BIN.exists():
        print(f"missing {BIN} (build it first)", file=sys.stderr)
        return 2
    RES.mkdir(parents=True, exist_ok=True)
    IOTMP.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, newline="") as fh:
        rows = list(csv.DictReader(fh))

    out_rows = []
    for r in one_per_family(rows):
        p = Path(r["path"])
        if not p.is_absolute():
            p = ROOT / p
        ids = np.fromfile(p, dtype="<u4")
        wss = int(np.unique(ids).size)
        cap = max(16, round(wss * CAP_FRAC))
        for policy, sw in (("lru", 0), ("clock", 0), ("lru", SWITCH_EVERY)):
            row = run(p, cap, policy, "anon", switch_every=sw)
            row["family"] = r["family"]
            row["mode_label"] = "switch" if sw else policy
            out_rows.append(row)
        # major-fault path for a representative subset only (real I/O)
        if r["family"] in FILE_SUBSET:
            backing = IOTMP / f"{r['trace']}.dat"
            row = run(p, cap, "lru", "file", backing=backing)
            row["family"] = r["family"]
            row["mode_label"] = "file-lru"
            out_rows.append(row)
            backing.unlink(missing_ok=True)

    # cross-validate measured fault rate with the simulator's miss ratio
    sim = {}
    pol_path = RES / "policy.csv"
    if pol_path.exists():
        with open(pol_path, newline="") as fh:
            for x in csv.DictReader(fh):
                if x["policy"] in ("LRU", "S3-FIFO") and x["cap_frac"] == "0.05":
                    sim[(x["trace"], x["policy"])] = float(x["miss_ratio"])

    anon = [x for x in out_rows if x["mode"] == "anon"]
    by = {}
    for x in anon:
        by.setdefault(x["trace"], {})[x["mode_label"]] = x
    cross = []
    for trace, d in by.items():
        if not {"lru", "clock", "switch"} <= set(d):
            continue
        measured = float(d["lru"]["faults_per_1k"]) / 1000.0
        stem = Path(trace).stem
        rec = {"trace": stem, "measured": measured}
        for pol in ("LRU", "S3-FIFO"):
            if (stem, pol) in sim:
                rec[f"sim_{pol}"] = sim[(stem, pol)]
        cross.append(rec)

    # switching overhead vs the better static policy
    switch_rows = []
    for trace, d in by.items():
        if not {"lru", "clock", "switch"} <= set(d):
            continue
        fl = float(d["lru"]["faults_per_1k"])
        fc = float(d["clock"]["faults_per_1k"])
        fs = float(d["switch"]["faults_per_1k"])
        switch_rows.append({
            "trace": trace,
            "faults_lru_per_1k": fl,
            "faults_clock_per_1k": fc,
            "faults_switch_per_1k": fs,
            "extra_faults_pct": 100.0 * (fs - min(fl, fc)) / max(1e-9, min(fl, fc)),
            "p999_lru_ns": float(d["lru"]["p999_ns"]),
            "p999_switch_ns": float(d["switch"]["p999_ns"]),
            "p999_ratio": float(d["switch"]["p999_ns"]) / max(1e-9, float(d["lru"]["p999_ns"])),
        })

    if out_rows:
        fields = list(out_rows[0].keys())
        with open(RES / "system_impact.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(out_rows)

    def summ(key):
        v = [float(x[key]) for x in anon]
        return {"mean": float(np.mean(v)), "median": float(np.median(v)),
                "max": float(np.max(v))}

    info = {
        "cap_frac": CAP_FRAC, "switch_every": SWITCH_EVERY,
        "n_families": len(by),
        "measured_faults_per_1k": summ("faults_per_1k"),
        "measured_miss_ratio_anon": {
            "mean": float(np.mean([float(x["faults_per_1k"]) / 1000.0 for x in anon])),
        },
        "cpu_ns_per_ref": {k: summ(k) for k in ("cpu_ns_per_ref",)},
        "p99_ns": summ("p99_ns"), "p999_ns": summ("p999_ns"),
        "cross_validation": cross,
        "switch_overhead": switch_rows,
    }
    if cross:
        err = [abs(c["measured"] - c["sim_LRU"]) for c in cross if "sim_LRU" in c]
        if err:
            info["cross_validation_mae_vs_LRU"] = float(np.mean(err))
            info["cross_validation_max_abs_vs_LRU"] = float(np.max(err))
    if switch_rows:
        info["switch_extra_faults_pct_mean"] = float(
            np.mean([x["extra_faults_pct"] for x in switch_rows]))
        info["switch_p999_ratio_median"] = float(
            np.median([x["p999_ratio"] for x in switch_rows]))
    (RES / "system_impact.json").write_text(json.dumps(info, indent=2))
    print(json.dumps({k: info[k] for k in (
        "n_families", "measured_faults_per_1k", "cross_validation_mae_vs_LRU",
        "switch_extra_faults_pct_mean", "switch_p999_ratio_median") if k in info},
        indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
