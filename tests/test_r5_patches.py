"""R5 patches: Redis v3 LFU->LRU offset and the Valkey port (exact expected values)."""
import math
import tempfile
import time

import pytest

from experiments.redis.server import BUILDS, RedisServer

N = 100
IDLES = [1000 + 37 * i for i in range(N)]  # distinct, k0 most recent


def need(v, name):
    return pytest.mark.skipif(not (BUILDS / v / "src" / name).exists(), reason=f"{v} build missing")


def server(variant, policy, **extra):
    s = {"maxmemory-policy": policy, "hz": 10}
    s.update({k.replace("_", "-"): v for k, v in extra.items()})
    return RedisServer(variant, tempfile.mkdtemp(prefix="r5test-"), s, name="t")


def restore(r, opt, values, kind="string"):
    {"string": lambda: r.set("t", b"v"), "hash": lambda: r.hset("t", "f", b"v"),
     "list": lambda: r.rpush("t", b"v")}[kind]()
    payload = r.dump("t")
    r.delete("t")
    for i, v in enumerate(values):
        r.execute_command("RESTORE", f"k{i}", 0, payload, opt, v, "REPLACE")


def switch(r, policy):
    r.config_set("maxmemory-policy", policy)
    time.sleep(0.25)  # stock Valkey adopts the policy in its next cron tick


def read(r, sub, n):
    p = r.pipeline(transaction=False)
    for i in range(n):
        p.execute_command("OBJECT", sub, f"k{i}")
    return p.execute()


EXPECT = [int((1 - i / N) * 5 + 0.5) for i in range(N)]


@need("patched3", "redis-server")
def test_v3_offsets_distinct_for_small_counters():
    with server("patched3", "allkeys-lfu", lru_translate="eager", lru_translate_freq="log") as s:
        r = s.client
        c = list(range(16)) + [50, 100, 255]
        restore(r, "FREQ", c)
        switch(r, "allkeys-lru")
        idle = read(r, "IDLETIME", len(c))
        want = [59 - int(59 * math.log1p(x / 4) / math.log1p(255 / 4)) for x in c]
        shift = idle[-1] - want[-1]  # time since the switch, plus 60 s if a minute boundary passed
        assert 0 <= shift <= 63
        assert all(abs(a - b - shift) <= 1 for a, b in zip(idle, want))
        assert len(set(want[:16])) == 16


@need("valkey-patched", "valkey-server")
@pytest.mark.parametrize("kind", ["string", "hash", "list"])
def test_valkey_eager_lru_to_lfu(kind):
    with server("valkey-patched", "allkeys-lru", lru_translate="eager") as s:
        r = s.client
        restore(r, "IDLETIME", IDLES, kind)
        switch(r, "allkeys-lfu")
        assert read(r, "FREQ", N) == EXPECT
        assert int(r.info("stats")["lru_translate_objects"]) == N


@need("valkey-patched", "valkey-server")
def test_valkey_lazy_lru_to_lfu_and_count():
    with server("valkey-patched", "allkeys-lru", lru_translate="lazy") as s:
        r = s.client
        restore(r, "IDLETIME", IDLES)
        switch(r, "allkeys-lfu")
        got = read(r, "FREQ", N)
        assert all(abs(a - b) <= 1 for a, b in zip(got, EXPECT))
        read(r, "FREQ", N)
        assert int(r.info("stats")["lru_translate_lazy_conversions"]) == N


@need("valkey-patched", "valkey-server")
@pytest.mark.parametrize("mode", ["eager", "lazy"])
def test_valkey_lfu_to_lru_recovers_recency(mode):
    with server("valkey-patched", "allkeys-lfu", lru_translate=mode) as s:
        r = s.client
        for i in range(N):
            r.set(f"k{i}", b"v")
        switch(r, "allkeys-lru")
        assert all(0 <= x <= 63 for x in read(r, "IDLETIME", N))


@need("valkey-patched", "valkey-server")
def test_valkey_stock_is_stale_and_mode_no_is_identical():
    out = []
    for v in ("valkey-stock", "valkey-patched"):
        with server(v, "allkeys-lru") as s:
            r = s.client
            restore(r, "IDLETIME", IDLES)
            switch(r, "allkeys-lfu")
            out.append(read(r, "FREQ", N))
        with server(v, "allkeys-lfu") as s:
            r = s.client
            r.set("k0", b"v")
            switch(r, "allkeys-lru")
            assert read(r, "IDLETIME", 1)[0] > 86400
    assert out[0] == out[1] and out[0] != EXPECT


@need("valkey-patched", "valkey-server")
def test_valkey_double_switch_and_same_format():
    with server("valkey-patched", "allkeys-lru", lru_translate="lazy") as s:
        r = s.client
        restore(r, "IDLETIME", IDLES)
        before = read(r, "IDLETIME", N)
        for p in ("allkeys-lfu", "allkeys-lru", "volatile-lru", "allkeys-random"):
            switch(r, p)
        assert all(abs(a - b) <= 3 for a, b in zip(read(r, "IDLETIME", N), before))
        assert int(r.info("stats")["lru_translate_lazy_conversions"]) == 0
