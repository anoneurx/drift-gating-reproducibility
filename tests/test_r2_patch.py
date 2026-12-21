"""Integration tests of the R2 translation patch against build/patched (and build/stock for contrast).

Keys get exact idle times through RESTORE ... IDLETIME, which writes the lru field directly
(objectSetLRUOrLFU), so the expected post-switch values can be computed exactly.
"""
import tempfile

import pytest

from experiments.redis.server import BUILDS, RedisServer

pytestmark = pytest.mark.skipif(not (BUILDS / "patched" / "src" / "redis-server").exists(),
                                reason="patched build missing")

N = 100
LFU_TRANSLATE_MAX = 5  # = LFU_INIT_VAL


def _server(variant, policy, translate=None):
    d = tempfile.mkdtemp(prefix="r2test-")
    s = {"maxmemory-policy": policy, "hz": 10, "enable-debug-command": "local"}
    if translate:
        s["lru-translate"] = translate
    return RedisServer(variant, d, s, name="t")


def _plant(r, idles, kind="string"):
    """Create keys k0..k{n-1} with the given idle seconds (requires an LRU-format policy)."""
    if kind == "string":
        r.set("tmpl", b"v")
    elif kind == "hash":
        r.hset("tmpl", "f", b"v")
    else:
        r.rpush("tmpl", b"v")
    payload = r.dump("tmpl")
    r.delete("tmpl")
    for i, idle in enumerate(idles):
        r.execute_command("RESTORE", f"k{i}", 0, payload, "IDLETIME", idle, "REPLACE")


def _freqs(r, n):
    p = r.pipeline(transaction=False)
    for i in range(n):
        p.execute_command("OBJECT", "FREQ", f"k{i}")
    return p.execute()


def _idles(r, n):
    p = r.pipeline(transaction=False)
    for i in range(n):
        p.execute_command("OBJECT", "IDLETIME", f"k{i}")
    return p.execute()


def _expected_counter(idles, i):
    """round(MAX * (1 - q)), q = share of keys strictly more recent than key i."""
    q = sum(1 for x in idles if x < idles[i]) / len(idles)
    return int((1.0 - q) * LFU_TRANSLATE_MAX + 0.5)


IDLES = [1000 + 37 * i for i in range(N)]  # distinct, k0 most recent


@pytest.mark.parametrize("kind", ["string", "hash", "list"])
def test_eager_lru_to_lfu_counter_from_recency_rank(kind):
    with _server("patched", "allkeys-lru", "eager") as s:
        r = s.client
        _plant(r, IDLES, kind)
        r.config_set("maxmemory-policy", "allkeys-lfu")
        got = _freqs(r, N)
        assert got == [_expected_counter(IDLES, i) for i in range(N)]
        assert int(r.info("stats")["lru_translate_objects"]) == N


def test_stock_lru_to_lfu_has_no_conversion():
    """Contrast: on stock Redis the same keys read FREQ 0 (see r1_source_audit.md); on the patched
    build with lru-translate no, the behaviour must be identical."""
    outs = []
    for variant, tr in (("stock", None), ("patched", "no")):
        with _server(variant, "allkeys-lru", tr) as s:
            r = s.client
            _plant(r, IDLES)
            r.config_set("maxmemory-policy", "allkeys-lfu")
            outs.append(_freqs(r, N))
    assert outs[0] == outs[1]


def test_eager_lfu_to_lru_recovers_recency():
    with _server("patched", "allkeys-lfu", "eager") as s:
        r = s.client
        for i in range(N):
            r.set(f"k{i}", b"v")
        r.config_set("maxmemory-policy", "allkeys-lru")
        idles = _idles(r, N)
        # LFU timestamps have minute resolution; all keys were written within the current minute.
        assert all(0 <= x <= 61 for x in idles), idles[:5]


def test_stock_lfu_to_lru_idle_is_meaningless():
    with _server("stock", "allkeys-lfu") as s:
        r = s.client
        for i in range(N):
            r.set(f"k{i}", b"v")
        r.config_set("maxmemory-policy", "allkeys-lru")
        assert min(_idles(r, N)) > 86400


