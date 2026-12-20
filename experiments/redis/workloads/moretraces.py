"""R7a: 90 further public block traces (docs/PLAN_R7.md). The rule looks only at the number of requests and of distinct
keys. Writes traces/r7/*.npy and selection.json. A repeated call skips volumes that were already looked at.
Usage: python -m experiments.redis.workloads.moretraces [cloudphysics|tencent|alibaba ...]
"""
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import realtraces as rt
from .newtraces import DIR as R6

DIR = R6.parent / "r7"
S3 = "https://cache-datasets.s3.amazonaws.com/"
PRE = "cache_dataset_oracleGeneral/"
REQ, KEEP, LOOK = 1_000_000, 30, 300
FOLDER = {"cloudphysics": "2015_cloudphysics/", "tencent": "2020_tencentBlock/", "alibaba": "2020_alibabaBlock/"}


def listing(folder):
    out, tok = [], None
    while True:
        u = S3 + "?list-type=2&prefix=" + urllib.parse.quote(PRE + folder) + (f"&continuation-token={urllib.parse.quote(tok)}" if tok else "")
        t = urllib.request.urlopen(u, timeout=60).read().decode()
        out += re.findall(r"<Key>([^<]*\.zst)</Key>", t)
        m = re.search(r"<NextContinuationToken>([^<]*)", t)
        if not m:
            return out
        tok = m[1]


def order(src, keys):
    if src == "cloudphysics":
        n = {int(re.search(r"/w(\d+)\.", k)[1]): k for k in keys}
        return [n[i] for i in sorted(n) if i >= 13]
    return sorted(keys, key=lambda k: hashlib.sha256(k.split("/")[-1].encode()).hexdigest())


def fetch(key):
    size = REQ * rt.REC.itemsize
    for _ in range(3):
        p = subprocess.run(f"set -o pipefail; curl -sSfL --max-time 600 '{S3}{key}' | zstd -dcq 2>/dev/null | head -c {size}",
                           shell=True, executable="/bin/bash", capture_output=True)
        if len(p.stdout) == size or p.returncode == 0:      # a closed pipe after enough data is fine
            break
    else:
        raise RuntimeError(f"{key}: {p.stderr[-200:]}")
    ids = np.frombuffer(p.stdout[:len(p.stdout) // rt.REC.itemsize * rt.REC.itemsize], dtype=rt.REC)["id"]
    return np.unique(ids, return_inverse=True)[1].astype(np.int64), hashlib.sha256(p.stdout).hexdigest()


def collect(src):
    log = DIR / f"{src}.jsonl"
    seen = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    todo = order(src, listing(FOLDER[src]))[:LOOK]
    with ThreadPoolExecutor(6) as ex, log.open("a") as fh:
        i = len(seen)
        while i < len(todo) and sum(e["selected"] for e in seen) < KEEP:
            part = todo[i:i + 6]
            for key, (ids, sha) in zip(part, ex.map(fetch, part)):
                d, kept = len(np.unique(ids)), sum(e["selected"] for e in seen)
                if kept >= KEEP:
                    break
                name = f"{src}_{key.split('/')[-1].split('.')[0].replace('tencentBlock_', '').replace('alibabaBlock_', '')}"
                e = {"trace": name, "source": src, "file": key, "requests": len(ids), "distinct": d, "source_sha256": sha,
                     "selected": len(ids) >= REQ and d / max(1, len(ids)) <= rt.MAX_DISTINCT}
                if e["selected"]:
                    np.save(DIR / f"{name}.npy", ids)
                    e["npy_sha256"] = hashlib.sha256((DIR / f"{name}.npy").read_bytes()).hexdigest()
                seen.append(e)
                fh.write(json.dumps(e) + "\n")
                fh.flush()
                print(name, len(ids), d, e["selected"], flush=True)
            i = len(seen)
    return seen


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    for src in sys.argv[1:] or FOLDER:
        collect(src)
    logs = [DIR / f"{s}.jsonl" for s in FOLDER]
    if all(p.exists() for p in logs):
        c = [json.loads(x) for p in logs for x in p.read_text().splitlines()]
        (DIR / "selection.json").write_text(json.dumps({"rule": {"first_requests": REQ, "max_distinct_per_request": rt.MAX_DISTINCT,
                                                                 "keep_per_source": KEEP}, "candidates": c}, indent=1) + "\n")
        print({s: (sum(e["selected"] for e in c if e["source"] == s), sum(e["source"] == s for e in c)) for s in FOLDER})


if __name__ == "__main__":
    main()
