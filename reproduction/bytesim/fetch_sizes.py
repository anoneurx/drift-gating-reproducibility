#!/usr/bin/env python3
"""Object-size study data (PREREG_ADDENDUM_REALSYSTEM.md section B): re-stream the same 53 held-out objects'
first 5,000,000 records keeping the size field. Writes traces_holdout_sized/<trace>.size.bin (uint32 size per
request; the object's size at first appearance, fixed thereafter) and checks that the dense IDs reproduce the
existing traces_holdout/<trace>.bin exactly. Resumable; vectorised decode."""
from __future__ import annotations

import csv
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import zstandard

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://cache-datasets.s3.amazonaws.com/"
N_MAX = 5_000_000
OUT = ROOT / "traces_holdout_sized"
REC = np.dtype([("ts", "<u4"), ("id", "<u8"), ("sz", "<u4"), ("nx", "<i8")])


def fetch(row):
    out = OUT / f"{row['trace']}.size.bin"
    if out.exists():
        return row["trace"], "cached"
    raw = bytearray()
    need = N_MAX * REC.itemsize
    with urllib.request.urlopen(BASE + row["key"], timeout=300) as resp:
        rd = zstandard.ZstdDecompressor().stream_reader(resp)
        while len(raw) < need:
            ch = rd.read(1 << 24)
            if not ch:
                break
            raw += ch
    n = min(len(raw) // REC.itemsize, N_MAX)
    rec = np.frombuffer(bytes(raw[: n * REC.itemsize]), dtype=REC)
    uniq, first, inv = np.unique(rec["id"], return_index=True, return_inverse=True)
    order = np.argsort(first, kind="stable")          # dense IDs in first-touch order
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    dense = rank[inv].astype("<u4")
    ref = np.fromfile(ROOT / row["path"], dtype="<u4")
    if len(ref) != n or not np.array_equal(ref, dense):
        return row["trace"], "ID MISMATCH"
    size_first = rec["sz"][first].astype("<u4")        # per unique id (sorted-id order)
    sizes = size_first[inv]
    tmp = out.with_suffix(".tmp")
    sizes.astype("<u4").tofile(tmp)
    tmp.replace(out)
    return row["trace"], f"ok n={n} bytes_wss={int(size_first.astype(np.uint64).sum())}"


def main():
    OUT.mkdir(exist_ok=True)
    man = list(csv.DictReader(open(ROOT / "results/holdout/manifest.csv")))
    with ThreadPoolExecutor(int(os.environ.get("FETCH_WORKERS", "2"))) as ex:
        for t, s in ex.map(fetch, man):
            print(t, s, flush=True)


if __name__ == "__main__":
    sys.exit(main())
