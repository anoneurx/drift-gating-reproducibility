#!/usr/bin/env python3
"""Convert the second independent source (PREREG_INDEPENDENT_SOURCE2.md, Sec. 2) to pathA_sim traces.

Incremental and idempotent: re-run as raw files arrive. Every processed raw unit is cached in
traces_independent2/meta/<unit>.json; a WorldCup file is accepted only once every earlier file in the
pre-specified sample order has been processed (so "first 24 qualifying files in sample order" is applied
exactly as pre-specified). Outputs: traces_independent2/<trace>.bin (uint32 dense IDs, first-touch
order, first 1,000,000 references), <trace>.oracleGeneral.bin (libCacheSim, 24-byte <IQIq, size 1),
results/independent2/manifest.csv (all traces accepted so far) and selection_log.csv, and
traces_independent2/selection_status.json (which parts of the selection are final).
Inputs are untrusted; run with `python3 -I`.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import random
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAWD = ROOT / "traces_independent2" / "raw"
OUTD = ROOT / "traces_independent2"
META = OUTD / "meta"
RES = ROOT / "results" / "independent2"
PREFIX = 1_000_000
MIN_REFS, MIN_REFS_FALLBACK, MIN_WSS = 1_000_000, 300_000, 2_000
WC_KEEP, AZ_MIN_UNITS, AZ_MAX_UNITS = 24, 8, 24
SEED = 20261212
OTHER_WEB = {"NASA_access_log_Jul95.gz": ("NASA", "nasa_jul95"), "NASA_access_log_Aug95.gz": ("NASA", "nasa_aug95"),
             "clarknet_access_log_Aug28.gz": ("ClarkNet", "clarknet_aug28"),
             "clarknet_access_log_Sep4.gz": ("ClarkNet", "clarknet_sep4"),
             "usask_access_log.gz": ("Saskatchewan", "usask"), "calgary_access_log.gz": ("Calgary", "calgary")}
AZ = "azurefunctions_dataset2020_azurefunctions-accesses-2020.csv.bz2"
REQ = re.compile(rb'"[A-Za-z]+ (\S+)')


def complete(f: Path) -> bool:
    """Raw file is fully downloaded (the downloader renames .part only after success)."""
    return f.exists() and f.stat().st_size > 0 and not Path(str(f) + ".part").exists()


def write(trace, keys):
    codes, uniq = pd.factorize(pd.Series(keys[:PREFIX]), sort=False)  # first-appearance order
    ids = codes.astype("<u4")
    data = ids.tobytes()
    (OUTD / f"{trace}.bin").write_bytes(data)
    rec = np.zeros(len(ids), dtype=np.dtype([("t", "<u4"), ("id", "<u8"), ("sz", "<u4"), ("nx", "<i8")]))
    rec["t"] = np.arange(len(ids), dtype="<u4")
    rec["id"] = ids.astype("<u8") + 1
    rec["sz"] = 1
    rec["nx"] = -1
    (OUTD / f"{trace}.oracleGeneral.bin").write_bytes(rec.tobytes())
    return len(ids), int(len(uniq)), hashlib.sha256(data).hexdigest()


def cached(unit, fn):
    p = META / f"{unit}.json"
    if p.exists():
        return json.loads(p.read_text())
    m = fn()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(m))
    tmp.replace(p)
    return m


def wc_unit(name):
    def fn():
        raw = gzip.open(RAWD / name, "rb").read()
        n = len(raw) // 20
        obj = np.frombuffer(raw[: n * 20], dtype=">u4").reshape(n, 5)[:, 2].astype("<u4")
        m = dict(source="WorldCup", unit=name, records=int(n), trace=name.replace(".gz", "").lower())
        if n >= MIN_REFS:
            refs, wss, sha = write(m["trace"], obj)
            m.update(refs=refs, wss=wss, sha256=sha, qualifies=wss >= MIN_WSS)
        else:
            m.update(refs=int(n), wss=int(len(np.unique(obj))), qualifies=False)
        return m
    return cached(name.replace(".gz", ""), fn)


def web_unit(fname):
    src, trace = OTHER_WEB[fname]

    def fn():
        keys, bad = [], 0
        with gzip.open(RAWD / fname, "rb") as fh:
            for line in fh:
                mm = REQ.search(line)
                if mm:
                    keys.append(mm.group(1))
                else:
                    bad += 1
        m = dict(source=src, unit=fname, records=len(keys), unparsed=bad, trace=trace)
        if len(keys) >= MIN_REFS:
            refs, wss, sha = write(trace, keys)
            m.update(refs=refs, wss=wss, sha256=sha, qualifies=wss >= MIN_WSS)
        else:
            m.update(refs=len(keys), wss=len(set(keys)), qualifies=False)
        return m
    return cached(trace, fn)


def azure_units():
    def fn():
        cols = ["Timestamp", "AnonAppName", "AnonBlobName"]
        dt = {"AnonAppName": str, "AnonBlobName": str}
        counts = None
        for ch in pd.read_csv(RAWD / AZ, usecols=cols, chunksize=2_000_000, dtype=dt):
            c = ch.AnonAppName.value_counts()
            counts = c if counts is None else counts.add(c, fill_value=0)
        counts = counts.astype(int)
        thr, fallback = MIN_REFS, False
        qual = sorted(counts[counts >= thr].index)
        if len(qual) < AZ_MIN_UNITS:
            thr, fallback = MIN_REFS_FALLBACK, True
            qual = sorted(counts[counts >= thr].index)
        chosen = qual if len(qual) <= AZ_MAX_UNITS else sorted(random.Random(SEED).sample(qual, AZ_MAX_UNITS))
        cset, parts, pos = set(chosen), {a: [] for a in chosen}, 0
        for ch in pd.read_csv(RAWD / AZ, usecols=cols, chunksize=2_000_000, dtype=dt):
            ch = ch.assign(order=np.arange(pos, pos + len(ch)))
            pos += len(ch)
            for a, g in ch[ch.AnonAppName.isin(cset)].groupby("AnonAppName"):
                parts[a].append(g[["Timestamp", "order", "AnonBlobName"]])
        units = []
        for a in sorted(counts.index):
            n = int(counts[a])
            if n < MIN_REFS_FALLBACK:
                continue
            m = dict(source="Azure", unit=f"app {a}", records=n, trace=f"azure__{a}", in_sample=a in cset)
            if a in cset:
                g = pd.concat(parts[a]).sort_values(["Timestamp", "order"], kind="mergesort")
                refs, wss, sha = write(m["trace"], g.AnonBlobName.to_numpy())
                m.update(refs=refs, wss=wss, sha256=sha, qualifies=wss >= MIN_WSS)
            else:
                m.update(qualifies=False)
            units.append(m)
        return dict(threshold=thr, fallback=fallback, n_apps_ge_1M=int((counts >= MIN_REFS).sum()),
                    n_apps_total=int(len(counts)), total_rows=int(counts.sum()), units=units)
    return cached("azure", fn)


def main():
    META.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    status, metas, accepted = {}, [], []
    # WorldCup: in sample order, stop at the first file not yet on disk
    sample = (OUTD / "worldcup_sample40.txt").read_text().split()
    wc_acc, final = [], True
    for name in sample:
        if len(wc_acc) >= WC_KEEP:
            break
        if not complete(RAWD / name):
            final = False
            break
        m = wc_unit(name)
        metas.append(m)
        if m["qualifies"]:
            wc_acc.append(m)
    status["worldcup_final"] = final
    accepted += [dict(m, domain="W") for m in wc_acc]
    # other ITA web logs (independent of each other)
    web_final = True
    for fname in OTHER_WEB:
        if not complete(RAWD / fname):
            web_final = False
            continue
        m = web_unit(fname)
        metas.append(m)
        if m["qualifies"]:
            accepted.append(dict(m, domain="W"))
    status["other_web_final"] = web_final
    # Azure
    if complete(RAWD / AZ):
        az = azure_units()
        status["azure"] = {k: v for k, v in az.items() if k != "units"}
        for m in az["units"]:
            metas.append(m)
            if m.get("qualifies"):
                accepted.append(dict(m, domain="O"))
        status["azure_final"] = True
        if az["fallback"] and not (RES / ".azure_fallback_logged").exists():
            with open(RES / "DEVIATIONS.md", "a") as fh:
                fh.write(f"- Pre-specified Azure fallback: only {az['n_apps_ge_1M']} applications had >= {MIN_REFS} "
                         f"accesses (< {AZ_MIN_UNITS}); threshold lowered once to {az['threshold']}.\n")
            (RES / ".azure_fallback_logged").write_text("1")
    else:
        status["azure_final"] = False
    rows = [dict(trace=m["trace"], family=m["source"], stratum=m["source"], domain=m["domain"], key=m["unit"],
                 path=f"traces_independent2/{m['trace']}.bin", refs=m["refs"], wss=m["wss"], sha256=m["sha256"])
            for m in accepted]
    if rows:
        tmp = RES / "manifest.csv.tmp"
        with open(tmp, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        tmp.replace(RES / "manifest.csv")
    with open(RES / "selection_log.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "unit", "records", "wss", "decision"])
        acc = {m["trace"] for m in accepted}
        for m in metas:
            w.writerow([m["source"], m["unit"], m["records"], m.get("wss", ""),
                        "accepted" if m["trace"] in acc else "rejected"])
    status["n_accepted"] = len(rows)
    status["all_final"] = bool(status["worldcup_final"] and web_final and status["azure_final"])
    (OUTD / "selection_status.json").write_text(json.dumps(status, indent=1))
    print(json.dumps(status), flush=True)


if __name__ == "__main__":
    sys.exit(main())
