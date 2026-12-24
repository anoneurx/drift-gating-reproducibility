"""Statistics shared by all experiments."""
import math

import numpy as np
from scipy import stats as _st

BOOTSTRAP_RESAMPLES = 10_000


def spearman(x, y):
    """Spearman rank correlation. Returns (rho, note). rho is None when either input is constant,
    because the correlation is undefined there; the note says which side was constant."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) != len(y) or len(x) < 3:
        raise ValueError("need two equal-length inputs with at least 3 values")
    if np.all(x == x[0]):
        return None, "x constant"
    if np.all(y == y[0]):
        return None, "y constant"
    rho = _st.spearmanr(x, y).statistic
    return float(rho), None


def paired_bootstrap_ci(a, b, seed, resamples=BOOTSTRAP_RESAMPLES, alpha=0.05):
    """95% percentile bootstrap CI of mean(a - b) over paired observations.

    a[i] and b[i] must come from the same repetition (same seed / workload instance).
    Returns dict with mean difference, lower, upper, n and the seed used."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.shape != b.shape or a.ndim != 1 or len(a) < 2:
        raise ValueError("need two equal-length 1-D inputs with at least 2 pairs")
    d = a - b
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(resamples, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return {"mean_diff": float(d.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "n": int(len(d)), "resamples": resamples, "seed": seed}


def noise_band(static_reps):
    """Run-to-run noise band of a static run, per window.

    static_reps: array of shape (repetitions, windows), one metric value per window per repetition.
    The band for window w is [min over reps, max over reps] of that window's value. With 5
    repetitions this is the full observed range; no distribution is assumed.
    Returns (low, high), each of shape (windows,)."""
    s = np.asarray(static_reps, dtype=float)
    if s.ndim != 2 or s.shape[0] < 2:
        raise ValueError("need shape (repetitions>=2, windows)")
    return s.min(axis=0), s.max(axis=0)


def settle_window(switched_mean, band_low, band_high):
    """Time to settle, in windows after the switch.

    switched_mean: per-window value of the switched condition (mean over its repetitions) for the
    windows after the switch, index 0 = first window after the switch.
    Returns the smallest index w such that every window from w to the end lies inside
    [band_low, band_high] of the static run. Returns None if even the last window is outside
    (did not settle within the recorded windows). Returns 0 if it never left the band."""
    m = np.asarray(switched_mean, dtype=float)
    lo = np.asarray(band_low, dtype=float)
    hi = np.asarray(band_high, dtype=float)
    inside = (m >= lo) & (m <= hi)
    if not inside[-1]:
        return None
    w = len(inside)
    while w > 0 and inside[w - 1]:
        w -= 1
    return w


def finite_or_none(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else x


def bootstrap_mean_ci(x, seed, resamples=BOOTSTRAP_RESAMPLES, alpha=0.05):
    """95% percentile bootstrap CI of mean(x)."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), size=(resamples, len(x)))].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return {"mean": float(x.mean()), "ci_low": float(lo), "ci_high": float(hi), "n": int(len(x)),
            "resamples": resamples, "seed": seed}


def unpaired_bootstrap_ci(a, b, seed, resamples=BOOTSTRAP_RESAMPLES, alpha=0.05):
    """95% percentile bootstrap CI of mean(a) - mean(b) for independent samples."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    rng = np.random.default_rng(seed)
    ma = a[rng.integers(0, len(a), size=(resamples, len(a)))].mean(axis=1)
    mb = b[rng.integers(0, len(b), size=(resamples, len(b)))].mean(axis=1)
    lo, hi = np.quantile(ma - mb, [alpha / 2, 1 - alpha / 2])
    return {"mean_diff": float(a.mean() - b.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "n_a": int(len(a)), "n_b": int(len(b)), "resamples": resamples, "seed": seed}