def test_lazy_lru_to_lfu_close_to_exact_and_counts_conversions():
    with _server("patched", "allkeys-lru", "lazy") as s:
        r = s.client
        _plant(r, IDLES)
        r.config_set("maxmemory-policy", "allkeys-lfu")
        st = r.info("stats")
        assert int(st["lru_translate_objects"]) == 0
        assert int(st["lru_translate_lazy_conversions"]) == 0
        got = _freqs(r, N)
        exp = [_expected_counter(IDLES, i) for i in range(N)]
        # q comes from a 4096-draw sample with replacement, so allow one step of difference.
        assert all(abs(a - b) <= 1 for a, b in zip(got, exp)), list(zip(got, exp))[:10]
        assert int(r.info("stats")["lru_translate_lazy_conversions"]) == N
        # A second read converts nothing more.
        _freqs(r, N)
        assert int(r.info("stats")["lru_translate_lazy_conversions"]) == N


def test_lazy_double_switch_keeps_untouched_keys_exact():
    """LRU -> LFU -> LRU with no reads in between: keys never converted keep their LRU field."""
    with _server("patched", "allkeys-lru", "lazy") as s:
        r = s.client
        _plant(r, IDLES)
        before = _idles(r, N)
        r.config_set("maxmemory-policy", "allkeys-lfu")
        r.config_set("maxmemory-policy", "allkeys-lru")
        after = _idles(r, N)
        assert all(abs(a - b) <= 2 for a, b in zip(after, before))
        assert int(r.info("stats")["lru_translate_lazy_conversions"]) == 0


def test_same_format_change_converts_nothing():
    with _server("patched", "allkeys-lru", "eager") as s:
        r = s.client
        _plant(r, IDLES)
        before = _idles(r, N)
        r.config_set("maxmemory-policy", "volatile-lru")
        r.config_set("maxmemory-policy", "allkeys-random")
        assert int(r.info("stats")["lru_translate_objects"]) == 0
        after = _idles(r, N)
        assert all(abs(a - b) <= 2 for a, b in zip(after, before))


def test_access_after_eager_lru_to_lfu_increments_from_translated_counter():
    with _server("patched", "allkeys-lru", "eager") as s:
        r = s.client
        _plant(r, IDLES)
        r.config_set("maxmemory-policy", "allkeys-lfu")
        r.get("k0")  # most recent key: translated counter 5, one access below LFU_INIT_VAL+1 -> 6
        assert int(r.execute_command("OBJECT", "FREQ", "k0")) == LFU_TRANSLATE_MAX + 1 or \
            int(r.execute_command("OBJECT", "FREQ", "k0")) == LFU_TRANSLATE_MAX


@pytest.mark.skipif(not (BUILDS / "patched2" / "src" / "redis-server").exists(), reason="patched2 missing")
def test_v2_lfu_to_lru_keeps_frequency_order():
    """R4a: with lru-translate-freq yes, keys touched in the same minute keep their LFU order as
    recency (higher counter -> smaller idle), with idle times within the minute."""
    d = tempfile.mkdtemp(prefix="r2test-")
    s = {"maxmemory-policy": "allkeys-lfu", "hz": 10, "lru-translate": "eager",
         "lru-translate-freq": "yes"}
    with RedisServer("patched2", d, s, name="t") as srv:
        r = srv.client
        r.set("tmpl", b"v")
        payload = r.dump("tmpl")
        r.delete("tmpl")
        freqs = [0, 10, 50, 100, 200, 255]
        for i, f in enumerate(freqs):
            r.execute_command("RESTORE", f"k{i}", 0, payload, "FREQ", f, "REPLACE")
        r.config_set("maxmemory-policy", "allkeys-lru")
        idles = _idles(r, len(freqs))
        assert all(0 <= x <= 121 for x in idles), idles
        assert idles == sorted(idles, reverse=True), list(zip(freqs, idles))
        assert idles[0] > idles[-1]


@pytest.mark.skipif(not (BUILDS / "patched4" / "src" / "redis-server").exists(), reason="patched4 build missing")
@pytest.mark.parametrize("limit", [5, 15])
def test_r8_counter_limit_setting(limit):
    """patched4 (R8): lru-translate-max replaces the fixed limit of 5; the default behaves as before."""
    with _server("patched4", "allkeys-lru", "eager") as s:
        r = s.client
        assert r.config_get("lru-translate-max") == {"lru-translate-max": "5"}
        r.config_set("lru-translate-max", limit)
        _plant(r, IDLES)
        r.config_set("maxmemory-policy", "allkeys-lfu")
        q = [sum(1 for x in IDLES if x < IDLES[i]) / N for i in range(N)]
        assert _freqs(r, N) == [int((1.0 - q[i]) * limit + 0.5) for i in range(N)]
