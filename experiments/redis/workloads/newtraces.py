"""R6: public traces that no earlier run used (docs/PLAN_R6.md). Selection looks only at the number of
requests and of distinct keys, never at a cache result. Writes traces/r6/*.npy and selection.json.
Usage: python -m experiments.redis.workloads.newtraces
"""
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import realtraces as rt

DIR = rt.DIR.parent / "r6"
S3 = "https://cache-datasets.s3.amazonaws.com/cache_dataset_oracleGeneral/"
N_TWITTER, N_MSR, N_CLOUD = 20, 5, 5
BLOCK_REQ, BLOCK_MIN = 3_000_000, 2_000_000
MSR = ["prn_1", "proj_1", "proj_2", "proj_4", "prxy_1", "src1_0", "src1_1", "usr_1", "usr_2", "web_2"]


def block(path):
    """First BLOCK_REQ requests; the hash is of the decompressed records that were used."""
    size = BLOCK_REQ * rt.REC.itemsize
    raw = subprocess.run(f"curl -sL '{S3}{path}' | zstd -dcq 2>/dev/null | head -c {size}", shell=True, capture_output=True).stdout
    ids = np.frombuffer(raw[:len(raw) // rt.REC.itemsize * rt.REC.itemsize], dtype=rt.REC)["id"]
    return np.unique(ids, return_inverse=True)[1].astype(np.int64), hashlib.sha256(raw).hexdigest()


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    tree = json.loads(subprocess.run(["gh", "api", f"repos/twitter/cache-trace/git/trees/{rt.COMMIT}?recursive=1"],
                                     capture_output=True, check=True).stdout)["tree"]
    blobs = {int(e["path"][-3:]): e["sha"] for e in tree if e["path"].startswith("samples/2020Mar/cluster")}
    groups = [
        ("twitter", N_TWITTER, rt.MIN_REQ, [(f"twitter_{n:03d}", lambda n=n: rt.twitter(n, blobs[n])) for n in sorted(blobs) if n >= 17]),
        ("msr", N_MSR, BLOCK_MIN, [(f"msr_{n}", lambda n=n: block(f"2007_msr/msr_{n}.oracleGeneral.zst")) for n in MSR]),
        ("cloudphysics", N_CLOUD, BLOCK_MIN, [(f"cloud_w{n:02d}", lambda n=n: block(f"2015_cloudphysics/w{n:02d}.oracleGeneral.bin.zst"))
                                              for n in range(1, 21)])]
    cand = []
    for src, limit, least, items in groups:
        kept = 0
        with ThreadPoolExecutor(4) as ex:
            for i in range(0, len(items), 4):
                part = items[i:i + 4]
                for (name, _), (ids, sha) in zip(part, ex.map(lambda x: x[1](), part)):
                    if kept >= limit:
                        break
                    d = len(np.unique(ids))
                    ok = len(ids) >= least and d / max(1, len(ids)) <= rt.MAX_DISTINCT
                    e = {"trace": name, "source": src, "requests": len(ids), "distinct": d, "source_sha256": sha, "selected": ok}
                    if ok:
                        kept += 1
                        np.save(DIR / f"{name}.npy", ids)
                        e["npy_sha256"] = hashlib.sha256((DIR / f"{name}.npy").read_bytes()).hexdigest()
                    cand.append(e)
                    print(name, len(ids), d, ok, flush=True)
                if kept >= limit:
                    break
    (DIR / "selection.json").write_text(json.dumps({
        "twitter_commit": rt.COMMIT, "rule": {"twitter_min_requests": rt.MIN_REQ, "block_first_requests": BLOCK_REQ,
        "block_min_requests": BLOCK_MIN, "max_distinct_fraction": rt.MAX_DISTINCT}, "candidates": cand}, indent=1) + "\n")


if __name__ == "__main__":
    main()
