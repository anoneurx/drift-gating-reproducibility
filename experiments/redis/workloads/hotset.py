"""Stable hot set workload: a fixed hot subset gets hot_fraction of requests, the rest is uniform.
Deterministic: the hot set depends on the seed, window w's requests on (seed, w)."""
import numpy as np


def hot_set(seed, keyspace, hot_keys):
    rng = np.random.default_rng([seed, 0])
    return rng.choice(keyspace, size=hot_keys, replace=False)


def window_requests(seed, window, n, keyspace, hot, hot_fraction):
    """Key ids for one window. Cold requests are uniform over the keys not in the hot set."""
    rng = np.random.default_rng([seed, 1, window])
    is_hot = rng.random(n) < hot_fraction
    out = np.empty(n, dtype=np.int64)
    out[is_hot] = hot[rng.integers(0, len(hot), size=int(is_hot.sum()))]
    hot_mask = np.zeros(keyspace, dtype=bool)
    hot_mask[hot] = True
    cold = np.flatnonzero(~hot_mask)
    out[~is_hot] = cold[rng.integers(0, len(cold), size=int((~is_hot).sum()))]
    return out
