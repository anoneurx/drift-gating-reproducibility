#!/usr/bin/env python3
"""Held-out corpus: seeded selection + streaming prefix conversion.

Implements Section 1 of PREREGISTRATION_HOLDOUT.md exactly.  Only the first
5,000,000 records of each selected object are streamed and decoded; object IDs
are mapped to dense uint32 IDs in first-touch order (size/op/time ignored).

Outputs: traces_holdout/<name>.bin (not in git), results/holdout/manifest.csv,
results/holdout/selection_log.csv
"""
from __future__ import annotations

import csv
import hashlib
import re
import struct
import sys
import urllib.request
from pathlib import Path

import numpy as np
import zstandard

ROOT = Path(__file__).resolve().parents[2]
LISTING = ROOT / "configs/holdout/bucket_listing_2026-12-09.txt"
BASE = "https://cache-datasets.s3.amazonaws.com/"
OUTDIR = ROOT / "traces_holdout"
RES = ROOT / "results/holdout"
REC = struct.Struct("<IQIq")
N_MAX = 5_000_000
N_MIN = 1_000_000
WSS_MIN = 10_000

# (stratum, prefix, eligibility regex on the file name, k or None for all)
STRATA = [
    ("msr", "cache_dataset_oracleGeneral/2007_msr/", r"^msr_.*\.oracleGeneral\.zst$", 8),
    ("cloudphysics", "cache_dataset_oracleGeneral/2015_cloudphysics/", r"^w\d+\.oracleGeneral\.bin\.zst$", 8),
    ("twitter", "cache_dataset_oracleGeneral/2020_twitter/", r"^cluster\d+\.oracleGeneral\.sample10\.zst$", 8),
    ("alibabaBlock", "cache_dataset_oracleGeneral/2020_alibabaBlock/", r"^alibabaBlock_\d+\.oracleGeneral\.zst$", 8),
    ("tencentBlock", "cache_dataset_oracleGeneral/2020_tencentBlock/", r"^tencentBlock_\d+\.oracleGeneral\.zst$", 8),
    ("metaStorage", "cache_dataset_oracleGeneral/2022_metaStorage/", r".*", None),
    ("metaCDN", "cache_dataset_oracleGeneral/2022_metaCDN/", r".*", None),
    ("wiki", "cache_dataset_oracleGeneral/2019_wiki/", r".*", None),
    ("tencentPhoto", "cache_dataset_oracleGeneral/2018_tencentPhoto/", r".*", None),
]
EXCLUDE = {"msr_hm_0.oracleGeneral.zst", "w08.oracleGeneral.bin.zst", "w09.oracleGeneral.bin.zst",
           "w10.oracleGeneral.bin.zst", "w64.oracleGeneral.bin.zst",
           "cluster10.oracleGeneral.sample10.zst"}


def eligible(prefix, rx):
    keys = []
    for line in LISTING.read_text().splitlines():
        key = line.split()[0]
        if not key.startswith(prefix):
            continue
        rest = key[len(prefix):]
        if "/" in rest or rest in EXCLUDE or not re.match(rx, rest) or rest.upper() == "README":
            continue
        keys.append(key)
    return sorted(keys)


def fetch(key):
    ids: dict[int, int] = {}
    out = np.empty(N_MAX, dtype="<u4")
    n = 0
    with urllib.request.urlopen(BASE + key, timeout=300) as resp:
        reader = zstandard.ZstdDecompressor().stream_reader(resp)
        buf = b""
        while n < N_MAX:
            chunk = reader.read(REC.size * 262144)
            if not chunk:
                break
            buf += chunk
            upto = len(buf) - len(buf) % REC.size
            for _ts, oid, _sz, _nx in REC.iter_unpack(buf[:upto]):
                idx = ids.get(oid)
                if idx is None:
                    idx = len(ids)
                    ids[oid] = idx
                out[n] = idx
                n += 1
                if n >= N_MAX:
                    break
            buf = buf[upto:]
    return out[:n], len(ids)


def save(manifest, log):
    for fn, rows in (("manifest.csv", manifest), ("selection_log.csv", log)):
        if rows:
            with open(RES / fn, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)


def main():
    OUTDIR.mkdir(exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    manifest, log = [], []
    for s, (stratum, prefix, rx, k) in enumerate(STRATA):
        keys = eligible(prefix, rx)
        order = np.random.default_rng([20261209, s]).permutation(len(keys)) if k else range(len(keys))
        accepted = 0
        for j in order:
            if k is not None and accepted >= k:
                break
            key = keys[j]
            fname = key.rsplit("/", 1)[1]
            name = f"{stratum}__{fname.split('.oracleGeneral')[0]}"
            path = OUTDIR / f"{name}.bin"
            try:
                if path.exists():  # resume: a prefix written by an earlier, interrupted run
                    refs = np.fromfile(path, dtype="<u4")
                    wss = int(refs.max()) + 1
                else:
                    refs, wss = fetch(key)
            except Exception as exc:  # network/decode failure is a logged rejection
                log.append(dict(stratum=stratum, key=key, decision="rejected", reason=f"fetch_error:{exc}"[:200]))
                print(f"[{stratum}] {fname}: fetch error {exc}", flush=True)
                continue
            if len(refs) < N_MIN or wss < WSS_MIN:
                log.append(dict(stratum=stratum, key=key, decision="rejected",
                                reason=f"n={len(refs)} wss={wss}"))
                print(f"[{stratum}] {fname}: rejected n={len(refs)} wss={wss}", flush=True)
                save(manifest, log)
                continue
            path = OUTDIR / f"{name}.bin"
            data = refs.tobytes()
            path.write_bytes(data)
            accepted += 1
            log.append(dict(stratum=stratum, key=key, decision="accepted", reason=""))
            manifest.append(dict(trace=name, family=name, stratum=stratum, key=key,
                                 path=str(path.relative_to(ROOT)), refs=len(refs), wss=wss,
                                 sha256=hashlib.sha256(data).hexdigest()))
            print(f"[{stratum}] {fname}: accepted n={len(refs)} wss={wss}", flush=True)
            save(manifest, log)
    print(f"accepted {len(manifest)} traces")


if __name__ == "__main__":
    sys.exit(main())
