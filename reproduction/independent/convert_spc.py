#!/usr/bin/env python3
"""Convert UMass SPC traces to per-ASU unit-size page traces (PREREG_INDEPENDENT_SOURCE.md, Sec. 2).

Record: ASU,LBA(512-byte sectors),size(bytes),opcode,timestamp[,...]. One reference per record to the
4 KiB page holding its first byte, keyed (ASU, page); reads and writes kept. Split by ASU in file
order; first 5,000,000 references per ASU; dense first-touch IDs per trace, little-endian uint32
(same format as traces_holdout/). Inclusion: refs >= 600,000 and WSS >= 2,000; if fewer than 10
ASUs qualify, the reference threshold falls once to 300,000 (logged as a deviation).
Writes traces_independent/<trace>.bin and results/independent/manifest.csv.
"""
import bz2
import csv
import hashlib
import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "traces_independent/raw"
OUTD = ROOT / "traces_independent"
RES = ROOT / "results/independent"
FILES = {"Financial1": "Financial", "Financial2": "Financial",
         "WebSearch1": "WebSearch", "WebSearch2": "WebSearch", "WebSearch3": "WebSearch"}
CAP = 5_000_000
MIN_REFS, MIN_REFS_FALLBACK, MIN_WSS, MIN_TRACES = 600_000, 300_000, 2_000, 10


def parse(name):
    """Return {asu: (ids array, wss)} for one file, capped at CAP refs per ASU."""
    per = {}
    with bz2.open(RAW / f"{name}.spc.bz2", "rt", errors="replace") as fh:
        for line in fh:
            parts = line.strip().split(",")
            if len(parts) < 5:
                continue
            try:
                asu, lba = int(parts[0]), int(parts[1])
            except ValueError:
                continue
            st = per.get(asu)
            if st is None:
                st = per[asu] = [array("I"), {}]
            ids, idmap = st
            if len(ids) >= CAP:
                continue
            page = (lba * 512) // 4096
            i = idmap.get(page)
            if i is None:
                i = idmap[page] = len(idmap)
            ids.append(i)
    return {a: (ids, len(m)) for a, (ids, m) in per.items()}


def main():
    OUTD.mkdir(exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    cands = []
    for name, fam in FILES.items():
        for asu, (ids, wss) in sorted(parse(name).items()):
            cands.append((name, fam, asu, ids, wss))
            print(f"{name} ASU {asu}: refs={len(ids)} wss={wss}", flush=True)
    thr = MIN_REFS
    sel = [c for c in cands if len(c[3]) >= thr and c[4] >= MIN_WSS]
    if len(sel) < MIN_TRACES:
        thr = MIN_REFS_FALLBACK
        sel = [c for c in cands if len(c[3]) >= thr and c[4] >= MIN_WSS]
        with open(RES / "DEVIATIONS.md", "a") as fh:
            fh.write(f"- Pre-specified fallback: fewer than {MIN_TRACES} ASUs had >= {MIN_REFS} refs; "
                     f"threshold lowered once to {thr}; {len(sel)} ASUs qualify.\n")
    rows = []
    for name, fam, asu, ids, wss in sel:
        trace = f"{name.lower()}__asu{asu}"
        path = OUTD / f"{trace}.bin"
        assert sys.byteorder == "little" and ids.itemsize == 4
        data = ids.tobytes()
        path.write_bytes(data)
        rows.append(dict(trace=trace, family=fam, stratum=name, key=f"{name}.spc ASU {asu}",
                         path=str(path.relative_to(ROOT)), refs=len(ids), wss=wss,
                         sha256=hashlib.sha256(data).hexdigest()))
    with open(RES / "manifest.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(RES / "selection_log.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "asu", "refs", "wss", "decision"])
        keep = {(r["stratum"], r["key"]) for r in rows}
        for name, fam, asu, ids, wss in cands:
            w.writerow([name, asu, len(ids), wss,
                        "accepted" if (name, f"{name}.spc ASU {asu}") in keep else "rejected"])
    print(f"threshold {thr}: {len(rows)} traces, "
          f"{sum(r['refs'] for r in rows)} refs, families {sorted({r['family'] for r in rows})}")


if __name__ == "__main__":
    main()
