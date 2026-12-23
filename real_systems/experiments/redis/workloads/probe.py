"""Key set and access schedule for the R1 probe. Deterministic given the seed."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ProbeKey:
    name: str
    type: str          # "string" | "hash" | "list"
    count: int         # true number of read accesses after creation
    final_rank: int    # position of this key's last access (0 = earliest)


def make_keys(seed, keys_per_type, count_min, count_max):
    rng = np.random.default_rng(seed)
    keys = []
    for t in ("string", "hash", "list"):
        for i in range(keys_per_type.get(t, 0)):
            keys.append([f"probe:{t}:{i}", t, int(rng.integers(count_min, count_max + 1))])
    order = rng.permutation(len(keys))
    final_rank = np.empty(len(keys), dtype=int)
    final_rank[order] = np.arange(len(keys))
    return [ProbeKey(n, t, c, int(r)) for (n, t, c), r in zip(keys, final_rank)]


def early_accesses(keys, seed):
    """All accesses except each key's last one, in random interleaved order."""
    rng = np.random.default_rng(seed + 1_000_003)
    idx = np.repeat(np.arange(len(keys)), [k.count - 1 for k in keys])
    rng.shuffle(idx)
    return idx


def final_order(keys):
    """Key indices sorted by the time of their last access."""
    return sorted(range(len(keys)), key=lambda i: keys[i].final_rank)
