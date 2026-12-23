#!/usr/bin/env python3
"""reproduction/pathA_study/run_libcachesim_validation.py

Matched libCacheSim validation runner (Task 2).

Current status: BLOCKED. libCacheSim is not installed in this environment and
the task forbids installing dependencies without owner approval. This script
therefore:

  * probes for libCacheSim (Python module and CLI),
  * refuses to run an unpinned/unavailable oracle,
  * writes a machine-readable blocked-status CSV without inventing any numbers,
  * exits 2 on the blocked path and 3 if libCacheSim is present but unpinned.

It never fabricates comparison rows. When the owner supplies a pinned
libCacheSim build and approves installation, implement the adapter between
``_probe_libcachesim`` and ``_write_blocked`` and freeze the version in
configs/libcachesim_validation.json.

Usage:
  python3 reproduction/pathA_study/run_libcachesim_validation.py [--check] [--out PATH]
"""
import argparse
import csv
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "libcachesim_validation.json"
DEFAULT_OUT = ROOT / "results" / "raw" / "libcachesim_validation.csv"

HEADER = [
    "status", "reason", "trace", "C", "policy",
    "pathA_eval_misses", "libcachesim_eval_misses", "diff",
]


def _probe_libcachesim():
    module = importlib.util.find_spec("libcachesim") is not None
    cli = [p for p in ("cachesim", "libCacheSim", "CacheSim") if shutil.which(p)]
    return {"python_module": module, "cli": cli}


def _write_blocked(out_path: Path, reason: str):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerow(["blocked", reason, "", "", "", "", "", ""])


def _validate_config(cfg):
    errs = []
    validated = set(cfg["policies"]["validated_by_independent_python_reference"])
    unvalidated = set(cfg["policies"]["unvalidated_externally"])
    if len(validated) != 7:
        errs.append(f"expected 7 validated policies, got {len(validated)}")
    if len(unvalidated) != 14:
        errs.append(f"expected 14 unvalidated policies, got {len(unvalidated)}")
    if validated & unvalidated:
        errs.append(f"policy appears in both lists: {sorted(validated & unvalidated)}")
    if len(validated | unvalidated) != 21:
        errs.append(f"expected 21 total policies, got {len(validated | unvalidated)}")
    pool = set(cfg["recommended_headline_pool"]["policies"])
    if not pool <= validated:
        errs.append(f"recommended pool has unvalidated policies: {sorted(pool - validated)}")
    for t in cfg["traces"]:
        for c in t["capacities"]:
            exp = c.get("expected_pathA_eval_misses", {})
            missing = validated - set(exp)
            if missing:
                errs.append(f"{t['name']} C={c['C']} missing expected values for {sorted(missing)}")
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="validate the frozen config only")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    out_path = args.out.resolve()
    cfg = json.loads(CONFIG.read_text())
    errs = _validate_config(cfg)
    if errs:
        print("CONFIG CHECK FAILED:")
        for e in errs:
            print("  -", e)
        return 1

    if args.check:
        print(f"CONFIG OK: {CONFIG.relative_to(ROOT)}")
        print(f"  validated={len(cfg['policies']['validated_by_independent_python_reference'])} "
              f"unvalidated={len(cfg['policies']['unvalidated_externally'])} "
              f"traces={len(cfg['traces'])}")
        return 0

    probe = _probe_libcachesim()
    if not probe["python_module"] and not probe["cli"]:
        reason = "libCacheSim not installed (no python module, no CLI); not installing without owner approval"
        _write_blocked(out_path, reason)
        print("BLOCKED:", reason)
        print(f"wrote blocked-status CSV: {out_path}")
        return 2

    pinned = cfg.get("libcachesim", {}).get("pinned_version")
    if not pinned:
        reason = f"libCacheSim detected ({probe}) but no pinned version/config is frozen"
        _write_blocked(out_path, reason)
        print("BLOCKED:", reason)
        print("The owner must supply a pinned version and approve the matched-trace adapter.")
        return 3

    # Intentionally unreachable until a pinned adapter is implemented and tested.
    print("libCacheSim detected and pinned, but the matched adapter is not implemented.")
    print("Refusing to emit unvalidated rows.")
    return 3


if __name__ == "__main__":
    sys.exit(main())
