"""R5d: public production traces (Twitter cache samples, MSR Cambridge block traces).

prepare() downloads the candidates named in the plan, verifies or records their hashes, applies the
selection rule (trace-only properties, no cache result) and writes traces/real/selection.json.
Usage: python -m experiments.redis.workloads.realtraces
"""
import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path

import numpy as np

DIR = Path(__file__).resolve().parents[1] / "traces" / "real"
COMMIT = "1c503676d6972d4394a360e09162149a6c00f516"  # github.com/twitter/cache-trace
TW = "https://raw.githubusercontent.com/twitter/cache-trace/{}/samples/2020Mar/cluster{:03d}"
MSR = "https://cache-datasets.s3.amazonaws.com/cache_dataset_oracleGeneral/2007_msr/{}.oracleGeneral.zst"
MAX_REQ, MIN_REQ, MAX_DISTINCT = 1_000_000, 500_000, 0.4
N_TWITTER, N_MSR = 10, 4
MSR_NAMES = ["msr_hm_0", "msr_prn_0", "msr_prn_1", "msr_proj_0", "msr_proj_4", "msr_prxy_0", "msr_usr_2", "msr_web_2"]
REC = np.dtype([("t", "<u4"), ("id", "<u8"), ("size", "<u4"), ("next", "<i8")])


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def twitter(n, git_sha):
    data = urllib.request.urlopen(TW.format(COMMIT, n), timeout=120).read()
    if blob_sha(data) != git_sha:
        raise RuntimeError(f"cluster{n:03d}: git blob hash mismatch")
    ids, out = {}, []
    for line in data.split(b"\n"):
        f = line.split(b",")
        # key may contain commas; op is the second field from the right
        if len(f) >= 7 and f[-2] in (b"get", b"gets"):
            out.append(ids.setdefault(b",".join(f[1:-5]), len(ids)))
            if len(out) == MAX_REQ:
                break
    return np.array(out, dtype=np.int64), hashlib.sha256(data).hexdigest()


def msr(name):
    p = DIR / f"{name}.zst"
    urllib.request.urlretrieve(MSR.format(name), p)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    z = subprocess.Popen(["zstd", "-dc", str(p)], stdout=subprocess.PIPE)
    raw = z.stdout.read(MAX_REQ * REC.itemsize)
    z.kill()
    p.unlink()
    ids = np.frombuffer(raw, dtype=REC)["id"]
    return np.unique(ids, return_inverse=True)[1].astype(np.int64), sha


def prepare():
    DIR.mkdir(parents=True, exist_ok=True)
    tree = json.loads(subprocess.run(["gh", "api", f"repos/twitter/cache-trace/git/trees/{COMMIT}?recursive=1"],
                                     capture_output=True, check=True).stdout)["tree"]
    blobs = {int(e["path"][-3:]): e["sha"] for e in tree if e["path"].startswith("samples/2020Mar/cluster")}
    cand, kept = [], {"twitter": 0, "msr": 0}

    def consider(src, name, ids, sha, limit):
        d = len(np.unique(ids))
        ok = len(ids) >= MIN_REQ and d / max(1, len(ids)) <= MAX_DISTINCT
        e = {"trace": name, "source": src, "requests": len(ids), "distinct": d,
             "distinct_fraction": round(d / max(1, len(ids)), 4), "source_sha256": sha, "selected": bool(ok)}
        if ok:
            kept[src] += 1
            np.save(DIR / f"{name}.npy", ids)
            e["npy_sha256"] = hashlib.sha256((DIR / f"{name}.npy").read_bytes()).hexdigest()
        cand.append(e)
        print(e, flush=True)
        return kept[src] >= limit
    for n in sorted(blobs):
        if consider("twitter", f"twitter_{n:03d}", *twitter(n, blobs[n]), N_TWITTER):
            break
    for name in MSR_NAMES:
        if consider("msr", name, *msr(name), N_MSR):
            break
    (DIR / "selection.json").write_text(json.dumps(
        {"twitter_commit": COMMIT, "rule": {"max_requests": MAX_REQ, "min_requests": MIN_REQ,
                                            "max_distinct_fraction": MAX_DISTINCT}, "candidates": cand}, indent=1) + "\n")


if __name__ == "__main__":
    prepare()
