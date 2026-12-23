#!/usr/bin/env python3
"""Integrity check of cached held-out pair results.

A pair is complete only if every expected output has the expected row count and no
empty/missing field (a full /tmp made the simulator write empty or truncated CSVs
while exiting 0). With --quarantine, incomplete pair files are moved to
results/holdout/raw/quarantine/ so the runner recomputes them.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results/holdout/raw"
EXPECT = {
    "primary": {"policy": 21, "controllers_modern6": 25, "p3_control": 1, "state_aware": (2, 4)},
    "secondary": {"controllers_controller6": 25, "state_aware": 2},
}


def problems(path: Path, phase: str):
    try:
        d = json.loads(path.read_text())
    except Exception as exc:  # unreadable file
        return [f"unreadable: {exc}"]
    out = []
    for key, n in EXPECT[phase].items():
        rows = d.get(key)
        if rows is None:
            out.append(f"{key}: missing")
            continue
        ok = len(rows) in n if isinstance(n, tuple) else len(rows) == n
        if not ok:
            out.append(f"{key}: {len(rows)} rows (expected {n})")
        for r in rows:
            bad = [k for k, v in r.items() if k is None or v is None or v == ""]
            if bad:
                out.append(f"{key}: empty fields {bad[:3]}")
                break
    return out


def main():
    quarantine = "--quarantine" in sys.argv
    qdir = RAW / "quarantine"
    total = bad = 0
    for phase, sub in (("primary", "pairs"), ("secondary", "pairs_secondary")):
        for f in sorted((RAW / sub).glob("*.json")):
            total += 1
            pr = problems(f, phase)
            if pr:
                bad += 1
                print(f"INCOMPLETE {sub}/{f.name}: {'; '.join(pr)}")
                if quarantine:
                    qdir.mkdir(exist_ok=True)
                    f.rename(qdir / f"{sub}__{f.name}")
    print(f"checked {total} pair files: {bad} incomplete" + (" (quarantined)" if quarantine and bad else ""))
    return 1 if bad and not quarantine else 0


if __name__ == "__main__":
    sys.exit(main())
