"""Shared family-cluster bootstrap helpers for the HAP manuscript.

All manuscript intervals use the same construction:

* resample the 30 workload families with replacement,
* for each draw, pool every retained pair and take the arithmetic mean,
* report the 2.5th and 97.5th percentiles (95% interval).

The base seed is ``20261201`` and the number of resamples is ``3000``.  A
metric label is hashed into the base seed so that each interval is
independently reproducible without depending on call order.
"""
from __future__ import annotations

import hashlib

import numpy as np

BASE_SEED = 20261201
RESAMPLES = 3000
INTERVAL = 0.95


def stable_seed(base: int, *parts) -> int:
    """Derive a stable 64-bit seed from a base seed and metric labels."""
    digest = hashlib.sha256(
        "|".join(map(str, (base, *parts))).encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], "little")


def cluster_ci(
    clusters,
    seed_parts=(),
    base_seed: int = BASE_SEED,
    resamples: int = RESAMPLES,
    interval: float = INTERVAL,
):
    """Percentile family-cluster bootstrap for a pair-weighted mean.

    ``clusters`` maps a family label to an array-like of pair-level values.
    The point estimate is the mean over all pooled pairs (not the mean of
    family means), matching the manuscript's pair-weighted columns.
    """
    families = sorted(clusters)
    if not families:
        return None
    arrays = [np.asarray(clusters[family], dtype=np.float64) for family in families]
    point = float(np.mean(np.concatenate(arrays)))
    if len(families) == 1:
        return point, point, point
    rng = np.random.default_rng(stable_seed(base_seed, *seed_parts))
    draws = rng.integers(0, len(families), size=(resamples, len(families)))
    boot = np.empty(resamples, dtype=np.float64)
    for index, draw in enumerate(draws):
        boot[index] = np.mean(
            np.concatenate([arrays[family] for family in draw])
        )
    alpha = (1.0 - interval) / 2.0
    low, high = np.quantile(boot, [alpha, 1.0 - alpha])
    return point, float(low), float(high)


def holm(pvalues):
    """Holm step-down correction, preserving input order."""
    n = len(pvalues)
    indexed = sorted(enumerate(pvalues), key=lambda item: item[1])
    corrected = [0.0] * n
    running = 0.0
    for rank, (original, pvalue) in enumerate(indexed):
        corrected[original] = min(1.0, pvalue * (n - rank))
    for original, _ in indexed:
        running = max(running, corrected[original])
        corrected[original] = running
    return corrected


def family_means(rows, field, family_field="family"):
    """Return pair-weighted family means for ``field`` in ``rows``."""
    clusters = {}
    for row in rows:
        clusters.setdefault(row[family_field], []).append(float(row[field]))
    return {family: float(np.mean(values)) for family, values in clusters.items()}
