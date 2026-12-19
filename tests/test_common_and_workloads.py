import numpy as np
import pytest

from experiments.common import stats
from experiments.redis.workloads import probe


def test_probe_keys_deterministic():
    a = probe.make_keys(7, {"string": 50, "hash": 50, "list": 50}, 1, 40)
    b = probe.make_keys(7, {"string": 50, "hash": 50, "list": 50}, 1, 40)
    c = probe.make_keys(8, {"string": 50, "hash": 50, "list": 50}, 1, 40)
    assert a == b
    assert a != c


def test_probe_schedule_counts_and_ranks():
    keys = probe.make_keys(3, {"string": 20, "hash": 20, "list": 20}, 1, 10)
    early = probe.early_accesses(keys, 3)
    counts = np.bincount(early, minlength=len(keys))
    assert all(counts[i] == k.count - 1 for i, k in enumerate(keys))
    assert sorted(k.final_rank for k in keys) == list(range(len(keys)))
    order = probe.final_order(keys)
    assert [keys[i].final_rank for i in order] == list(range(len(keys)))
    assert np.array_equal(early, probe.early_accesses(keys, 3))


def test_spearman_constant_is_undefined():
    rho, note = stats.spearman([1, 2, 3, 4], [0, 0, 0, 0])
    assert rho is None and note == "y constant"
    rho, note = stats.spearman([1, 2, 3, 4], [10, 20, 30, 40])
    assert rho == pytest.approx(1.0) and note is None


def test_bootstrap_ci_deterministic_and_contains_mean():
    a = [0.30, 0.32, 0.31, 0.35, 0.33]
    b = [0.29, 0.30, 0.30, 0.31, 0.30]
    r1 = stats.paired_bootstrap_ci(a, b, seed=42)
    r2 = stats.paired_bootstrap_ci(a, b, seed=42)
    assert r1 == r2
    assert r1["ci_low"] <= r1["mean_diff"] <= r1["ci_high"]
    assert r1["ci_low"] > 0


def test_noise_band_and_settle():
    static = np.array([[0.10, 0.10, 0.10], [0.12, 0.11, 0.12]])
    lo, hi = stats.noise_band(static)
    assert np.allclose(lo, [0.10, 0.10, 0.10]) and np.allclose(hi, [0.12, 0.11, 0.12])
    assert stats.settle_window([0.20, 0.11, 0.11], lo, hi) == 1
    assert stats.settle_window([0.11, 0.11, 0.11], lo, hi) == 0
    assert stats.settle_window([0.11, 0.20, 0.11], lo, hi) == 2
    assert stats.settle_window([0.11, 0.11, 0.20], lo, hi) is None


def test_hotset_deterministic_and_shares():
    from experiments.redis.workloads import hotset
    hot = hotset.hot_set(1, 10000, 1000)
    assert np.array_equal(hot, hotset.hot_set(1, 10000, 1000))
    assert len(set(hot.tolist())) == 1000
    w = hotset.window_requests(1, 3, 20000, 10000, hot, 0.8)
    assert np.array_equal(w, hotset.window_requests(1, 3, 20000, 10000, hot, 0.8))
    assert not np.array_equal(w, hotset.window_requests(1, 4, 20000, 10000, hot, 0.8))
    share = np.isin(w, hot).mean()
    assert 0.78 < share < 0.82


def test_unpaired_and_mean_ci():
    a = [1.0, 1.1, 0.9, 1.0, 1.05]
    b = [2.0, 2.1, 1.9, 2.0, 2.05]
    r = stats.unpaired_bootstrap_ci(a, b, seed=1)
    assert r["ci_high"] < 0 and r["mean_diff"] == pytest.approx(-1.0)
    m = stats.bootstrap_mean_ci(a, seed=1)
    assert m["ci_low"] <= m["mean"] <= m["ci_high"]


def test_phase_workloads_deterministic():
    from experiments.redis.workloads import phases
    p = {"keyspace": 10000, "hot_keys": 1000, "hot_fraction": 0.8, "shift_at_window": 2}
    a0 = phases.popularity_shift(1, p, 0, 5000)
    assert np.array_equal(a0, phases.popularity_shift(1, p, 0, 5000))
    a3 = phases.popularity_shift(1, p, 3, 5000)
    # hot sets before and after the shift are disjoint
    top0 = set(np.unique(a0, return_counts=True)[0][np.unique(a0, return_counts=True)[1] > 2].tolist())
    top3 = set(np.unique(a3, return_counts=True)[0][np.unique(a3, return_counts=True)[1] > 2].tolist())
    assert len(top0 & top3) < 0.05 * len(top0)
    q = {"keyspace": 10000, "hot_keys": 1000, "hot_fraction": 0.8, "burst_windows": [1],
         "burst_fraction": 0.5}
    b0 = phases.scan_bursts(1, q, 0, 5000)
    b1 = phases.scan_bursts(1, q, 1, 5000)
    assert (b0 >= phases.SCAN_BASE).sum() == 0
    scan = b1[b1 >= phases.SCAN_BASE]
    assert 0.45 * 5000 < len(scan) < 0.55 * 5000 and len(set(scan.tolist())) == len(scan)
