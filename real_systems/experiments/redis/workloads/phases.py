"""R3 synthetic workloads with phase changes, and the HAP trace loader. Deterministic given seed."""
import hashlib
import subprocess
from pathlib import Path

import numpy as np

from . import hotset

SCAN_BASE = 10_000_000  # scan keys never collide with the keyspace


def popularity_shift(seed, p, window, n):
    """Hot set A before shift_at_window, a disjoint hot set B from then on."""
    rng = np.random.default_rng([seed, 7])
    perm = rng.permutation(p["keyspace"])
    a, b = perm[:p["hot_keys"]], perm[p["hot_keys"]:2 * p["hot_keys"]]
    hot = a if window < p["shift_at_window"] else b
    return hotset.window_requests(seed, window, n, p["keyspace"], hot, p["hot_fraction"])


def scan_bursts(seed, p, window, n):
    """Stable hot set; in burst windows burst_fraction of requests are a one-pass sequential scan
    over keys never requested before, interleaved with the normal traffic."""
    hot = hotset.hot_set(seed, p["keyspace"], p["hot_keys"])
    keys = hotset.window_requests(seed, window, n, p["keyspace"], hot, p["hot_fraction"])
    if window in p["burst_windows"]:
        rng = np.random.default_rng([seed, 9, window])
        pos = np.flatnonzero(rng.random(n) < p["burst_fraction"])
        start = SCAN_BASE + window * n
        keys = keys.copy()
        keys[pos] = start + np.arange(len(pos))
    return keys


def read_manifest(path):
    import csv
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def select_traces(manifest_rows, max_refs, suffix="_s101"):
    return [r for r in manifest_rows
            if r["source"].startswith("real_app_") and r["trace"].endswith(suffix)
            and int(r["refs"]) <= max_refs and r.get("sha256")]


def fetch_trace(repo, ref, row, dest_dir):
    """Download one trace bin with gh and verify its SHA-256 against the manifest."""
    dest = Path(dest_dir) / Path(row["path"]).name
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github.raw",
                               f"repos/{repo}/contents/{row['path']}?ref={ref}"],
                              capture_output=True, check=True).stdout
        dest.write_bytes(data)
    h = hashlib.sha256(dest.read_bytes()).hexdigest()
    if h != row["sha256"]:
        raise RuntimeError(f"{dest}: sha256 {h} != manifest {row['sha256']}")
    return dest


def load_trace(path):
    return np.fromfile(path, dtype="<u4").astype(np.int64)
