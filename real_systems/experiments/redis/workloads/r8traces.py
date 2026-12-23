"""R8a: 50 further public block traces (docs/PLAN_R8.md). The same lists, order and rule as R7a
(moretraces.py), continued after the last volume that R7a examined: the next 25 that pass from Tencent and
from Alibaba. Writes traces/r8/*.npy and selection.json. A repeated call skips volumes already looked at.
Usage: python -m experiments.redis.workloads.r8traces
"""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import moretraces as mt
from . import realtraces as rt

DIR = mt.DIR.parent / "r8"
KEEP, LOOK = 25, 300
SOURCES = ("tencent", "alibaba")


def collect(src):
    done = len((mt.DIR / f"{src}.jsonl").read_text().splitlines())       # volumes R7a examined
    log = DIR / f"{src}.jsonl"
    seen = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    todo = mt.order(src, mt.listing(mt.FOLDER[src]))[done:done + LOOK]
    used = {json.loads(x)["file"] for x in (mt.DIR / f"{src}.jsonl").read_text().splitlines()}
    assert not used & set(todo)
    with ThreadPoolExecutor(6) as ex, log.open("a") as fh:
        i = len(seen)
        while i < len(todo) and sum(e["selected"] for e in seen) < KEEP:
            part = todo[i:i + 6]
            for key, (ids, sha) in zip(part, ex.map(mt.fetch, part)):
                if sum(e["selected"] for e in seen) >= KEEP:
                    break
                d = len(np.unique(ids))
                name = f"{src}_{key.split('/')[-1].split('.')[0].replace('tencentBlock_', '').replace('alibabaBlock_', '')}"
                e = {"trace": name, "source": src, "file": key, "requests": len(ids), "distinct": d, "source_sha256": sha,
                     "selected": len(ids) >= mt.REQ and d / max(1, len(ids)) <= rt.MAX_DISTINCT}
                if e["selected"]:
                    np.save(DIR / f"{name}.npy", ids)
                    e["npy_sha256"] = hashlib.sha256((DIR / f"{name}.npy").read_bytes()).hexdigest()
                seen.append(e)
                fh.write(json.dumps(e) + "\n")
                fh.flush()
                print(name, len(ids), d, e["selected"], flush=True)
            i = len(seen)


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    for src in SOURCES:
        collect(src)
    c = [json.loads(x) for s in SOURCES for x in (DIR / f"{s}.jsonl").read_text().splitlines()]
    (DIR / "selection.json").write_text(json.dumps({"rule": {"first_requests": mt.REQ, "max_distinct_per_request": rt.MAX_DISTINCT,
                                                             "keep_per_source": KEEP, "continues": "R7a"}, "candidates": c}, indent=1) + "\n")
    print({s: (sum(e["selected"] for e in c if e["source"] == s), sum(e["source"] == s for e in c)) for s in SOURCES})


if __name__ == "__main__":
    main()
