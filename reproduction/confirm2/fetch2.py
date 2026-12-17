#!/usr/bin/env python3
"""Second confirmatory corpus: seeded selection + streaming conversion (PREREG_CONFIRMATION2.md, Sec. 1).

Reuses eligible() and fetch() of reproduction/holdout/select_and_fetch.py unchanged (same listing, same
5M-request prefixes, same acceptance rule). Keys drawn for the first held-out study are excluded.
Outputs: traces_confirm2/*.bin (not in git), results/confirm2/{manifest,selection_log}.csv.
"""
import csv
import hashlib
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/holdout"))
import select_and_fetch as S  # noqa: E402

OUTDIR, RES = ROOT / "traces_confirm2", ROOT / "results/confirm2"
QUOTA = {"msr": None, "cloudphysics": 12, "twitter": 12, "alibabaBlock": 12, "tencentBlock": 12}
BASE_SEED = 20261213
S.RES = RES


def main():
    OUTDIR.mkdir(exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    used = {r["key"] for r in csv.DictReader(open(ROOT / "results/holdout/selection_log.csv"))}
    manifest, log = [], []
    for s, (stratum, prefix, rx, _) in enumerate(S.STRATA[:5]):
        k = QUOTA[stratum]
        keys = [x for x in S.eligible(prefix, rx) if x not in used]
        accepted = 0
        for j in np.random.default_rng([BASE_SEED, s]).permutation(len(keys)):
            if k is not None and accepted >= k:
                break
            key = keys[j]
            name = f"{stratum}__{key.rsplit('/', 1)[1].split('.oracleGeneral')[0]}"
            path = OUTDIR / f"{name}.bin"
            refs = None
            for attempt in range(5):  # a network error is retried; it is a logged rejection only after 5 tries
                try:
                    if path.exists():
                        refs = np.fromfile(path, dtype="<u4")
                        wss = int(refs.max()) + 1
                    else:
                        refs, wss = S.fetch(key)
                    break
                except Exception as exc:
                    err = str(exc)[:200]
                    print(f"[{stratum}] {name}: attempt {attempt + 1}: {err}", flush=True)
                    time.sleep(20 * (attempt + 1))
            if refs is None:
                log.append(dict(stratum=stratum, key=key, decision="rejected", reason=f"fetch_error:{err}"))
                S.save(manifest, log)
                continue
            if len(refs) < S.N_MIN or wss < S.WSS_MIN:
                log.append(dict(stratum=stratum, key=key, decision="rejected", reason=f"n={len(refs)} wss={wss}"))
                print(f"[{stratum}] {name}: rejected n={len(refs)} wss={wss}", flush=True)
                S.save(manifest, log)
                continue
            data = refs.astype("<u4").tobytes()
            if not path.exists():
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(data)
                tmp.replace(path)
            accepted += 1
            log.append(dict(stratum=stratum, key=key, decision="accepted", reason=""))
            manifest.append(dict(trace=name, family=name, stratum=stratum, key=key, path=str(path.relative_to(ROOT)),
                                 refs=len(refs), wss=wss, sha256=hashlib.sha256(data).hexdigest()))
            print(f"[{stratum}] {name}: accepted n={len(refs)} wss={wss}", flush=True)
            S.save(manifest, log)
    print(f"SELECTION DONE accepted {len(manifest)} traces", flush=True)


if __name__ == "__main__":
    main()
